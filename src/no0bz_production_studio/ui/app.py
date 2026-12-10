"""Lokale Studio-Oberflaeche (FastAPI). Nur 127.0.0.1; Freigabe/Ablehnung ausschliesslich durch den Benutzer."""
import dataclasses
import hashlib
import json
import io
import re
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..cards import CardStore, safe_folder
from ..classify import Classifier, download_models, models_ready
from ..comfy_client import ComfyClient, combo_options
from .. import config
from ..config import ROOT, Settings, load_settings
from .. import formats, gpu, ingredients_sheet, production
from ..comfy_process import ComfyProcess
from ..engine import MAX_COUNT, MAX_COUNT_EXPERT, Engine, GenerationRequest, fixed_loras, pose_map_is_empty, pose_map_warnings
from ..loras import norm as lora_norm
from .. import content_policy, face_fix, hf_token, model_catalog, model_copy, modules as modreg, trash, config_edit, prompt_assistant, translate as tr
from ..progress import ProgressListener
from ..settings_store import SettingsStore
from ..errors import ComfyConnectionError, StudioError, WorkflowError
from ..formats import cap_edge, resolve_size
from ..jobs import JobManager, TestBatch
from ..joblog import JobLog
from .. import clip_face_fix as cff, character_draft as cd, character_editor as ce, netsec, ref2video_export as r2v, sysinfo
from ..results import ResultStore
from ..review import IMAGE_SUFFIXES, ReviewStore
from ..roles import REALISM_SUFFIX, ROLES, Reference, build_prompt, filter_words
from ..workflows import WorkflowRegistry

STATIC = Path(__file__).parent / "static"
ENGINES = {
    "qwen": "Qwen-Image-Edit-2511 (Referenztreue, Objekte, stilisierte Figuren)",
    "flux2_9b": "FLUX.2 Klein 9B (fotografischer Look, nicht-kommerziell)",
    "h3image": "MiniMax H3 Image (Ort + mehrere Figuren, langsam)",
    "flux2": "FLUX.2 Klein 4B (schnelle Entwuerfe)",
    "krea2": "Krea 2 Turbo (Identity Edit, experimentell)",
    "krea2_raw": "Krea 2 Raw (Grundmodell ohne Turbo, langsam, experimentell)",
    "krea2_anime": "Krea 2 Anime (Bartablo Voltage, Turbo-Fine-Tune, experimentell)",
    "sdxl": "SDXL / NoobAI (Anime, Comic, experimentell)",
    "qwen21": "Qwen Image 2.1 (Person-Swap, experimentell)",
    "seedvr2": "SeedVR2 (Upscale 2x, experimentell)",
    "pose": "Pose-Map aus Foto (DWPose, experimentell)",
    "ltx": "LTX 2.3 Video (Referenzbogen, experimentell)",
}
MODEL_FOLDERS = {"qwen": "qwen_image_edit_2511", "flux2": "flux2_klein_4b", "flux2_9b": "flux2_klein_9b",
                 "h3image": "minimax_h3_image"}
MAX_UPLOAD = 50 * 1024 * 1024


class RefIn(BaseModel):
    id: str
    role: str
    name: str = ""


class GenIn(BaseModel):
    scene: str
    refs: list[RefIn] = []
    fmt: str = "16:9"
    quality: str = "standard"
    engine: str = "qwen"
    workflow_id: str | None = None
    project: str = "default"
    name: str = "scene"
    seed: int | None = None
    count: int = Field(1, ge=1, le=MAX_COUNT_EXPERT)
    vars: dict = {}
    single_subject: bool = False
    realism: bool = False
    raw_prompt: bool = False
    width: int | None = None   # freie Aufloesung (zusammen mit height)
    height: int | None = None
    nsfw: bool = False         # Erwachsenen-Inhalt (NSFW); gesperrt zusammen mit Foto-Referenzen realer Personen, wenn der Schalter aus ist
    module: str = "reference"  # Modul des Auftrags (bestimmt die Inhaltsrichtlinie)
    source: str | None = None  # Ergebnis-Pfad eines fertigen Clips fuer Nachbearbeitung (Workflow video.post_full.1)
    videos: list[str] = []     # Namen hochgeladener Video-Referenzen (/api/video/upload, bis 3), nur Workflows mit "video_refs"
    video_secs: float = 12.0   # Video-Referenzen kuerzen (hoechstens 15 s)
    audio: str | None = None   # Name einer hochgeladenen Audio-Referenz (/api/audio/upload) fuer Workflows mit "audio": true
    loras: list[dict] = []     # frei gewaehlte LoRAs [{"file", "strength", "enabled"}] fuer Workflows mit "lora_slot" (hoechstens 3)
    commercial: bool = False   # True = nur LoRAs mit kommerziell erlaubter Lizenz
    prompt_assist: dict | None = None  # vom Frontend: uebernommener Vorschlag des Prompt-Helfers (nur Vermerk im Protokoll, wenn der Text noch stimmt)
    pose_source: str | None = None  # Referenz-ID eines normalen Fotos: daraus entsteht die Pose-Map (Bild 1) automatisch (nur Pose-Workflows)
    test_workflows: list[str] = []  # Testmodus: derselbe Auftrag mit diesen Workflows (zaehlt als ein Auftrag)


class ReviewIn(BaseModel):
    path: str
    status: str | None = None   # None = nur die Notiz speichern
    note: str | None = None
    reasons: list[str] | None = None   # Stichwoerter zur Ablehnung (review.REJECT_REASONS); None = unveraendert


class PromoteIn(BaseModel):
    path: str
    dir_index: int = 0       # Index in reference_dirs (alt: Ablage im Modellordner, wenn keine Kategorie gegeben)
    name: str = ""           # Ordner-/Kartenname, z. B. "Jessy Fraser"
    category: str = ""       # Charakter | Ort | Requisit: Ablage in <Kategorie-Ordner>/<Name>/
    group: str = ""          # optionale Gruppe, z. B. Instrumente
    age: str = ""            # optional: Alter der Figur, wird in die Karte eingetragen (ab 18 = Erwachsenen-Modus)
    origin: str = ""         # optional: 'fictional' (erfundene Figur); 'real_photo' wird aus den Quell-Referenzen abgeleitet und nie ueberschrieben


class FaceAssign(BaseModel):
    index: int
    key: str            # Karten-Schluessel des Charakters, z. B. "2/Jessy-Fraser"


class FacesIn(BaseModel):
    path: str           # Ergebnis-Pfad (wie /api/result)
    assignments: list[FaceAssign] = []


class AssistIn(BaseModel):
    scene: str
    engine: str = "qwen"
    refs: list[dict] = []
    realism: bool = False
    use_llm: bool = True


class ExportIn(BaseModel):
    paths: list[str]
    name: str = "export"
    only_approved: bool = True
    include_meta: bool = True   # False = nur Bilder, ohne Sidecar (Prompt, lokale Pfade) und Notizen


class ProdRegisterIn(BaseModel):
    id: str
    name: str = ""
    root: str
    studio_dir: str = "reference_studio"


class ProdIdIn(BaseModel):
    id: str
    confirm: bool = False


class ProdPlanIn(BaseModel):
    id: str
    paths: list[str] = []
    include_meta: bool = True
    include_references: bool = True
    include_real_photos: bool = False   # Fotos realer Personen als Referenz mitkopieren (nur mit eigener Bestaetigung)
    plan_id: str | None = None          # beim Ausfuehren: die Kennung der zuvor gezeigten Vorschau
    confirm: bool = False


class ProdArchiveIn(BaseModel):
    id: str
    name: str = "archiv"
    confirm: bool = False


class TrashIn(BaseModel):
    ids: list[str] = []      # Referenz-IDs (/api/refs) bzw. Ergebnispfade (/api/results)
    paths: list[str] = []


class PurgeIn(BaseModel):
    scopes: list[str]        # results | references | cards
    confirm_text: str = ""   # muss exakt "ALLES LOESCHEN" sein


class FaceFixIn(BaseModel):
    path: str
    index: int
    key: str
    ref_file: str | None = None
    engine: str = "flux2_9b"
    seed: int | None = None
    note: str | None = None


class ClassifyIn(BaseModel):
    ids: list[str]


class ApplyItem(BaseModel):
    id: str
    group: str | None = None
    category: str | None = None


class CardIn(BaseModel):
    key: str
    fields: dict = {}


class InfoIn(BaseModel):
    key: str
    filename: str
    fields: dict = {}


class ManageIn(BaseModel):
    key: str
    category: str = ""
    filename: str = ""
    new_name: str = ""
    target_folder: str = ""


class GroupIn(BaseModel):
    ids: list[str]
    group: str = ""


class QcIn(BaseModel):
    path: str
    any_face: bool = False
    ref_ids: list[str] = []   # Vergleichsreferenzen aus der Bibliothek; leer = Charakter-Referenzen des Sidecars


def _json_field(f: Path, key: str) -> str:
    import json
    try:
        return str(json.loads(f.read_text("utf-8")).get(key) or "") if f.is_file() else ""
    except (ValueError, OSError):
        return ""


def create_app(settings: Settings | None = None, client=None, settings_store: SettingsStore | None = None,
               config_file: Path | None = None, cache_dir: Path | None = None, auth_file: Path | None = None) -> FastAPI:
    s = settings or load_settings()
    app = FastAPI(title="no0bz Production Studio", docs_url=None, redoc_url=None)
    client = client or ComfyClient(s.comfy_url)
    registry = WorkflowRegistry(s.workflows_dir)
    store = ResultStore(s.data_dir)
    reviews = ReviewStore(s.data_dir)
    s.data_dir.mkdir(parents=True, exist_ok=True)
    engine = Engine(client, registry, store, comfy_dir=s.comfy_dir, hash_cache=ROOT / ".cache" / "model_hashes.json")
    thumb_dir = ROOT / ".cache" / "thumbs"
    face_lock, face_holder = threading.Lock(), {}

    def run_job(req, on_progress, on_result, cancelled):
        try:  # Bildmodell der Textpruefung aus dem Grafikspeicher nehmen, bevor ComfyUI ihn braucht
            vm = (settings_store.load().get("qc_vision_model") or "")
            if vm:
                from ..qc.checks import unload_vision
                unload_vision(settings_store.load()["ollama_url"], vm)
        except Exception:
            pass
        if getattr(req, "kind", None) == "face_fix":
            return run_face_fix(req, on_progress, on_result, cancelled)
        if getattr(req, "kind", None) == "clip_face_fix":
            return run_clip_face_fix(req, on_progress, on_result, cancelled)
        if isinstance(req, TestBatch):
            return run_test_batch(req, on_progress, on_result, cancelled)
        engine.generate(req, on_progress=on_progress, on_result=on_result, cancelled=cancelled)
    settings_store = settings_store or SettingsStore()
    config_file = config_file or config_edit.FILE
    cache = Path(cache_dir) if cache_dir else ROOT / ".cache"
    comfy_proc = ComfyProcess(s, log_file=cache / "comfy_console.log", pid_file=cache / "comfy.pid")

    def expert() -> bool:
        return bool(settings_store.load()["expert"])

    def progress_factory(on_event):
        if not hasattr(client, "client_id"):
            return None
        return ProgressListener(client.base, client.client_id, on_event)
    joblog = JobLog(cache / "jobs.sqlite")
    def on_finish(entry):
        try:
            joblog.add(entry)
        finally:
            editor_finish(entry)
    jobs = JobManager(run_job, progress_factory, interrupt=getattr(client, "interrupt", None), on_finish=on_finish)
    auth = netsec.AuthStore(auth_file or netsec.AUTH_FILE)

    def run_test_batch(batch, on_progress, on_result, cancelled):
        """Ein Modell nach dem anderen; ein Fehler bei einem Modell stoppt die anderen nicht (nur Verbindungsabbruch und Abbrechen)."""
        for item in batch.items:
            if cancelled():
                break
            t0, got = time.time(), []

            def res(r, got=got):
                got.append(r)
                on_result(r)
            err, state = None, "done"
            try:
                engine.generate(item, on_progress=on_progress, on_result=res, cancelled=cancelled)
            except ComfyConnectionError:
                raise
            except Exception as e:
                state, err = ("cancelled" if cancelled() else "error"), str(e)
            batch.log.append({"workflow": item.workflow_id, "engine": item.engine, "state": state,
                              "elapsed": round(time.time() - t0), "n_results": len(got), "error": err})
        if batch.log and all(x["state"] == "error" for x in batch.log):
            raise StudioError("Kein Modell war erfolgreich: " + "; ".join(f"{x['workflow']}: {x['error']}" for x in batch.log[:3]))

    # --- Schutz: lokal ohne Anmeldung; aus dem Netz nur wenn in config/local.toml erlaubt, mit erlaubtem Host und Anmeldung ---
    allowed = set(netsec.LOOPBACK) | ({h.lower() for h in s.allowed_hosts} if s.network_enabled else set())
    open_api = ("/api/auth/login", "/api/auth/state")

    def is_local_request(request: Request) -> bool:
        client = request.client.host if request.client else ""
        return client in ("127.0.0.1", "::1", "testclient", "") and netsec.host_only(request.headers.get("host", "")) in netsec.LOOPBACK

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        host = netsec.host_only(request.headers.get("host", ""))
        if host not in allowed:
            return JSONResponse({"detail": "Dieser Zugriff ist nicht erlaubt."}, status_code=403)
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD") and origin and netsec.host_only(origin) not in allowed:
            return JSONResponse({"detail": "Fremde Herkunft abgelehnt."}, status_code=403)
        path = request.url.path
        if not is_local_request(request) and path.startswith("/api/") and path not in open_api:
            if not s.network_enabled:
                return JSONResponse({"detail": "Nur lokaler Zugriff."}, status_code=403)
            if not auth.valid(request.cookies.get("studio_session")):
                return JSONResponse({"detail": "Anmeldung erforderlich."}, status_code=401)
        resp = await call_next(request)
        if path in ("/", "/index.html"):
            resp.headers["Cache-Control"] = "no-cache"  # index.html immer neu pruefen, damit nach Updates nie ein alter Stand haengt
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        return resp

    @app.get("/api/auth/state")
    def auth_state(request: Request):
        local = is_local_request(request)
        return {"required": not local, "logged_in": local or auth.valid(request.cookies.get("studio_session")),
                "network": s.network_enabled, "configured": auth.configured()}

    @app.post("/api/auth/login")
    def auth_login(body: dict, request: Request):
        if not s.network_enabled:
            raise StudioError("Der Netzzugriff ist nicht eingeschaltet.")
        who = request.client.host if request.client else "?"
        token = auth.login(who, str(body.get("password", "")))
        resp = JSONResponse({"ok": True})
        resp.set_cookie("studio_session", token, max_age=netsec.SESSION_SECONDS, httponly=True, samesite="strict", path="/")
        return resp

    @app.post("/api/auth/logout")
    def auth_logout():
        resp = JSONResponse({"ok": True})
        resp.delete_cookie("studio_session", path="/")
        return resp

    @app.exception_handler(StudioError)
    async def studio_error(_r, e):
        return JSONResponse({"detail": str(e)}, status_code=400)

    # --- Referenzordner (nur lesen) ---
    def ref_roots():
        return [d.resolve() for d in s.reference_dirs]

    def ref_path(ref_id: str) -> Path:
        """id = '<Index>/<relativer Pfad>' -> absoluter Pfad, nur innerhalb der Referenzordner."""
        roots = ref_roots()
        try:
            idx, rel = ref_id.split("/", 1)
            root = roots[int(idx)]
            p = (root / rel).resolve()
        except (ValueError, IndexError):
            raise HTTPException(404, "Unbekannte Referenz.")
        if root not in p.parents or p.suffix.lower() not in IMAGE_SUFFIXES or not p.is_file():
            raise HTTPException(404, "Unbekannte Referenz.")
        return p

    def thumb(p: Path, size=360) -> Response:
        key = hashlib.sha1(f"{p}|{p.stat().st_mtime_ns}|{size}".encode()).hexdigest()
        f = thumb_dir / f"{key}.jpg"
        if not f.is_file():
            from PIL import Image
            thumb_dir.mkdir(parents=True, exist_ok=True)
            with Image.open(p) as im:
                im = im.convert("RGB")
                im.thumbnail((size, size))
                buf = io.BytesIO()
                im.save(buf, "JPEG", quality=82)
            f.write_bytes(buf.getvalue())
        return FileResponse(f, media_type="image/jpeg", headers={"Cache-Control": "max-age=3600"})

    @app.get("/api/status")
    def status():
        try:
            d = client.status()
            dev = d["devices"][0]
            comfy = {"ok": True, "version": d["system"]["comfyui_version"], "gpu": dev["name"],
                     "vram_free_mib": dev["vram_free"] // 2**20}
        except StudioError as e:
            comfy = {"ok": False, "error": str(e)}
        return {"comfy": comfy, "busy": jobs.busy(), "comfy_url": s.comfy_url,
                "formats": list(formats.RATIOS), "engines": ENGINES, "roles": list(ROLES),
                "max_count": MAX_COUNT_EXPERT if expert() else MAX_COUNT, "expert": expert(),
                "categories": cards.available_categories(),
                "content": {"adult_content": "fictional_adults_only", "real_photos": "never"},
                "network": {"enabled": s.network_enabled, "login_set": auth.configured()},
                "ref_dir_names": [d.name for d in s.reference_dirs], "upload_dirs": [d.name for d in s.reference_dirs],
                "ref_dirs": len(s.reference_dirs)}

    @app.get("/api/workflows")
    def workflows():
        g = _gpu_info()
        vram, ex = g["effective_vram_gb"] or 8.0, expert()
        out = []
        for w in registry.specs:
            need = w.data.get("min_vram_gb", 8)
            ok = ex or vram + 0.5 >= need
            out.append({"id": w.id, "engine": w.engine, "mode": w.mode, "refs": w.data["refs"], "vars": w.vars,
                        "defaults": w.defaults, "var_ui": w.data.get("var_ui") or {}, "description": w.data.get("description", ""), "tested": w.data.get("tested"),
                        "size_from": w.size_from, "max_edge": w.data.get("max_edge"), "min_vram_gb": need, "lora_slot": w.data.get("lora_slot"), "needs": w.data.get("needs") or [], "experimental": bool(w.data.get("experimental")),
                        "available": ok,
                        "reason": None if ok else f"Braucht ca. {need:g} GB VRAM (erkannt: {vram:g} GB). Experten-Modus schaltet alles frei."})
        return out

    @app.get("/api/loras")
    def loras_for(workflow: str, nsfw: bool = False):
        """Frei waehlbare LoRAs fuer einen Workflow mit `lora_slot` (nur Katalogeintraege der passenden Basis, freigegeben, ohne Personen-LoRAs).

        Erwachsenen-LoRAs nur mit `nsfw=true`; der Server prueft beim Erzeugen erneut (Haken NSFW plus Inhaltsregeln)."""
        spec = registry.get(workflow)
        slot = spec.data.get("lora_slot")
        if not slot:
            return {"slot": None, "loras": [], "catalog_version": engine.catalog.version}
        have = None
        try:
            have = engine.available_loras()
        except StudioError:
            pass
        fixed = {lora_norm(f) for f in fixed_loras(spec.path.read_text(encoding="utf-8"))}  # fest im Workflow: nicht doppelt anbieten
        rows = [{**e.public(), "installed": None if have is None else e.file in have}
                for e in engine.catalog.selectable_for(slot["base"], nsfw=nsfw) if e.file not in fixed]
        return {"slot": slot, "loras": rows, "catalog_version": engine.catalog.version, "max": slot.get("max", 3)}

    @app.get("/api/nodes")
    def nodes():
        try:
            avail = client.available_nodes()
        except StudioError as e:
            return {"ok": False, "error": str(e), "workflows": []}
        return {"ok": True, "workflows": [{"id": w.id, "missing": sorted(set(w.nodes) - avail)} for w in registry.specs]}

    @app.get("/api/refs")
    def refs():
        out = []
        for i, root in enumerate(ref_roots()):
            if not root.is_dir():
                continue
            for p in sorted(root.rglob("*")):
                if p.suffix.lower() in IMAGE_SUFFIXES and p.is_file():
                    if "_papierkorb" in p.relative_to(root).parts:
                        continue
                    rel = p.relative_to(root).as_posix()
                    parent = Path(rel).parent
                    folder = root.name + ("/" + str(parent) if str(parent) != "." else "")
                    label = folder
                    if str(parent) != ".":
                        title = _json_field(p.parent / "card.json", "display_name")
                        label = root.name + "/" + (title or parent.name.replace("-", " "))
                    out.append({"id": f"{i}/{rel}", "file": p.stem,
                                "name": _json_field(p.with_suffix(".info.json"), "title") or p.stem,
                                "folder": folder, "label": label,
                                "category": cards.root_category(i), "group": cards.group_of(p),
                                "origin": cards.origin_of(p)})
        return out

    @app.post("/api/refs-group")
    def refs_group(g: GroupIn):
        """Setzt die Unterkategorie (Gruppe) fuer mehrere Referenzbilder; veraendert nur .info.json."""
        if not g.ids or len(g.ids) > 500:
            raise StudioError("Keine oder zu viele Bilder ausgewaehlt.")
        paths = [ref_path(i) for i in g.ids]
        for p in paths:
            cards.set_group(p, g.group)
        return {"n": len(paths), "group": " ".join(g.group.split())[:60]}

    def audio_dir() -> Path:
        return s.data_dir / "_audio"

    @app.post("/api/audio/upload")
    async def audio_upload(request: Request, filename: str):
        """Legt eine Audio-Referenz (Musik/Stimme fuer H3 `<Audio 1>`) in <Datenordner>/_audio/ ab. Nie ueberschreiben."""
        from ..engine import AUDIO_SUFFIXES
        base = Path(filename).name
        suffix = Path(base).suffix.lower()
        if suffix not in AUDIO_SUFFIXES:
            raise StudioError(f"Audio-Typ {suffix or '?'} nicht erlaubt (wav, mp3, flac, ogg, m4a).")
        if int(request.headers.get("content-length") or 0) > MAX_UPLOAD:
            raise StudioError("Datei zu gross (max. 50 MB).")
        data = await request.body()
        if not data or len(data) > MAX_UPLOAD:
            raise StudioError("Leere oder zu grosse Datei.")
        stem = re.sub(r"[^\w\-]", "_", Path(base).stem, flags=re.UNICODE).strip("_") or "audio"
        d = audio_dir()
        d.mkdir(parents=True, exist_ok=True)
        target = d / f"{stem}{suffix}"
        n = 2
        while target.exists():
            target = d / f"{stem}_{n}{suffix}"
            n += 1
        with open(target, "xb") as f:
            f.write(data)
        return {"name": target.name, "bytes": len(data)}

    def video_dir() -> Path:
        return s.data_dir / "_video"

    @app.post("/api/video/upload")
    async def video_upload(request: Request, filename: str):
        """Legt eine Video-Referenz (H3 `<Video n>`) in <Datenordner>/_video/ ab. Nie ueberschreiben. Aufbereitung (24 fps, kuerzen) erst beim Erzeugen."""
        from ..ref_video import MAX_VIDEO_BYTES, VIDEO_SUFFIXES
        base = Path(filename).name
        suffix = Path(base).suffix.lower()
        if suffix not in VIDEO_SUFFIXES:
            raise StudioError(f"Video-Typ {suffix or '?'} nicht erlaubt (mp4, mov, mkv, webm, m4v).")
        if int(request.headers.get("content-length") or 0) > MAX_VIDEO_BYTES:
            raise StudioError("Datei zu gross (max. 200 MB).")
        data = await request.body()
        if not data or len(data) > MAX_VIDEO_BYTES:
            raise StudioError("Leere oder zu grosse Datei.")
        stem = re.sub(r"[^\w\-]", "_", Path(base).stem, flags=re.UNICODE).strip("_") or "video"
        d = video_dir()
        d.mkdir(parents=True, exist_ok=True)
        target = d / f"{stem}{suffix}"
        n = 2
        while target.exists():
            target = d / f"{stem}_{n}{suffix}"
            n += 1
        with open(target, "xb") as f:
            f.write(data)
        return {"name": target.name, "bytes": len(data)}

    @app.get("/api/video")
    def video_list():
        d = video_dir()
        return {"files": sorted(p.name for p in d.iterdir() if p.is_file()) if d.is_dir() else []}

    @app.get("/api/audio")
    def audio_list():
        d = audio_dir()
        return {"files": sorted(p.name for p in d.iterdir() if p.is_file()) if d.is_dir() else []}

    @app.post("/api/upload")
    async def upload(request: Request, dir_index: int, folder: str, filename: str):
        """Legt ein Referenzbild in <Referenzordner>/<Ordner-mit-Bindestrichen>/ ab. Nie ueberschreiben."""
        roots = ref_roots()
        if not 0 <= dir_index < len(roots):
            raise StudioError("Unbekannter Referenzordner.")
        name = "-".join(folder.split())
        name = re.sub(r"[^\w\-]", "", name, flags=re.UNICODE).strip("-.")
        if not name:
            raise StudioError("Ordnername fehlt oder enthaelt nur ungueltige Zeichen.")
        base = Path(filename).name
        stem = re.sub(r"[^\w\-]", "_", Path(base).stem, flags=re.UNICODE).strip("_") or "bild"
        suffix = Path(base).suffix.lower()
        if suffix not in IMAGE_SUFFIXES:
            raise StudioError(f"Dateityp {suffix or '?'} nicht erlaubt (png, jpg, jpeg, webp).")
        if int(request.headers.get("content-length") or 0) > MAX_UPLOAD:
            raise StudioError("Datei zu gross (max. 50 MB).")
        data = await request.body()
        if not data or len(data) > MAX_UPLOAD:
            raise StudioError("Leere oder zu grosse Datei.")
        from PIL import Image
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.verify()
        except Exception:
            raise StudioError(f"{base} ist kein lesbares Bild.")
        target = roots[dir_index] / name
        target.mkdir(parents=True, exist_ok=True)
        for v in range(1, 1000):
            dest = target / (f"{stem}{suffix}" if v == 1 else f"{stem}_{v:02d}{suffix}")
            try:
                with open(dest, "xb") as f:
                    f.write(data)
                break
            except FileExistsError:
                continue
        else:
            raise StudioError("Kein freier Dateiname.")
        return {"saved": str(dest), "folder": name, "file": dest.name, "id": f"{dir_index}/{name}/{dest.name}"}

    # --- Module ---
    mods = modreg.discover(s.disabled_modules)
    modreg.register_all(app, type("Ctx", (), {"settings": s, "settings_store": settings_store, "client": client, "engine": engine})(), mods)

    @app.get("/api/system/load")
    def system_load():
        return sysinfo.snapshot(s.data_dir)

    @app.get("/api/home")
    def home():
        res = reviews.list()[:8]
        recent_cards = []
        for c in cards.list():
            try:
                m = (cards.folder(c["key"]) / "card.json")
                ts = m.stat().st_mtime if m.is_file() else cards.folder(c["key"]).stat().st_mtime
            except (OSError, StudioError):
                continue
            recent_cards.append((ts, c))
        recent_cards = [c for _, c in sorted(recent_cards, key=lambda x: x[0], reverse=True)[:6]]
        st = joblog.stats()
        if st.get("top_card"):
            try:
                tc = cards.get(st["top_card"]["key"])
                st["top_card"]["title"] = tc.get("display_name") or st["top_card"]["key"].split("/", 1)[-1]
            except StudioError:
                st["top_card"] = None
        return {"job": job(), "queue_length": len(jobs.queue), "recent_results": res, "recent_cards": recent_cards,
                "stats": st, "load_supported": sysinfo.supported()}

    @app.get("/api/modules")
    def modules_list():
        return modreg.public(mods)

    # --- Karten / Kartei ---
    cards = CardStore(ref_roots(), skip_names=set(MODEL_FOLDERS.values()))

    @app.get("/api/cards")
    def cards_list():
        return cards.list()

    @app.get("/api/card")
    def card_get(key: str):
        return cards.get(key)

    @app.post("/api/card-trash")
    def card_trash(body: dict):
        """Ganze Karte (Ordner mit allen Bildern und Angaben) in den Papierkorb legen. Nie endgueltig."""
        key = str(body.get("key", ""))
        folder = cards.folder(key)
        root = ref_roots()[int(key.split("/", 1)[0])]
        return {"trashed_files": trash.move_folder_to_trash(root, folder)}

    @app.post("/api/card-create")
    def card_create(body: dict):
        """Neue Karte fuer Charakter, Ort oder Requisit anlegen (Bilder spaeter hochladen oder erzeugen)."""
        return cards.create(str(body.get("name", "")), str(body.get("category", "")), body.get("fields") or {})

    @app.get("/api/card-image")
    def card_image(key: str, filename: str, thumb_: int = 1):
        p = cards.image(key, filename)
        return thumb(p, 640) if thumb_ else FileResponse(p)

    @app.put("/api/card")
    def card_put(c: CardIn):
        return cards.set_card(c.key, c.fields)

    @app.put("/api/card-image-info")
    def card_info_put(i: InfoIn):
        return cards.set_info(i.key, i.filename, i.fields)

    @app.post("/api/card-image-rename")
    def card_img_rename(m: ManageIn):
        return cards.rename_image(m.key, m.filename, m.new_name)

    @app.post("/api/card-image-move")
    def card_img_move(m: ManageIn):
        return cards.move_image(m.key, m.filename, m.target_folder)

    @app.post("/api/card-image-trash")
    def card_img_trash(m: ManageIn):
        return cards.trash_image(m.key, m.filename)

    @app.post("/api/card-image-category")
    def card_img_cat(m: ManageIn):
        return cards.set_image_category(m.key, m.filename, m.category)

    @app.post("/api/card-category")
    def card_cat(m: ManageIn):
        return cards.set_folder_category(m.key, m.category)

    @app.post("/api/card-rename")
    def card_rename(m: ManageIn):
        return cards.rename_folder(m.key, m.new_name)

    @app.get("/api/ref-image")
    def ref_image(id: str, thumb_: int = 1, size: int = 360):
        p = ref_path(id)
        return thumb(p, max(120, min(size, 1024))) if thumb_ else FileResponse(p)

    # --- Erzeugen ---
    def module_policy(module_id: str, internal: bool = False) -> str:
        """Richtlinie des Moduls; Module ohne eigenes Erzeugen (`generates: false`) nur fuer eigene Assistenten (internal), nie ueber /api/generate."""
        m = next((x for x in mods if x["id"] == module_id), None)
        if not m or not m["enabled"] or m["status"] != "active" or (m.get("generates") is False and not internal):
            raise StudioError(f"Modul '{module_id}' ist nicht verfuegbar.")
        return (m.get("policy") or {}).get("content", "mixed")

    def ensure_content_rules(refs, scene: str, nsfw: bool, module_id: str):
        """Alle Inhaltsregeln (NSFW, Altersmodus, Herkunft, Modul-Richtlinie) zentral in content_policy.check_request."""
        info = []
        for r in refs:
            d = content_policy.describe_ref(Path(r.path), cards)
            info.append({**d, "role": r.role})
        content_policy.check_request(scene=scene, nsfw_flag=nsfw, refs=info, module_policy=module_policy(module_id))

    def audio_path(name: str | None):
        if not name:
            return None
        p = (audio_dir() / Path(name).name)
        if not p.is_file():
            raise StudioError(f"Audio-Referenz '{name}' nicht gefunden (zuerst hochladen).")
        return str(p)

    def source_path(rel: str | None):
        if not rel:
            return None
        v = reviews.video_of(reviews.resolve(rel))
        if not v:
            raise StudioError("Zu diesem Ergebnis gibt es keinen Clip.")
        return str(v)

    def video_path(name: str):
        p = video_dir() / Path(name).name
        if not p.is_file():
            raise StudioError(f"Video-Referenz '{name}' nicht gefunden (zuerst hochladen).")
        return str(p)

    def has_style_lora(loras) -> bool:
        """Mindestens eine aktive LoRA (Staerke != 0) mit Katalog-Typ "style"."""
        for x in loras or []:
            e = engine.catalog.get(str(x.get("file", "")))
            try:
                s = float(x.get("strength", 1) or 0)
            except (TypeError, ValueError):
                s = 0
            if e and e.type == "style" and x.get("enabled", True) and s != 0:
                return True
        return False

    def build_request(g: GenIn):
        if g.fmt not in formats.RATIOS:
            raise StudioError(f"Unbekanntes Format '{g.fmt}'.")
        limit = MAX_COUNT_EXPERT if expert() else MAX_COUNT
        if g.count > limit:
            raise StudioError(f"Anzahl hoechstens {limit}" + ("" if expert() else " (Experten-Modus erlaubt mehr)."))
        if g.engine not in ENGINES:
            raise StudioError(f"Unbekannte Engine '{g.engine}'.")
        refs = []
        for r in g.refs:
            p = ref_path(r.id)
            refs.append(Reference(path=str(p), role=r.role, name=r.name))
        pose_src = None
        if g.pose_source:
            if not g.workflow_id or "pose_map" not in (registry.get(g.workflow_id).data.get("needs") or []):
                raise StudioError("Eine Pose-Quelle gibt es nur bei einem Pose-Workflow (bitte den Workflow waehlen).")
            if g.test_workflows:
                raise StudioError("Der Testmodus nimmt keine Pose-Quelle.")
            pose_src = str(ref_path(g.pose_source))
        # die Pose-Quelle ist ein Foto einer Person: dieselben Inhaltsregeln wie fuer eine Personen-Referenz
        ensure_content_rules(refs + ([Reference(path=pose_src, role="character", name="Pose-Quelle")] if pose_src else []), g.scene, g.nsfw, g.module)
        scene = g.scene
        mod = next((x for x in mods if x["id"] == g.module), {})
        if mod.get("no_persons"):
            if g.nsfw or any(r.role == "character" for r in refs):
                raise StudioError(f"Im Modul '{mod['title']}' gibt es keine Personen-Referenzen und keinen Erwachsenen-Inhalt.")
        tpl = mod.get("prompt_template")
        if mod.get("style_prompt_template") and has_style_lora(g.loras):
            tpl = mod["style_prompt_template"]  # Foto-Vorlage ueberstimmt Stil-LoRAs (modelltests.md, 2026-12-10)
        if tpl and "{scene}" in tpl:
            scene = tpl.replace("{scene}", g.scene.strip())
        mode = "generate"
        if g.workflow_id:
            mode = registry.get(g.workflow_id).mode
        return GenerationRequest(
            scene=scene, refs=refs, fmt=g.fmt, quality=g.quality, engine=g.engine, mode=mode,
            workflow_id=g.workflow_id, project=g.project or "default", name=g.name or "scene", seed=g.seed,
            count=g.count, vars=g.vars or None, single_subject=g.single_subject, realism=g.realism,
            raw_prompt=g.raw_prompt, width=g.width, height=g.height, expert=expert(), nsfw=g.nsfw, module=g.module,
            audio=audio_path(g.audio), source_video=source_path(g.source), videos=[video_path(v) for v in g.videos], video_secs=g.video_secs,
            loras=[{"file": str(x.get("file", "")), "strength": x.get("strength"), "enabled": bool(x.get("enabled", True))} for x in g.loras][:16],
            commercial=g.commercial, pose_source=pose_src, prompt_assist=prompt_assistant.protocol_note(g.prompt_assist, g.scene))

    def ensure_allowed(spec, req=None):
        """Modul-Richtlinie (youth_safe) und VRAM pruefen; VRAM-Sperre nur im Normalmodus."""
        if req is not None:
            try:
                spec.check_vars({**spec.defaults, **(getattr(req, "vars", None) or {})})
            except WorkflowError as e:
                raise StudioError(str(e))
            minors = any(r.role == "character" and cards.age_mode_of(Path(r.path)) == "minor" for r in req.refs) \
                or bool(req.pose_source and cards.age_mode_of(Path(req.pose_source)) == "minor")
            if module_policy(req.module, internal=True) == "sfw_only" or minors:
                if not spec.data.get("youth_safe", False):
                    raise StudioError(f"{spec.id} ist fuer den Kinder-/Jugend-Modus nicht freigegeben (youth_safe fehlt im Manifest).")
                if spec.data.get("youth_only", False) and req.module != "character_youth":
                    raise StudioError(f"{spec.id} ist fuer Kinder-/Jugend-Karten nur unter Charakter > Kinder und Jugend nutzbar (youth_only).")
            if any(x.get("enabled", True) for x in req.loras) and (module_policy(req.module, internal=True) == "sfw_only" or minors):
                raise StudioError("Im Kinder-/Jugend-Modus sind keine frei gewaehlten LoRAs erlaubt.")
        if expert():
            return
        need = spec.data.get("min_vram_gb", 8)
        vram = _gpu_info()["effective_vram_gb"] or 8.0
        if vram + 0.5 < need:
            raise StudioError(f"{spec.id} braucht ca. {need:g} GB VRAM (erkannt: {vram:g} GB). "
                              "Der Experten-Modus in den Einstellungen schaltet es frei.")

    @app.post("/api/preview")
    def preview(g: GenIn):
        req = build_request(g)
        spec = registry.get(req.workflow_id) if req.workflow_id else registry.select(req.engine, req.mode, len(req.refs))
        ensure_allowed(spec, req)
        prompt = req.scene if req.raw_prompt or spec.data.get("force_raw_prompt") or not req.refs else build_prompt(
            req.scene, req.refs, req.single_subject, spec.data.get("ref_label", "Image {n}"))
        warnings = [] if req.realism else [f"Filter-Wort im Prompt: '{w}'" for w in filter_words(prompt)]
        if req.realism:
            prompt = f"{prompt} {REALISM_SUFFIX}"
        tips = []
        n_people = sum(1 for r in req.refs if r.role == "character")
        if n_people >= 3 and req.engine == "qwen":
            tips.append("Ab 3 Figuren vermischt Qwen Merkmale: besser Klein 9B oder MiniMax H3.")
        chars = [r for r in req.refs if r.role == "character"]
        if req.engine in ("qwen", "qwen21") and len(chars) >= 2 and len({Path(r.path).parent for r in chars}) < len(chars):
            tips.append("Zwei Bilder derselben Person: Qwen zeigt die Person dann oft doppelt (zwei Frauen im Bild). Nur ein Bild der Person nehmen; Bild 2 für Outfit oder Szene.")
        if any(r.role == "location" for r in req.refs) and n_people:
            tips.append("Ortsreferenzen am besten ohne Personen, sonst werden Personen und Gegenstaende mitgenommen.")
        if req.engine == "h3image" and len(req.refs) > 4:
            tips.append("MiniMax H3 schafft auf 8 GB hoechstens 4 Referenzen (Experten-Modus: ungetestet).")
        if req.realism and req.engine == "qwen":
            tips.append("Fuer stilisierte Figuren (Puppen, Illustration) den Realismus-Modus NICHT verwenden.")
        picked, lora_warnings = engine.check_loras(spec, req)
        warnings = warnings + lora_warnings
        if req.pose_source:
            tips.append("Bild 1 entsteht beim Erzeugen: das Studio macht aus dem Foto der Pose-Quelle mit pose.extract.1 eine Pose-Map (wird als Zwischenergebnis gespeichert).")
        elif "pose_map" in (spec.data.get("needs") or []):
            if pose_map_is_empty(req.refs[0].path if req.refs else None):
                warnings.append("Bild 1 ist eine leere Pose-Map (kein Skelett erkannt). Die Erzeugung wird abgelehnt.")
            warnings += pose_map_warnings(req.refs[0].path if req.refs else None)
        w, h = cap_edge(*resolve_size(req.fmt, spec.data.get("force_quality", req.quality), req.width, req.height, req.expert),
                        spec.data.get("max_edge")) if spec.size_from == "format" else (None, None)
        return {"workflow": spec.id, "n_refs_needed": spec.n_refs, "prompt": prompt, "warnings": warnings,
                "tips": tips, "size": [w, h], "loras": picked}

    def card_keys(req) -> list[str]:
        out = []
        for r in req.refs:
            try:
                k = cards.key_of(Path(r.path))
            except Exception:
                k = None
            if k and k not in out:
                out.append(k)
        return out

    def test_candidates(n_refs: int) -> list[dict]:
        """Workflows, die der Testmodus verwenden darf: Modus 'generate', ohne Zusatzvariablen, passend zur Referenzzahl."""
        out = []
        for w in registry.specs:
            d = w.data
            reason = None
            if w.mode != "generate" or w.vars or (w.data.get("lora_slot") or {}).get("default"):
                reason = "nur Erzeugen-Workflows ohne Zusatzwerte und ohne feste LoRA-Auswahl"
            elif not d["refs"]["min"] <= n_refs <= d["refs"]["max"] or w.n_refs != n_refs:
                reason = f"braucht {w.n_refs} Referenz(en)"
            else:
                try:
                    ensure_allowed(w)
                except StudioError as e:
                    reason = str(e)
            out.append({"id": w.id, "engine": w.engine, "label": ENGINES.get(w.engine, w.engine).split(" (")[0],
                        "refs": w.n_refs, "min_vram_gb": d.get("min_vram_gb", 8), "experimental": bool(d.get("experimental")),
                        "tested": d.get("tested") or None, "usable": reason is None, "reason": reason})
        return out

    @app.get("/api/test/candidates")
    def test_candidates_list(refs: int = 0):
        return test_candidates(max(0, min(refs, 16)))

    @app.post("/api/generate")
    def generate(g: GenIn):
        req = build_request(g)
        summary_base = {"scene": req.scene[:120], "format": req.fmt, "refs": len(req.refs), "name": req.name,
                        "project": req.project, "module": req.module, "cards": card_keys(req), **({"pose_source": Path(req.pose_source).name} if req.pose_source else {})}
        if g.test_workflows:
            if len(set(g.test_workflows)) != len(g.test_workflows):
                raise StudioError("Ein Modell wurde mehrfach ausgewaehlt.")
            ok = {c["id"]: c for c in test_candidates(len(req.refs))}
            skipped, items = [], []
            seed = req.seed if req.seed is not None else int.from_bytes(__import__("os").urandom(3), "big")  # gleicher Seed fuer alle Modelle
            for wid in g.test_workflows:
                c = ok.get(wid)
                if not c or not c["usable"]:
                    skipped.append({"id": wid, "reason": (c or {}).get("reason") or "unbekannt"})
                    continue
                spec = registry.get(wid)
                try:
                    ensure_allowed(spec, req)
                except StudioError as e:
                    skipped.append({"id": wid, "reason": str(e)})
                    continue
                items.append(dataclasses.replace(req, workflow_id=wid, engine=spec.engine, mode=spec.mode, count=1, seed=seed,
                                                 name=f"{req.name}_{wid.replace('.', '-')}"))
            if not items:
                raise StudioError("Kein ausgewaehltes Modell ist verwendbar: " + "; ".join(f"{x['id']}: {x['reason']}" for x in skipped))
            job = jobs.start_test(items, {**summary_base, "workflow": f"Testmodus ({len(items)} Modelle)", "engine": "test"})
            return {"job": job["id"], "state": job.get("state", "running"), "position": job.get("position", 0), "skipped": skipped,
                    "merged": bool(job.get("merged")), "models": len(items)}
        spec = registry.get(req.workflow_id) if req.workflow_id else registry.select(req.engine, req.mode, len(req.refs))
        ensure_allowed(spec, req)
        n_given = len(req.refs) + (1 if req.pose_source else 0)
        if n_given != spec.n_refs:
            raise StudioError(f"{spec.id} braucht genau {spec.n_refs} Referenz(en), gewaehlt: {n_given}" + (" (inkl. Pose-Quelle)." if req.pose_source else "."))
        job = jobs.start(req, {**summary_base, "workflow": spec.id, "count": req.count, "engine": req.engine})
        return {"job": job["id"], "state": job.get("state", "running"), "position": job.get("position", 0)}

    @app.get("/api/queue")
    def queue_list():
        return {**jobs.listing(), "running": job()}

    @app.post("/api/queue/remove")
    def queue_remove(body: dict):
        if not jobs.remove(str(body.get("id", ""))):
            raise StudioError("Auftrag nicht (mehr) in der Warteschlange.")
        return jobs.listing()

    @app.post("/api/queue/clear")
    def queue_clear():
        return {"removed": jobs.clear(), **jobs.listing()}

    @app.post("/api/queue/remove-many")
    def queue_remove_many(body: dict):
        ids = body.get("ids")
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids) or len(ids) > 100:
            raise StudioError("Keine Auftraege ausgewaehlt.")
        n = jobs.remove_many(ids)
        if not n:
            raise StudioError("Keiner der Auftraege ist noch in der Warteschlange.")
        return {"removed": n, **jobs.listing()}

    @app.post("/api/queue/cancel-all")
    def queue_cancel_all(body: dict | None = None):
        """Alle wartenden entfernen und den laufenden abbrechen (die Oberflaeche fragt vorher nach)."""
        return {**jobs.cancel_all(), **jobs.listing()}

    @app.post("/api/queue/move")
    def queue_move(body: dict):
        if not jobs.move(str(body.get("id", "")), int(body.get("position", 1))):
            raise StudioError("Auftrag nicht (mehr) in der Warteschlange.")
        return jobs.listing()

    @app.post("/api/queue/pause")
    def queue_pause(body: dict | None = None):
        jobs.set_paused(bool((body or {}).get("paused", True)))
        return jobs.listing()

    @app.post("/api/job/cancel")
    def job_cancel(body: dict | None = None):
        if not jobs.cancel((body or {}).get("id")):
            raise StudioError("Es laeuft kein (passender) Auftrag.")
        return {"ok": True}

    @app.get("/api/job")
    def job():
        j = jobs.current
        if not j:
            return {"state": "idle"}
        return {k: j[k] for k in ("id", "state", "elapsed", "summary", "results", "error", "phase", "step",
                                  "max_steps", "eta_s", "index")} | {
            "results": [{**r, "path": reviews.rel(Path(r["path"])), **({"pose_map": reviews.rel(Path(r["pose_map"]))} if r.get("pose_map") else {})} for r in j["results"]],
            "has_preview": j["preview"] is not None, "preview_url": f"/api/job/preview?v={j['preview_v']}"}

    @app.get("/api/job/preview")
    def job_preview(v: int = 0):
        j = jobs.current
        if not j or j["preview"] is None:
            raise HTTPException(404, "Keine Vorschau.")
        return Response(j["preview"], media_type=j["preview_mime"], headers={"Cache-Control": "no-store"})

    @app.post("/api/export")
    def export(e: ExportIn):
        """Kopiert freigegebene Ergebnisse (Bild, Sidecar, Freigabe-Notiz) in <Ergebnisordner>/_export/<Datum>_<Name>/."""
        import shutil
        from datetime import date
        if not e.paths or len(e.paths) > 500:
            raise StudioError("Keine oder zu viele Bilder ausgewaehlt.")
        base = s.data_dir / "_export"
        stem = f"{date.today():%Y-%m-%d}_{safe_folder(e.name or 'export')}"
        folder = base / stem
        n = 1
        while folder.exists():
            n += 1
            folder = base / f"{stem}_{n}"
        copied, skipped = [], []
        for rel in e.paths:
            p = reviews.resolve(rel)
            item = reviews.item(p)
            if e.only_approved and item["status"] != "approved":
                skipped.append({"path": rel, "reason": f"Status {item['status']} (nur freigegebene)"})
                continue
            folder.mkdir(parents=True, exist_ok=True)
            for src in ((p, reviews.sidecar(p), reviews.review_file(p)) if e.include_meta else (p,)):
                if src.is_file():
                    dest = folder / f"{p.parent.parent.name}_{p.parent.name}_{src.name}"
                    if not dest.exists():
                        shutil.copy2(src, dest)
            copied.append(rel)
        return {"folder": str(folder) if copied else None, "copied": copied, "skipped": skipped}

    # --- Produktionsprojekte (Phase 5): nur kopieren, nie ueberschreiben, Vorschau vor dem Schreiben ---
    def prod_items(paths: list[str]) -> list[dict]:
        if not paths or len(paths) > production.MAX_ITEMS:
            raise StudioError("Keine oder zu viele Bilder ausgewaehlt.")
        out = []
        for rel in dict.fromkeys(paths):
            p = reviews.resolve(rel)
            it = reviews.item(p, full=True)
            v = reviews.video_of(p)
            out.append({"rel": rel, "path": str(p), "status": it["status"], "meta": it.get("meta") or {}, "review": it.get("review") or {},
                        "sidecar": str(reviews.sidecar(p)), "video": str(v) if v else None, "project": p.relative_to(reviews.root).parts[0],
                        "date": p.parent.name, "name": p.stem, "fmt": (it.get("meta") or {}).get("format")})
        return out

    def prod_plan(pi: ProdPlanIn):
        pp = production.get_project(pi.id, s.production_file)
        plan = production.build_plan(pp, prod_items(pi.paths), include_meta=pi.include_meta, include_references=pi.include_references,
                                     include_real_photos=pi.include_real_photos, origin_of=cards.origin_of)
        return pp, plan

    @app.get("/api/production")
    def production_list():
        return {"projects": [production.status(p) for p in production.load_registry(s.production_file)]}

    @app.post("/api/production/register")
    def production_register(r: ProdRegisterIn):
        """Zielordner eintragen (nur die Registrierung; im Projektordner wird noch nichts angelegt)."""
        protected = [s.data_dir, ROOT, *ref_roots(), *([s.comfy_dir] if s.comfy_dir else [])]
        production.register(r.id.strip(), r.name, r.root, protected, r.studio_dir.strip() or "reference_studio", s.production_file)
        return production_list()

    @app.post("/api/production/unregister")
    def production_unregister(b: ProdIdIn):
        """Entfernt nur den Eintrag. Dateien im Produktionsprojekt bleiben unberuehrt."""
        production.unregister(b.id, s.production_file)
        return production_list()

    @app.post("/api/production/connect")
    def production_connect(b: ProdIdIn):
        """Legt <Projektordner>/<studio_dir>/ mit Unterordnern an. Nur mit ausdruecklicher Bestaetigung."""
        if not b.confirm:
            raise StudioError("Anlegen nicht bestaetigt.")
        res = production.connect(production.get_project(b.id, s.production_file))
        return {**res, **production_list()}

    @app.post("/api/production/plan")
    def production_plan(pi: ProdPlanIn):
        """Vorschau (Trockenlauf): schreibt nichts."""
        _pp, plan = prod_plan(pi)
        return production.public_plan(plan)

    @app.post("/api/production/apply")
    def production_apply(pi: ProdPlanIn):
        """Kopiert nach der Vorschau. Nur mit Bestaetigung und nur, wenn der Stand der Vorschau entspricht."""
        if not pi.confirm or not pi.plan_id:
            raise StudioError("Bitte zuerst die Vorschau ansehen und das Kopieren bestaetigen.")
        pp, plan = prod_plan(pi)
        res = production.apply_plan(pp, plan, pi.plan_id)
        now = __import__("datetime").datetime.now().isoformat(timespec="seconds")
        for rel in dict.fromkeys(pi.paths):
            files = [d for d in res["done"] if d["source"].get("path") == rel]
            if not any(d["kind"] == "approved" for d in files):
                continue
            old = [x for x in (reviews.item(reviews.resolve(rel), full=True).get("review", {}).get("production") or []) if x.get("id") != pp["id"]]
            reviews.set_extra(rel, "production", old + [{"id": pp["id"], "name": pp["name"], "at": now,
                                                          "files": [{"file": d["dest"], "kind": d["kind"], "sha256": d["sha256"]} for d in files]}])
        return {k: v for k, v in res.items() if k != "done"}

    @app.post("/api/production/archive")
    def production_archive(b: ProdArchiveIn):
        if not b.confirm:
            raise StudioError("Archivieren nicht bestaetigt.")
        return production.archive(production.get_project(b.id, s.production_file), b.name)

    # --- Papierkorb: markierte Bilder, alles loeschen, endgueltig leeren ---
    @app.post("/api/results/trash")
    def results_trash(t: TrashIn):
        """Markierte Ergebnisse (Bild + Begleitdateien) in den Papierkorb legen."""
        if not t.paths or len(t.paths) > 500:
            raise StudioError("Keine oder zu viele Bilder ausgewaehlt (max. 500).")
        n = 0
        for rel in t.paths:
            trash.move_to_trash(s.data_dir, reviews.resolve(rel))
            n += 1
        return {"trashed": n}

    @app.post("/api/refs/trash")
    def refs_trash(t: TrashIn):
        """Markierte Referenzbilder in den Papierkorb ihres Referenzordners legen."""
        if not t.ids or len(t.ids) > 500:
            raise StudioError("Keine oder zu viele Bilder ausgewaehlt (max. 500).")
        n = 0
        for i in t.ids:
            p = ref_path(i)
            root = ref_roots()[int(i.split("/", 1)[0])]
            trash.move_to_trash(root, p)
            n += 1
        return {"trashed": n}

    @app.get("/api/purge/preview")
    def purge_preview():
        return trash.purge_preview(s.data_dir, ref_roots())

    @app.post("/api/purge")
    def purge(p: PurgeIn):
        """Alles in den Papierkorb legen (Ergebnisse, Referenzen, Karteien). Nur mit getippter Bestaetigung."""
        if p.confirm_text != trash.CONFIRM_PURGE:
            raise StudioError(f"Bestaetigung falsch: bitte exakt '{trash.CONFIRM_PURGE}' eingeben.")
        if jobs.busy() or jobs.queue:
            raise StudioError("Es laufen oder warten Auftraege. Erst abwarten oder abbrechen.")
        dd = s.data_dir.resolve()
        for r in ref_roots():
            if r == dd or dd in r.parents or r in dd.parents:
                raise StudioError(f"Ergebnisordner und Referenzordner ueberlappen ({r}). Sicherheitshalber wird nichts geloescht.")
        bad = [x for x in p.scopes if x not in ("results", "references", "cards")]
        if bad or not p.scopes:
            raise StudioError("scopes: results, references und/oder cards.")
        return {x: trash.purge(x, s.data_dir, ref_roots()) for x in dict.fromkeys(p.scopes)}

    @app.get("/api/trash")
    def trash_list():
        roots = [s.data_dir.resolve()] + ref_roots()
        return trash.trash_info(roots)

    @app.post("/api/trash/empty")
    def trash_empty(body: dict):
        """ENDGUELTIG loeschen (Papierkoerbe von Ergebnissen und Referenzordnern). Getippte Bestaetigung noetig."""
        if body.get("confirm_text") != trash.CONFIRM_EMPTY:
            raise StudioError(f"Bestaetigung falsch: bitte exakt '{trash.CONFIRM_EMPTY}' eingeben.")
        return {"deleted_files": trash.empty_trash([s.data_dir.resolve()] + ref_roots())}

    # --- Formate, Einstellungen, ComfyUI-Steuerung ---
    @app.get("/api/formats")
    def formats_list():
        return formats.describe()

    def _gpu_info() -> dict:
        try:
            stats = client.status()
        except StudioError:
            stats = None
        det = gpu.detect(stats)
        ov = settings_store.load()["vram_gb_override"]
        vram = ov if ov else (det or {}).get("vram_gb")
        return {"name": (det or {}).get("name"), "vram_gb": (det or {}).get("vram_gb"), "detected": bool(det),
                "source": (det or {}).get("source"), "effective_vram_gb": vram, "tier": gpu.tier(vram)}

    @app.get("/api/settings")
    def settings_get():
        cur = settings_store.load()
        g = _gpu_info()
        return {**cur, "gpu": {k: g[k] for k in ("name", "vram_gb", "detected", "source")},
                "vram_tier": g["tier"], "effective_vram_gb": g["effective_vram_gb"]}

    @app.put("/api/settings")
    def settings_put(body: dict):
        settings_store.update(body)
        return settings_get()

    @app.get("/api/comfy")
    def comfy_state():
        return comfy_proc.state()

    @app.post("/api/comfy/start")
    def comfy_start(body: dict | None = None):
        extra = (body or {}).get("extra_args")
        if extra is None:
            extra = settings_store.load()["comfy_extra_args"]
        return comfy_proc.start(extra)

    @app.post("/api/comfy/stop")
    def comfy_stop():
        if jobs.busy():
            raise StudioError("Es laeuft ein Auftrag. Erst abwarten, dann ComfyUI beenden.")
        return comfy_proc.stop()

    @app.get("/api/comfy/log")
    def comfy_log(since: int = 0):
        return comfy_proc.log(since)

    # --- Ergebnisse und Freigabe ---
    @app.get("/api/results")
    def results():
        return reviews.list()

    @app.get("/api/result")
    def result(path: str):
        return reviews.item(reviews.resolve(path), full=True)

    @app.get("/api/result-image")
    def result_image(path: str, thumb_: int = 0, size: int = 360):
        p = reviews.resolve(path)
        return thumb(p, max(120, min(size, 1024))) if thumb_ else FileResponse(p)

    @app.get("/api/result-video")
    def result_video(path: str):
        """Clip zu einem Ergebnis (Vorschaubild = Ergebnis, Clip liegt daneben); unterstuetzt Teilabrufe fuer den Player."""
        v = reviews.video_of(reviews.resolve(path))
        if not v:
            raise HTTPException(404, "Zu diesem Ergebnis gibt es keinen Clip.")
        return FileResponse(v, media_type={".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime"}[v.suffix.lower()])

    @app.post("/api/review")
    def review(r: ReviewIn):
        return reviews.set_status(r.path, r.status, r.note, r.reasons)

    @app.post("/api/qc")
    def qc(q: QcIn):
        p = reviews.resolve(q.path)
        meta = reviews.item(p, full=True)["meta"]
        chars = [str(ref_path(i)) for i in q.ref_ids] or [
            x["file"] for x in meta.get("references", []) if x.get("role") == "character" and Path(x["file"]).is_file()]
        if not chars:
            raise StudioError("Keine Vergleichsreferenz: im Sidecar fehlt eine auffindbare Charakter-Referenz, bitte eine aus der Bibliothek waehlen.")
        from ..qc.face import FaceEngine, verdict
        with face_lock:
            fe = face_holder.setdefault("e", FaceEngine())
            spec = registry.spec_for(meta)
            res = fe.compare(str(p), chars, any_face=q.any_face, same_person=bool(spec and spec.data.get("faces_same_person")))
        res["verdict"] = verdict(res["mean_similarity"])
        res["any_face"] = q.any_face
        for e in res["references"]:
            e["verdict"] = verdict(e["similarity"])
        return reviews.set_qc(q.path, res)

    @app.post("/api/promote")
    def promote(pr: PromoteIn):
        """Kopiert ein Ergebnis als neue Referenz nach <reference_dir>/<modellname>/ (nie ueberschreiben, Status bleibt)."""
        import shutil
        p = reviews.resolve(pr.path)
        try:
            side0 = json.loads(reviews.sidecar(p).read_text("utf-8")) if reviews.sidecar(p).is_file() else {}
        except ValueError:
            side0 = {}
        real0 = any(r.get("role") == "character" and Path(r.get("file", "")).is_file()
                    and cards.origin_of(Path(r["file"])) == "real_photo" for r in side0.get("references", []))
        if content_policy.age_mode(pr.age) == content_policy.MINOR and (pr.origin == "real_photo" or real0):
            raise StudioError("Kinder-/Jugend-Charaktere nur als erfundene Figur: keine Fotos realer Kinder.")
        if pr.category:
            if not pr.name.strip():
                raise StudioError("Bitte einen Namen fuer die Ablage angeben.")
            ri = cards.category_root(pr.category)
            root = s.reference_dirs[ri].resolve()
            folder = root / safe_folder(pr.name)
            pr.dir_index = ri
        else:
            if not 0 <= pr.dir_index < len(s.reference_dirs):
                raise StudioError("Unbekannter Referenzordner.")
            root = s.reference_dirs[pr.dir_index].resolve()
            engine_name = reviews.item(p).get("engine") or "unbekannt"
            folder = root / MODEL_FOLDERS.get(engine_name, engine_name)
        folder.mkdir(parents=True, exist_ok=True)
        stem = f"{p.parent.parent.name}_{p.stem}"
        for v in range(1, 1000):
            dest = folder / (f"{stem}.png" if v == 1 else f"{stem}_{v:02d}.png")
            if not dest.exists() and not dest.with_suffix(".json").exists():
                break
        else:
            raise StudioError("Kein freier Dateiname.")
        with open(p, "rb") as src, open(dest, "xb") as out:
            shutil.copyfileobj(src, out)
        side = reviews.sidecar(p)
        if side.is_file():
            with open(dest.with_suffix(".json"), "xb") as out:
                out.write(side.read_bytes())
        if pr.group.strip():
            cards.set_group(dest, pr.group)
        # Herkunft vererben: stammt das Bild aus einer Foto-Referenz einer realen Person, bleibt es 'real_photo'
        try:
            side = json.loads(reviews.sidecar(p).read_text("utf-8")) if reviews.sidecar(p).is_file() else {}
        except ValueError:
            side = {}
        real = any(r.get("role") == "character" and Path(r.get("file", "")).is_file()
                   and cards.origin_of(Path(r["file"])) == "real_photo" for r in side.get("references", []))
        origin = "real_photo" if real else ("fictional" if pr.origin in ("", "fictional") else "real_photo")
        cards.set_origin(dest, origin)
        if pr.age.strip() or (pr.origin == "fictional" and not real and pr.category):
            # Alter/Herkunft der Figur in die Karte des Zielordners schreiben (Selbstauskunft des Benutzers)
            key = f"{pr.dir_index}/{dest.parent.name}"
            fields = {}
            if pr.age.strip():
                fields["age"] = pr.age.strip()
            if not real and pr.origin == "fictional":
                fields["origin"] = "fictional"
            if fields:
                cards.set_card(key, fields) if (dest.parent / "card.json").is_file() else cards.set_card_new(key, fields)
        return {"saved": str(dest), "id": f"{pr.dir_index}/{dest.relative_to(root).as_posix()}"}

    # --- Bilderkennung (Vorschlaege) ---
    classifier = Classifier()
    dl_state = {"running": False, "error": None, "progress": {}}
    face_holder2 = {}

    # --- Charakter-Editor, Stufe 1: Referenzpaket aus einem Foto (docs/CHARAKTER_EDITOR.md) ---
    def editor_finish(entry):
        """Auftrag des Editors beendet: Zustand in der Kartenmappe nachfuehren (Ergebnis wartet auf die Freigabe des Benutzers)."""
        dr = (entry.get("summary") or {}).get("draft")
        if dr:
            try:
                d = cd.load(s.data_dir, dr["id"])
                rnd = next(r for r in d["rounds"] if r["n"] == dr["round"] and r.get("job") == entry["id"])
                paths = [reviews.rel(Path(x)) for x in (entry.get("result_paths") or []) if x]
                if paths:
                    rnd.update(status="review", results=paths, error="")
                elif entry["state"] == "cancelled":
                    rnd.update(status="cancelled", error="")
                else:
                    rnd.update(status="failed", error=entry.get("error") or "Fehlgeschlagen.")
                cd.save(s.data_dir, d)
            except (StudioError, StopIteration, KeyError, OSError, ValueError):
                pass
            return
        ed = (entry.get("summary") or {}).get("editor")
        if not ed:
            return
        try:
            folder = cards.folder(ed["key"])
            st = ce.load(folder)
            if ed.get("upscale"):
                u = st["upscales"].get(ed["upscale"])
                if u and u.get("job") == entry["id"]:
                    paths = entry.get("result_paths") or []
                    if entry["state"] == "done" and paths and paths[0]:
                        u.update(status="review", result=reviews.rel(Path(paths[0])), error="")
                    elif entry["state"] == "cancelled":
                        u.update(status="cancelled", error="")
                    else:
                        u.update(status="failed", error=entry.get("error") or "Fehlgeschlagen.")
                    ce.save(folder, st)
                return
            if ed.get("video"):
                v = next((x for x in st["videos"] if x.get("job") == entry["id"]), None)
                if v:
                    paths = entry.get("result_paths") or []
                    if entry["state"] == "done" and paths and paths[0]:
                        v.update(status="done", result=reviews.rel(Path(paths[0])), error="")
                    elif entry["state"] == "cancelled":
                        v.update(status="cancelled", error="")
                    else:
                        v.update(status="failed", error=entry.get("error") or "Fehlgeschlagen.")
                    ce.save(folder, st)
                return
            step = st["steps"].get(ed["step"])
            if not step or step.get("job") != entry["id"]:
                return
            paths = entry.get("result_paths") or []
            if entry["state"] == "done" and paths and paths[0]:
                step.update(status="review", result=reviews.rel(Path(paths[0])), error="")
            elif entry["state"] == "cancelled":
                step.update(status="cancelled", error="")
            else:
                step.update(status="failed", error=entry.get("error") or "Fehlgeschlagen.")
            ce.save(folder, st)
        except (StudioError, OSError, KeyError, ValueError):
            pass

    def editor_state(key: str) -> dict:
        folder = cards.folder(key)
        st = ce.load(folder)
        known = {e["id"] for e in jobs.queue} | {h["id"] for h in jobs.history}
        if jobs.current:
            known.add(jobs.current["id"])
        changed = False
        for s_ in [*st["steps"].values(), *st["videos"], *st["upscales"].values()]:
            if s_.get("status") == "running" and s_.get("job") not in known:
                s_.update(status="failed", error="Der Auftrag ist nicht mehr bekannt (Studio neu gestartet?).")
                changed = True
        if changed:
            ce.save(folder, st)
        card = cards.get(key)
        imgs = [i["name"] for i in card["images"]]
        mode = card["fields"]["age_mode"]
        allowed, reason = True, ""
        if mode == content_policy.MINOR:
            ok_wf = all(registry.get(x["workflow"]).data.get("youth_safe", False) for x in ce.STEPS.values())
            if card["fields"]["origin_effective"] != "fictional":
                allowed, reason = False, "Kinder-/Jugend-Figuren nur mit Herkunft 'erfundene Figur' (keine Fotos realer Kinder)."
            elif not ok_wf:
                allowed, reason = False, "Die Workflows des Referenzpakets sind fuer den Kinder-/Jugend-Modus noch nicht freigegeben (youth_safe)."
        return {"key": key, "card": {"title": card["fields"]["display_name"], "age_mode": mode, "origin": card["fields"]["origin_effective"]},
                "photo": st["photo"] if st["photo"] in imgs else "", "images": imgs,
                "steps": [ce.step_view(st, n) for n in ce.STEPS], "videos": st["videos"][-6:][::-1], "upscale_sources": r2v.upscale_sources(st),
                "defaults": {"background": ce.DEFAULT_BACKGROUND, "expressions": ce.DEFAULT_EXPRESSIONS},
                "youth": mode == content_policy.MINOR, "style": st.get("style", "illustration") if mode == content_policy.MINOR else "photo",
                "allowed": allowed, "reason": reason}

    @app.get("/api/character/editor")
    def character_editor(key: str):
        return editor_state(key)

    @app.get("/api/character/export")
    def character_export_info(key: str):
        st = ce.load(cards.folder(key))
        return {"candidates": r2v.candidates(st), "max_images": r2v.MAX_IMAGES}

    class VideoIn(BaseModel):
        key: str
        ids: list[str]
        action: str = ""
        size: str = "klein"
        frames: int = 22

    @app.post("/api/character/video")
    def character_video(b: VideoIn):
        """Kurzer Ref2Video-Clip aus den gewaehlten, freigegebenen Paketbildern (Auftrag in der Warteschlange, Ergebnis ungeprueft)."""
        if b.size not in r2v.VIDEO_SIZES or b.frames not in r2v.VIDEO_FRAMES:
            raise StudioError("Ungueltige Groesse oder Laenge.")
        if not r2v.VIDEO_MIN_REFS <= len(set(b.ids)) <= r2v.VIDEO_MAX_REFS:
            raise StudioError(f"Fuer den Clip {r2v.VIDEO_MIN_REFS} bis {r2v.VIDEO_MAX_REFS} Bilder waehlen.")
        folder = cards.folder(b.key)
        st = ce.load(folder)
        photo = st.get("photo")
        youth = bool(photo) and cards.age_mode_of(cards.image(b.key, photo)) == content_policy.MINOR
        if youth and cards.origin_of(cards.image(b.key, photo)) != "fictional":
            raise StudioError("Kinder-/Jugend-Figuren nur mit ausdruecklich gesetzter Herkunft 'erfundene Figur' (keine Fotos realer Kinder).")
        if any(v.get("status") == "running" for v in st["videos"]):
            raise StudioError("Ein Clip laeuft schon oder wartet in der Warteschlange.")
        action = ce.clean_text(b.action, "Handlung") or r2v.DEFAULT_ACTION
        if youth:
            cd.check_youth(action, "Handlung")
        else:
            cd.check_sfw(action, "Handlung")
        prompt = r2v.video_prompt(len(set(b.ids)), action, st.get("style", "illustration") if youth else None)
        ids = list(dict.fromkeys(b.ids))
        refdir = cd.folder(s.data_dir) / "video_refs"
        refdir.mkdir(exist_ok=True)
        refs, used = [], []
        for _n, c, im in r2v.prepare(folder, st, ids, r2v.VIDEO_MAX_REFS):
            used.append(c)
            h = hashlib.sha1((str(folder) + c["id"] + c["file"] + str((folder / c["file"]).stat().st_mtime_ns)).encode()).hexdigest()[:16]
            f = refdir / f"{h}.png"
            if not f.is_file():
                im.save(f, "PNG")
            refs.append(Reference(path=str(f), role="character", name=""))
        info = [{**content_policy.describe_ref(folder / c["file"], cards), "role": "character"} for c in used]  # Herkunft/Alter der Quelldatei in der Kartenmappe
        content_policy.check_request(scene=prompt, nsfw_flag=False, refs=info, module_policy="sfw_only" if youth else "adult")
        spec = registry.get(f"h3.ref2video.{len(refs)}")
        w, h_ = r2v.VIDEO_SIZES[b.size]
        seed = int.from_bytes(__import__("os").urandom(3), "big")
        title = cards.get(b.key)["fields"]["display_name"]
        req = GenerationRequest(scene=prompt, refs=refs, fmt="16:9", quality="hd", engine="h3image", mode="generate", workflow_id=spec.id,
                                project="charakter_" + safe_folder(folder.name), name="clip", seed=seed, count=1,
                                vars={"VID_W": w, "VID_H": h_, "FRAMES": b.frames}, raw_prompt=True, expert=expert(),
                                module="character_youth" if youth else "character")
        ensure_allowed(spec, req)
        job = jobs.start(req, {"workflow": spec.id, "count": 1, "engine": "h3image", "scene": f"Clip: {title}"[:120], "format": "16:9", "refs": len(refs),
                               "name": f"{title}: Clip", "project": req.project, "module": req.module, "cards": [b.key], "editor": {"key": b.key, "video": True}})
        st["videos"].append({"job": job["id"], "status": "running", "action": action, "size": b.size, "frames": b.frames, "ids": ids, "seed": seed,
                             "result": None, "error": ""})
        ce.save(folder, st)
        return editor_state(b.key)

    class UpscaleIn(BaseModel):
        key: str
        id: str

    @app.post("/api/character/upscale")
    def character_upscale(b: UpscaleIn):
        """Ein Paketbild 2x hochskalieren (SeedVR2, ein Auftrag, Ergebnis ungeprueft bis zur Freigabe per Klick)."""
        folder = cards.folder(b.key)
        st = ce.load(folder)
        src = next((c for c in r2v.upscale_sources(st) if c["id"] == b.id), None)
        if not src:
            raise StudioError("Dieses Bild laesst sich nicht hochskalieren (nicht freigegeben, der ganze Bogen ist zu gross).")
        photo = st.get("photo")
        youth = bool(photo) and cards.age_mode_of(cards.image(b.key, photo)) == content_policy.MINOR
        if youth and cards.origin_of(cards.image(b.key, photo)) != "fictional":
            raise StudioError("Kinder-/Jugend-Figuren nur mit ausdruecklich gesetzter Herkunft 'erfundene Figur' (keine Fotos realer Kinder).")
        if (st["upscales"].get(b.id) or {}).get("status") == "running":
            raise StudioError("Dieses Bild wird schon hochskaliert oder wartet in der Warteschlange.")
        _n, c, im = r2v.prepare(folder, st, [b.id], 1)[0]
        refdir = cd.folder(s.data_dir) / "video_refs"
        refdir.mkdir(exist_ok=True)
        h = hashlib.sha1((str(folder) + c["id"] + c["file"] + str((folder / c["file"]).stat().st_mtime_ns)).encode()).hexdigest()[:16]
        f = refdir / f"{h}.png"
        if not f.is_file():
            im.save(f, "PNG")
        ref = Reference(path=str(f), role="character", name="")
        info = [{**content_policy.describe_ref(folder / c["file"], cards), "role": "character"}]
        content_policy.check_request(scene="upscale", nsfw_flag=False, refs=info, module_policy="sfw_only" if youth else "adult")
        spec = registry.get("seedvr2.upscale.1")
        seed = int.from_bytes(__import__("os").urandom(3), "big")
        title = cards.get(b.key)["fields"]["display_name"]
        req = GenerationRequest(scene="upscale", refs=[ref], fmt="16:9", quality="hd", engine="seedvr2", mode="generate", workflow_id=spec.id,
                                project="charakter_" + safe_folder(folder.name), name="hochskaliert", seed=seed, count=1, raw_prompt=True, expert=expert(),
                                module="character_youth" if youth else "character")
        ensure_allowed(spec, req)
        job = jobs.start(req, {"workflow": spec.id, "count": 1, "engine": "seedvr2", "scene": f"Hochskalieren: {title}"[:120], "format": "16:9", "refs": 1,
                               "name": f"{title}: {c['label']} hochskalieren", "project": req.project, "module": req.module, "cards": [b.key],
                               "editor": {"key": b.key, "upscale": b.id}})
        st["upscales"][b.id] = {"status": "running", "job": job["id"], "seed": seed, "result": None, "approved": None, "error": ""}
        ce.save(folder, st)
        return editor_state(b.key)

    class UpscaleDecideIn(BaseModel):
        key: str
        id: str
        decision: str  # approve | reject

    @app.post("/api/character/upscale/decide")
    def character_upscale_decide(b: UpscaleDecideIn):
        """Freigabe/Ablehnung des hochskalierten Bildes, nur auf Klick. Freigabe legt eine Kopie in die Kartenmappe (nie ueberschreiben)."""
        import shutil
        if b.decision not in ("approve", "reject"):
            raise StudioError("Ungueltige Anfrage.")
        folder = cards.folder(b.key)
        st = ce.load(folder)
        u = st["upscales"].get(b.id) or {}
        src = next((c for c in r2v.upscale_sources(st) if c["id"] == b.id), None)
        if u.get("status") != "review" or not u.get("result") or not src:
            raise StudioError("Dieses Bild wartet nicht auf eine Entscheidung.")
        res = reviews.resolve(u["result"])
        if b.decision == "reject":
            reviews.set_status(u["result"], "rejected")
            u["status"] = "rejected"
            ce.save(folder, st)
            return editor_state(b.key)
        stem = f"{safe_folder(folder.name)}_{r2v.slug(src['label'])}_2x"
        for v in range(1, 1000):
            dest = folder / (f"{stem}.png" if v == 1 else f"{stem}_{v:02d}.png")
            if not dest.exists() and not any(folder.glob(dest.stem + ".*")):
                break
        else:
            raise StudioError("Kein freier Dateiname.")
        with open(res, "rb") as s_in, open(dest, "xb") as out:
            shutil.copyfileobj(s_in, out)
        side = reviews.sidecar(res)
        if side.is_file():
            with open(dest.with_suffix(".json"), "xb") as out:
                out.write(side.read_bytes())
        origin = cards.origin_of(folder / src["file"])
        cards.set_info(b.key, dest.name, {"title": f"{cards.get(b.key)['fields']['display_name']}: {src['label']}, 2x hochskaliert", "group": "Referenzpaket",
                                          "origin": origin if origin in ("fictional", "real_photo") else "real_photo",
                                          "notes": f"Charakter-Editor, SeedVR2 2x, Seed {u.get('seed')}. Vom Benutzer freigegeben."})
        reviews.set_status(u["result"], "approved")
        u.update(status="approved", approved=dest.name)
        ce.save(folder, st)
        return editor_state(b.key)

    class Ref2VideoExportIn(BaseModel):
        key: str
        ids: list[str]

    @app.post("/api/character/export")
    def character_export(b: Ref2VideoExportIn):
        """Referenzpaket fuer Ref2Video exportieren (neuer Ordner in der Kartenmappe, nur freigegebene Bilder, nur auf Klick)."""
        folder = cards.folder(b.key)
        return r2v.export(folder, ce.load(folder), b.ids, cards.get(b.key)["fields"]["display_name"])

    class IngredientsSuggestIn(BaseModel):
        key: str

    @app.post("/api/character/ingredients-suggest")
    def character_ingredients_suggest(b: IngredientsSuggestIn):
        """Bilder fuer den Ingredients-Bogen aus dem freigegebenen Referenzpaket einer Karte vorschlagen (neue Dateien im Kartenordner, nur auf Klick;
        keine automatische Freigabe, der Benutzer kann die Liste aendern). Auftrag und Inhaltsregeln greifen erst bei /api/generate."""
        folder = cards.folder(b.key)
        st = ce.load(folder)
        photo = st.get("photo")
        if photo:
            ph = cards.image(b.key, photo)
            if cards.age_mode_of(ph) == content_policy.MINOR and cards.origin_of(ph) != "fictional":
                raise StudioError("Kinder-/Jugend-Figuren nur mit ausdruecklich gesetzter Herkunft 'erfundene Figur' (keine Fotos realer Kinder).")
        res = ingredients_sheet.suggest_export(folder, st)
        return {**res, "refs": [{"id": f"{b.key}/{res['folder']}/{f['file']}", "label": f["label"]} for f in res["files"]]}

    class EditorStartIn(BaseModel):
        key: str
        step: str
        photo: str = ""
        background: str = ""
        details: str = ""
        expressions: list[str] = []

    @app.post("/api/character/editor/start")
    def character_editor_start(b: EditorStartIn):
        if b.step not in ce.STEPS:
            raise StudioError("Unbekannter Schritt.")
        folder = cards.folder(b.key)
        st = ce.load(folder)
        photo_name = b.photo or st["photo"]
        if not photo_name:
            raise StudioError("Bitte ein Foto der Figur waehlen.")
        photo = cards.image(b.key, photo_name)
        youth = cards.age_mode_of(photo) == content_policy.MINOR
        if youth and cards.origin_of(photo) != "fictional":
            raise StudioError("Kinder-/Jugend-Figuren nur mit ausdruecklich gesetzter Herkunft 'erfundene Figur' (keine Fotos realer Kinder).")
        if (st["steps"].get(b.step) or {}).get("status") == "running":
            raise StudioError("Dieser Schritt laeuft schon oder wartet in der Warteschlange.")
        sdef = ce.STEPS[b.step]
        refs = [Reference(path=str(photo), role="character", name="")]
        if sdef["needs"]:
            need = st["steps"].get(sdef["needs"]) or {}
            if need.get("status") != "approved" or not need.get("approved"):
                raise StudioError(f"Zuerst '{ce.STEPS[sdef['needs']]['title']}' erzeugen und freigeben.")
            refs.append(Reference(path=str(cards.image(b.key, need["approved"])), role="character", name=""))
        prompt, params = ce.build_prompt(b.step, b.background, b.details, b.expressions or None, youth, youth and st.get("style", "illustration") == "illustration")
        info = [{**content_policy.describe_ref(Path(r.path), cards), "role": r.role} for r in refs]
        content_policy.check_request(scene=prompt, nsfw_flag=False, refs=info, module_policy="sfw_only" if youth else "adult")
        spec = registry.get(sdef["workflow"])
        seed = int.from_bytes(__import__("os").urandom(3), "big")
        title = cards.get(b.key)["fields"]["display_name"]
        req = GenerationRequest(scene=prompt, refs=refs, fmt="16:9", quality="hd", engine="h3image", mode="generate", workflow_id=spec.id,
                                project="charakter_" + safe_folder(folder.name), name=b.step, seed=seed, count=1,
                                vars={"REFSIZE": "match"} if sdef["needs"] else None, raw_prompt=True, expert=expert(),
                                module="character_youth" if youth else "character")
        ensure_allowed(spec, req)
        if len(refs) != spec.n_refs:
            raise StudioError(f"{spec.id} braucht {spec.n_refs} Referenz(en).")
        job = jobs.start(req, {"workflow": spec.id, "count": 1, "engine": "h3image", "scene": f"{sdef['title']}: {title}"[:120], "format": "16:9",
                               "refs": len(refs), "name": f"{title}: {sdef['title']}", "project": req.project, "module": req.module,
                               "cards": [b.key], "editor": {"key": b.key, "step": b.step}})
        st["photo"] = photo_name
        st["steps"][b.step] = {"status": "running", "job": job["id"], "seed": seed, "params": params, "result": None, "approved": None, "error": ""}
        ce.save(folder, st)
        return editor_state(b.key)

    class EditorDecideIn(BaseModel):
        key: str
        step: str
        decision: str  # approve | reject

    @app.post("/api/character/editor/decide")
    def character_editor_decide(b: EditorDecideIn):
        """Freigabe oder Ablehnung: nur auf Klick des Benutzers. Freigabe legt das Bild als Kopie in die Kartenmappe (nie ueberschreiben)."""
        import shutil
        if b.step not in ce.STEPS or b.decision not in ("approve", "reject"):
            raise StudioError("Ungueltige Anfrage.")
        folder = cards.folder(b.key)
        st = ce.load(folder)
        s_ = st["steps"].get(b.step) or {}
        if s_.get("status") != "review" or not s_.get("result"):
            raise StudioError("Dieser Schritt wartet nicht auf eine Entscheidung.")
        res = reviews.resolve(s_["result"])
        if b.decision == "reject":
            reviews.set_status(s_["result"], "rejected")
            s_["status"] = "rejected"
            ce.save(folder, st)
            return editor_state(b.key)
        stem = f"{safe_folder(folder.name)}_{b.step}"
        for v in range(1, 1000):
            dest = folder / (f"{stem}.png" if v == 1 else f"{stem}_{v:02d}.png")
            if not dest.exists() and not any(folder.glob(dest.stem + ".*")):
                break
        else:
            raise StudioError("Kein freier Dateiname.")
        with open(res, "rb") as src, open(dest, "xb") as out:
            shutil.copyfileobj(src, out)
        side = reviews.sidecar(res)
        if side.is_file():
            with open(dest.with_suffix(".json"), "xb") as out:
                out.write(side.read_bytes())
        sdef = ce.STEPS[b.step]
        origin = cards.origin_of(cards.image(b.key, st["photo"])) if st["photo"] else "real_photo"
        cards.set_info(b.key, dest.name, {"title": f"{cards.get(b.key)['fields']['display_name']}: {sdef['title']}", "group": sdef["group"],
                                          "origin": origin if origin in ("fictional", "real_photo") else "real_photo",
                                          "notes": f"Charakter-Editor, Workflow {sdef['workflow']}, Seed {s_.get('seed')}. Vom Benutzer freigegeben."})
        reviews.set_status(s_["result"], "approved")
        s_.update(status="approved", approved=dest.name)
        ce.save(folder, st)
        return editor_state(b.key)

    # --- Charakter-Editor, Stufe 2: neue erfundene Figur aus einer Beschreibung ---
    def card_missing(d: dict) -> bool:
        """Fixierter Entwurf, dessen Karte es nicht mehr gibt (z. B. in der Kartei geloescht): darf verworfen werden."""
        if not d.get("card_key"):
            return False
        try:
            cards.folder(d["card_key"])
            return False
        except StudioError:
            return True

    def draft_view(d: dict) -> dict:
        known = {e["id"] for e in jobs.queue} | {h["id"] for h in jobs.history}
        if jobs.current:
            known.add(jobs.current["id"])
        changed = False
        for r in d["rounds"]:
            if r.get("status") == "running" and r.get("job") not in known:
                r.update(status="failed", error="Der Auftrag ist nicht mehr bekannt (Studio neu gestartet?).")
                changed = True
        if changed:
            cd.save(s.data_dir, d)
        youth = d.get("mode") == "youth"
        return {**d, "card_missing": card_missing(d), "mode": "youth" if youth else "adult", "fields_def": [{"id": k, "label": label} for k, label in (cd.YOUTH_FIELDS if youth else cd.FIELDS)],
                "types": list(cd.YOUTH_TYPES if youth else cd.TYPES), "strength_range": [cd.STRENGTH_MIN, cd.STRENGTH_MAX], "round_size": cd.ROUND_SIZE,
                "more_size": cd.MORE_SIZE, "styles": cd.YOUTH_STYLES, "age_range": [cd.YOUTH_MIN_AGE, cd.YOUTH_MAX_AGE] if youth else [18, 120]}

    class DraftIn(BaseModel):
        name: str
        age: int | str
        kind: str = "person"
        fields: dict = {}
        strength: float = 0.0
        mode: str = "adult"
        style: str = "illustration"

    @app.get("/api/character/drafts")
    def character_drafts():
        return [{**x, "card_missing": card_missing(x)} for x in cd.list_all(s.data_dir)]

    @app.get("/api/character/draft")
    def character_draft(id: str):
        return draft_view(cd.load(s.data_dir, id))

    @app.post("/api/character/draft")
    def character_draft_new(b: DraftIn):
        d = cd.new_draft(b.name, b.age, b.kind, b.fields, b.strength, b.mode, b.style)
        cd.save(s.data_dir, d)
        return draft_view(d)

    @app.put("/api/character/draft")
    def character_draft_update(id: str, b: DraftIn):
        d = cd.load(s.data_dir, id)
        if d.get("card_key"):
            raise StudioError("Diese Figur ist schon fixiert (Karte angelegt).")
        d = cd.update_fields(d, b.name, b.age, b.kind, b.fields, b.strength)
        cd.save(s.data_dir, d)
        return draft_view(d)

    @app.post("/api/character/draft/round")
    def character_draft_round(id: str):
        d = cd.load(s.data_dir, id)
        if d.get("card_key"):
            raise StudioError("Diese Figur ist schon fixiert (Karte angelegt).")
        if any(r.get("status") == "running" for r in draft_view(d)["rounds"]):
            raise StudioError("Eine Runde laeuft schon oder wartet in der Warteschlange.")
        if len(d["rounds"]) >= 12:
            raise StudioError("Hoechstens 12 Runden je Figur; fixiere eine Variante oder lege eine neue Figur an.")
        youth = d.get("mode") == "youth"
        info = []
        content_policy.check_request(scene=d["prompt"], nsfw_flag=False, refs=info, module_policy="sfw_only" if youth else "adult")
        if youth:
            cd.check_age(d["age"], True)
            for k, label in cd.YOUTH_FIELDS:  # die Vorlage selbst enthaelt Stilwoerter; geprueft werden die Texte des Benutzers
                cd.check_youth(d["fields"].get(k, ""), label)
        spec = registry.get(cd.YOUTH_WORKFLOWS.get(d.get("style", "illustration")) if youth else "krea2.weight_slider.0")
        seed = int.from_bytes(__import__("os").urandom(3), "big")
        n = len(d["rounds"]) + 1
        req = GenerationRequest(scene=d["prompt"], refs=[], fmt="3:4", quality="hd", engine="krea2", mode="generate", workflow_id=spec.id,
                                project="charakter_entwurf_" + cd.path_of(s.data_dir, d["id"]).stem, name=f"runde{n}", seed=seed, count=cd.ROUND_SIZE,
                                vars=None if youth else {"STRENGTH": d["strength"]}, raw_prompt=True, expert=expert(),
                                module="character_youth" if youth else "character")
        ensure_allowed(spec, req)
        job = jobs.start(req, {"workflow": spec.id, "count": cd.ROUND_SIZE, "engine": "krea2", "scene": f"Entwurf {d['name']}, Runde {n}"[:120],
                               "format": "3:4", "refs": 0, "name": f"{d['name']}: Runde {n}", "project": req.project, "module": req.module,
                               "cards": [], "draft": {"id": d["id"], "round": n}})
        d["rounds"].append({"n": n, "seed": seed, "strength": d["strength"], "prompt": d["prompt"], "status": "running", "job": job["id"], "results": [], "error": ""})
        cd.save(s.data_dir, d)
        return draft_view(d)

    @app.post("/api/character/draft/more")
    def character_draft_more(id: str, path: str):
        """'Mehr davon': neue Varianten der Person aus einer vorhandenen Variante (Krea Identity Edit, gleiche Person, andere Haltung)."""
        d = cd.load(s.data_dir, id)
        if d.get("card_key"):
            raise StudioError("Diese Figur ist schon fixiert (Karte angelegt).")
        if any(r.get("status") == "running" for r in draft_view(d)["rounds"]):
            raise StudioError("Eine Runde laeuft schon oder wartet in der Warteschlange.")
        youth = d.get("mode") == "youth"
        if len(d["rounds"]) >= 12:
            raise StudioError("Hoechstens 12 Runden je Figur; fixiere eine Variante oder lege eine neue Figur an.")
        if not any(path in r.get("results", []) for r in d["rounds"]):
            raise StudioError("Dieses Bild gehoert nicht zu den Runden dieser Figur.")
        src = reviews.resolve(path)
        more_prompt = cd.more_prompt(d)
        content_policy.check_request(scene=more_prompt, nsfw_flag=False, refs=[], module_policy="sfw_only" if youth else "adult")
        spec = registry.get("krea2.identity_edit.2")
        seed = int.from_bytes(__import__("os").urandom(3), "big")
        n = len(d["rounds"]) + 1
        req = GenerationRequest(scene=more_prompt, refs=[Reference(path=str(src), role="character", name=""), Reference(path=str(src), role="character", name="")],
                                fmt="3:4", quality="hd", engine="krea2", mode="generate", workflow_id=spec.id,
                                project="charakter_entwurf_" + cd.path_of(s.data_dir, d["id"]).stem, name=f"runde{n}", seed=seed, count=cd.MORE_SIZE,
                                raw_prompt=True, expert=expert(), module="character_youth" if youth else "character")
        ensure_allowed(spec, req)
        job = jobs.start(req, {"workflow": spec.id, "count": cd.MORE_SIZE, "engine": "krea2", "scene": f"Entwurf {d['name']}, Runde {n} (mehr davon)"[:120],
                               "format": "3:4", "refs": 2, "name": f"{d['name']}: Runde {n} (mehr davon)", "project": req.project, "module": req.module,
                               "cards": [], "draft": {"id": d["id"], "round": n}})
        d["rounds"].append({"n": n, "seed": seed, "strength": d["strength"], "prompt": more_prompt, "source": path, "status": "running", "job": job["id"],
                            "results": [], "error": ""})
        cd.save(s.data_dir, d)
        return draft_view(d)

    class PickIn(BaseModel):
        id: str
        path: str

    @app.post("/api/character/draft/pick")
    def character_draft_pick(b: PickIn):
        d = cd.load(s.data_dir, b.id)
        if d.get("card_key"):
            raise StudioError("Diese Figur ist schon fixiert (Karte angelegt).")
        rnd = next((r for r in d["rounds"] if b.path in r.get("results", [])), None)
        if not rnd:
            raise StudioError("Dieses Bild gehoert nicht zu den Runden dieser Figur.")
        d["pick"] = {"round": rnd["n"], "path": b.path}
        cd.save(s.data_dir, d)
        return draft_view(d)

    @app.post("/api/character/draft/fix")
    def character_draft_fix(id: str):
        """Fixieren: legt die Karte (erfundene Figur, Alter ab 18) und eine Kopie der gewaehlten Variante an. Nur auf Klick des Benutzers."""
        import shutil
        d = cd.load(s.data_dir, id)
        if d.get("card_key"):
            raise StudioError("Diese Figur ist schon fixiert.")
        if not d.get("pick"):
            raise StudioError("Bitte zuerst eine Variante waehlen.")
        cd.check_age(d["age"], d.get("mode") == "youth")
        res = reviews.resolve(d["pick"]["path"])
        ri = cards.category_root("Charakter")
        root = s.reference_dirs[ri].resolve()
        folder = root / safe_folder(d["name"])
        if folder.exists():
            raise StudioError("Es gibt schon eine Karte mit diesem Namen; bitte den Namen aendern.")
        folder.mkdir()
        stem = safe_folder(d["name"]) + "_ganzkoerper"
        dest = folder / f"{stem}.png"
        with open(res, "rb") as src, open(dest, "xb") as out:
            shutil.copyfileobj(src, out)
        side = reviews.sidecar(res)
        if side.is_file():
            with open(dest.with_suffix(".json"), "xb") as out:
                out.write(side.read_bytes())
        key = f"{ri}/{folder.name}"
        fields = cd.card_fields(d)
        fields["main_image"] = dest.name
        cards.set_card_new(key, fields)
        cards.set_info(key, dest.name, {"title": f"{d['name']}: Ganzkoerper", "origin": "fictional",
                                        "notes": f"Charakter-Editor Stufe 2, Runde {d['pick']['round']}. Vom Benutzer gewaehlt und fixiert."})
        reviews.set_status(d["pick"]["path"], "approved")
        if d.get("mode") == "youth":
            ce.save(folder, {**ce.load(folder), "style": d.get("style", "illustration"), "photo": dest.name})
        d["card_key"] = key
        cd.save(s.data_dir, d)
        return draft_view(d)

    @app.post("/api/character/draft/discard")
    def character_draft_discard(id: str):
        """Entwurf loeschen (nur die kleine Entwurfsdatei, erzeugte Bilder bleiben in den Ergebnissen)."""
        p = cd.path_of(s.data_dir, id)
        d = cd.load(s.data_dir, id)
        if d.get("card_key") and not card_missing(d):
            raise StudioError("Diese Figur ist schon fixiert; ihre Karte loescht du in der Kartei.")
        p.unlink()
        return {"discarded": id}

    @app.get("/api/classify/status")
    def classify_status():
        try:
            import importlib.util as iu
            libs = all(iu.find_spec(m) for m in ("onnxruntime", "tokenizers", "numpy"))
            from ..qc.face import models_present
            faces = bool(iu.find_spec("insightface")) and models_present()
        except Exception:
            libs = faces = False
        return {"ready": models_ready() and libs, "models": models_ready(), "libs": libs, "faces": faces,
                "downloading": dl_state["running"], "progress": dl_state["progress"], "error": dl_state["error"],
                "model": "CLIP ViT-B/32 (ONNX, quantisiert, ca. 150 MB, huggingface.co)"}

    @app.post("/api/classify/setup")
    def classify_setup(body: dict):
        if not body.get("confirm"):
            raise StudioError("Download nicht bestaetigt.")
        if dl_state["running"]:
            raise StudioError("Der Download laeuft bereits.")

        def work():
            dl_state.update(running=True, error=None, progress={})
            try:
                download_models(dl_state["progress"])
            except Exception as e:
                dl_state["error"] = str(e)
            dl_state["running"] = False
        threading.Thread(target=work, daemon=True).start()
        return classify_status()

    @app.post("/api/classify")
    def classify(c: ClassifyIn):
        if not c.ids or len(c.ids) > 80:
            raise StudioError("Bitte 1 bis 80 Bilder auswaehlen.")
        paths = [ref_path(i) for i in c.ids]
        res = classifier.classify([str(p) for p in paths])
        faces_on = classify_status()["faces"]
        for r, p in zip(res, paths):
            if "top" not in r or not faces_on:
                continue
            try:
                from ..qc.face import FaceEngine
                with face_lock:
                    fe = face_holder2.setdefault("e", FaceEngine())
                    fl = fe.faces(str(p))
                if fl and (fl[0].bbox[2] - fl[0].bbox[0]) >= 48 and fl[0].det_score >= 0.6:
                    r["faces"] = len(fl)
                    if r["top"]["category"] != "Charakter":
                        r["suggestions"].insert(0, {"label": "Person (Gesicht erkannt)", "category": "Charakter", "group": "",
                                                    "prob": round(float(fl[0].det_score), 3)})
                        r["top"] = r["suggestions"][0]
            except Exception:
                pass
        return [{"id": i, **r} for i, r in zip(c.ids, res)]

    # --- Konfiguration (config/local.toml), Neustart, Modellpruefung ---
    @app.get("/api/config")
    def config_get():
        return config_edit.current(config_file)

    @app.put("/api/config")
    def config_put(body: dict):
        create = bool(body.pop("create_dirs", False))
        out = config_edit.update(body, config_file, create_dirs=create)
        return {**out, "restart_needed": True}

    @app.post("/api/restart")
    def restart(body: dict):
        if not body.get("confirm"):
            raise StudioError("Neustart nicht bestaetigt.")
        if jobs.busy() or jobs.queue:
            raise StudioError("Es laufen oder warten Auftraege (die Warteschlange geht beim Neustart verloren). "
                              "Erst abwarten, abbrechen oder leeren.")
        if copier.busy():
            raise StudioError("Modelle werden kopiert. Erst abwarten oder abbrechen, sonst bleibt eine halbe Datei zurueck.")
        if downloads.busy():
            raise StudioError("Ein Modell-Download laeuft. Erst abwarten oder abbrechen, sonst bleibt eine halbe Datei zurueck.")
        import os
        import sys

        def go():
            time.sleep(0.8)
            os.execv(sys.executable, [sys.executable, "-m", "no0bz_production_studio.ui.app"])
        threading.Thread(target=go, daemon=True).start()
        return {"restarting": True}

    downloads = model_catalog.DownloadManager(token_fn=hf_token.get)
    copier = model_copy.CopyManager()

    def _comfy_dir():
        cfg = config_edit.current(config_file)
        d = cfg.get("comfy_dir") or ""
        return Path(d).expanduser() if d else (s.comfy_dir or None)

    @app.get("/api/models/catalog")
    def models_catalog():
        cd = _comfy_dir()
        out = []
        for e in model_catalog.load_catalog():
            p = model_catalog.find_installed(cd, e)
            size = e.get("size", 0)
            out.append({**{k: e.get(k) for k in ("file", "folder", "kind", "license", "note", "workflows", "url", "page", "sha256")},
                        "size_mb": round(size / 2**20) if size else None, "installed": bool(p),
                        "installed_path": str(p) if p else None,
                        "size_matches": (p.stat().st_size == size) if p and size else None,
                        "manual": e["kind"] == "manual"})
        return {"comfy_dir": str(cd) if cd else None, "models": out,
                "missing_gb": round(sum(m["size_mb"] or 0 for m in out if not m["installed"] and not m["manual"]) / 1024, 1)}

    @app.post("/api/models/download")
    def models_download(body: dict):
        """Ein Modell laden: nur nach Bestaetigung, von huggingface.co/github.com, mit Pruefsumme, ohne Ueberschreiben."""
        if not body.get("confirm"):
            raise StudioError("Download nicht bestaetigt.")
        if body.get("url"):  # eigene Hugging-Face-Adresse (nur .safetensors/.gguf, ohne Pruefsumme)
            entry = model_catalog.custom_entry(body["url"], str(body.get("folder", "")), body.get("file") or None)
        else:
            fn = str(body.get("file", ""))
            entry = next((e for e in model_catalog.load_catalog() if e["file"] == fn), None)
            if not entry:
                raise StudioError("Unbekanntes Modell.")
        cd = _comfy_dir()
        return downloads.start(entry, model_catalog.target_dir(cd, entry))

    @app.get("/api/models/custom-folders")
    def models_custom_folders():
        return {"folders": list(model_catalog.CUSTOM_FOLDERS), "extensions": list(model_catalog.CUSTOM_EXT)}

    @app.get("/api/models/hf-token")
    def hf_token_get():
        return hf_token.status()

    @app.put("/api/models/hf-token")
    def hf_token_put(body: dict):
        hf_token.save(str(body.get("token", "")))
        return hf_token.status()

    @app.delete("/api/models/hf-token")
    def hf_token_delete():
        hf_token.clear()
        return hf_token.status()

    # --- Modelle aus einer anderen ComfyUI-Installation kopieren (Quelle nur lesen, echte Kopie) ---
    def _copy_scan(source) -> dict:
        plan = model_copy.scan(str(source or ""), _comfy_dir())
        return plan

    @app.post("/api/models/copy/scan")
    def models_copy_scan(body: dict):
        plan = _copy_scan(body.get("source"))
        out = {k: v for k, v in plan.items() if k != "items"}
        out["items"] = [{k: v for k, v in i.items() if k != "path"} for i in plan["items"]]
        out["free_bytes"] = model_copy.free_bytes(Path(plan["target"]))
        return out

    @app.post("/api/models/copy")
    def models_copy(body: dict):
        if not body.get("confirm"):
            raise StudioError("Kopieren nicht bestaetigt.")
        sel = body.get("items")
        if not isinstance(sel, list) or not sel:
            raise StudioError("Keine Dateien gewaehlt.")
        plan = _copy_scan(body.get("source"))  # frisch gescannt: nur echte, noch fehlende Dateien aus der Quelle
        st = copier.start(plan, [x for x in sel if isinstance(x, dict)], verify=body.get("verify", True) is not False)
        st.pop("started", None)
        return st

    @app.get("/api/models/copy")
    def models_copy_state():
        st = dict(copier.state)
        st.pop("started", None)
        return st

    @app.post("/api/models/copy/cancel")
    def models_copy_cancel():
        if not copier.cancel():
            raise StudioError("Es laeuft kein Kopiervorgang.")
        return {"ok": True}

    @app.get("/api/models/download")
    def models_download_state():
        st = dict(downloads.state)
        st.pop("started", None)
        return st

    @app.post("/api/models/download/cancel")
    def models_download_cancel():
        if not downloads.cancel():
            raise StudioError("Es laeuft kein Download.")
        return {"ok": True}

    @app.get("/api/models/check")
    def models_check():
        """Welche Modelldateien der Workflows fehlen in ComfyUI (Abgleich mit /object_info der Loader)."""
        try:
            info = client.object_info()
        except StudioError as e:
            raise StudioError(f"ComfyUI muss laufen, um die Modelle zu pruefen: {e}")
        names = set()
        for node in info.values():
            for grp in ("required", "optional"):
                for v in (node.get("input", {}).get(grp) or {}).values():
                    names.update(x.replace("\\", "/") for x in combo_options(v))  # Windows meldet Unterordner mit "\\"
        out, missing_all = [], set()
        for w in registry.specs:
            miss = [m for m in w.models if m not in names]
            missing_all.update(miss)
            out.append({"id": w.id, "missing": miss, "ok": not miss})
        return {"workflows": out, "missing": sorted(missing_all), "known_files": len(names)}

    # --- Uebersetzer, lokales Sprachmodell (optional), Prompt-Assistent ---
    opus = tr.OpusMT()
    tr_state = {"running": False, "error": None, "progress": {}}

    def _libs_ok() -> bool:
        import importlib.util as iu
        return all(iu.find_spec(m) for m in ("onnxruntime", "sentencepiece", "numpy"))

    def ollama_url(cfg) -> str:
        """Adresse aus config/local.toml (auch im eigenen Netz) hat Vorrang vor der lokalen Adresse der Oberflaeche."""
        return netsec.check_ollama_url(s.ollama_url) if s.ollama_url else cfg["ollama_url"]

    def _ollama_models(cfg) -> list[str] | None:
        import json as _json
        import urllib.request
        try:
            url = netsec.check_ollama_url(ollama_url(cfg))
            with tr.no_redirect_opener().open(urllib.request.Request(url + "/api/tags"), timeout=2) as r:
                return [m["name"] for m in _json.load(r).get("models", []) if "cloud" not in m["name"].lower()]
        except Exception:
            return None

    @app.get("/api/translate/status")
    def translate_status():
        return {"ready": tr.models_ready() and _libs_ok(), "models": tr.models_ready(), "libs": _libs_ok(),
                "downloading": tr_state["running"], "progress": tr_state["progress"], "error": tr_state["error"],
                "model": "Opus-MT de-en (ONNX, quantisiert, ca. 105 MB, huggingface.co)"}

    @app.post("/api/translate/setup")
    def translate_setup(body: dict):
        if not body.get("confirm"):
            raise StudioError("Download nicht bestaetigt.")
        if tr_state["running"]:
            raise StudioError("Der Download laeuft bereits.")

        def work():
            tr_state.update(running=True, error=None, progress={})
            try:
                tr.download_models(tr_state["progress"])
            except Exception as e:
                tr_state["error"] = str(e)
            tr_state["running"] = False
        threading.Thread(target=work, daemon=True).start()
        return translate_status()

    def _translator():
        cfg = settings_store.load()
        if cfg["llm_provider"] == "ollama" and cfg["ollama_model"]:
            sysmsg = "Translate the user's German text into natural English for an image prompt. Output only the translation."
            return lambda t: tr.ollama_chat(ollama_url(cfg), cfg["ollama_model"], sysmsg, t)
        return opus.translate

    @app.post("/api/translate")
    def translate_text(body: dict):
        text = str(body.get("text", "")).strip()
        if not text or len(text) > 4000:
            raise StudioError("Text fehlt oder ist zu lang (max. 4000 Zeichen).")
        cfg = settings_store.load()
        used_llm = cfg["llm_provider"] == "ollama" and bool(cfg["ollama_model"])
        out = prompt_assistant.fix_translation(text, _translator()(text))
        return {"text": out, "provider": "ollama" if used_llm else "opus-mt", "llm_model": cfg["ollama_model"] if used_llm else None,
                "version": prompt_assistant.ASSIST_VERSION}

    def _vision_models(cfg):
        import json as _json
        import urllib.request
        try:
            with tr.no_redirect_opener().open(urllib.request.Request(cfg["ollama_url"] + "/api/tags"), timeout=2) as r:
                return [m["name"] for m in _json.load(r).get("models", []) if "cloud" not in m["name"].lower()]
        except Exception:
            return None

    @app.get("/api/llm/status")
    def llm_status():
        cfg = settings_store.load()
        vm = _vision_models(cfg)
        vis = {"qc_vision_model": cfg["qc_vision_model"], "vision_url": cfg["ollama_url"], "vision_reachable": vm is not None, "vision_models": vm or []}
        try:
            url = ollama_url(cfg)
        except StudioError as e:
            return {"provider": cfg["llm_provider"], "url": s.ollama_url, "model": cfg["ollama_model"], "from_config": True, **vis,
                    "reachable": False, "models": [], "error": str(e)}
        models = _ollama_models(cfg) if cfg["llm_provider"] == "ollama" else None
        return {"provider": cfg["llm_provider"], "url": url, "model": cfg["ollama_model"], "from_config": bool(s.ollama_url), **vis,
                "reachable": models is not None, "models": models or []}

    @app.post("/api/assist")
    def assist(a: AssistIn):
        if not a.scene.strip() or len(a.scene) > 4000:
            raise StudioError("Szenenbeschreibung fehlt oder ist zu lang.")
        cfg = settings_store.load()
        llm = None
        if a.use_llm and cfg["llm_provider"] == "ollama" and cfg["ollama_model"]:
            llm = lambda sysmsg, user: tr.ollama_chat(ollama_url(cfg), cfg["ollama_model"], sysmsg, user)
        opus_ready = tr.models_ready() and _libs_ok()
        translate = opus.translate if opus_ready else (
            _translator() if cfg["llm_provider"] == "ollama" and cfg["ollama_model"] else None)
        out = prompt_assistant.assist(a.scene, a.engine, a.refs, a.realism, translate=translate, llm=llm)
        ollama_on = cfg["llm_provider"] == "ollama" and bool(cfg["ollama_model"])
        out["llm_model"] = cfg["ollama_model"] if out.get("provider") == "llm" else None
        out["translator"] = None if not out.get("translated") else ("opus-mt" if opus_ready else ("ollama" if ollama_on else None))
        return out

    # --- Gesichter markieren, benennen und pruefen ---
    def _face_engine():
        from ..qc.face import FaceEngine
        return face_holder.setdefault("e", FaceEngine())

    @app.get("/api/faces/detect")
    def faces_detect(path: str):
        p = reviews.resolve(path)
        from PIL import Image
        with Image.open(p) as im:
            w, h = im.size
        with face_lock:
            fl = _face_engine().faces(str(p))
        fl = sorted(fl, key=lambda f: f.bbox[0])  # von links nach rechts
        rev = reviews.item(p, full=True).get("review", {})
        return {"size": [w, h], "assigned": rev.get("faces_assigned", {}),
                "faces": [{"index": i, "bbox": [round(v) for v in f.bbox], "score": round(f.det_score, 3),
                           "size_px": round(max(f.bbox[2] - f.bbox[0], f.bbox[3] - f.bbox[1]))}
                          for i, f in enumerate(fl)]}

    def editor_tile(key, cid="closeups:0"):
        """Zugeschnittenes Gesichts-Close-up (Quadrat) aus dem freigegebenen Referenzpaket des Editors als Datei, oder None."""
        try:
            folder = cards.folder(key)
            st = ce.load(folder)
            if cid not in {c["id"] for c in r2v.candidates(st)}:
                return None
            _n, c, im = r2v.prepare(folder, st, [cid], 1)[0]
        except (StudioError, OSError, KeyError):
            return None
        refdir = cd.folder(s.data_dir) / "video_refs"
        refdir.mkdir(exist_ok=True)
        h = hashlib.sha1((str(folder) + c["id"] + c["file"] + str((folder / c["file"]).stat().st_mtime_ns)).encode()).hexdigest()[:16]
        f = refdir / f"{h}.png"
        if not f.is_file():
            im.save(f, "PNG")
        return f

    def youth_face_fix_gate(card, src_meta, note=None):
        """Gesichts-Korrektur bei Kinder-/Jugend-Karten: nur erfundene Figur, nur Ergebnisse aus dem Jugend-Bereich (Modul character_youth),
        nur der freigegebene Workflow, keine Zusatzanweisung. Gibt True zurueck, wenn es eine Kinder-/Jugend-Korrektur ist."""
        minor = card["fields"]["age_mode"] == "minor"
        sfw = module_policy(src_meta.get("module", "reference"), internal=True) == "sfw_only"
        if not (minor or sfw):
            return False
        spec = registry.get(face_fix.WORKFLOWS["flux2_9b"])
        if not spec.data.get("youth_safe", False):
            raise StudioError("Gesichts-Korrektur ist fuer Kinder-/Jugend-Karten nicht freigegeben (youth_safe fehlt).")
        if card["fields"]["origin_effective"] != "fictional":
            raise StudioError("Kinder-/Jugend-Figuren nur mit ausdruecklich gesetzter Herkunft 'erfundene Figur' (keine Fotos realer Kinder).")
        if src_meta.get("module") != "character_youth":
            raise StudioError("Bei Kinder-/Jugend-Karten gibt es die Gesichts-Korrektur nur fuer Ergebnisse aus Charakter > Kinder und Jugend.")
        if (note or "").strip():
            raise StudioError("Bei Kinder-/Jugend-Karten gibt es keine Zusatzanweisung bei der Gesichts-Korrektur.")
        return True

    def run_face_fix(req, on_progress, on_result, cancelled):
        """Gesicht ausschneiden, nach Charakter-Referenz neu zeichnen lassen, zurueckblenden, als neues Bild speichern."""
        import io
        import uuid

        from PIL import Image

        from ..qc.face import cosine
        src = reviews.resolve(req.path)
        card = cards.get(req.key)
        # Inhaltsregeln auch hier: Referenz-Karte (Alter, Herkunft), Zusatzanweisung und Vermerk NSFW des Quellbildes
        src_meta = reviews.item(src, full=True).get("meta", {})
        ref_files = [cards.image(req.key, im["name"]) for im in card["images"]][:1]
        if not ref_files:
            raise StudioError("Die Karte hat kein Bild.")
        youth_fix = youth_face_fix_gate(card, src_meta, req.note)
        content_policy.check_request(
            scene=req.note or "", nsfw_flag=bool(src_meta.get("nsfw")), module_policy=module_policy(src_meta.get("module", "reference"), internal=youth_fix),
            refs=[{**content_policy.describe_ref(ref_files[0], cards), "role": "character"}], workflow_youth_safe=None)
        with face_lock:
            fe = _face_engine()
            faces = sorted(fe.faces(str(src)), key=lambda f: f.bbox[0])
            if not 0 <= req.index < len(faces):
                raise StudioError(f"Gesicht {req.index} existiert nicht. (Bei Illustrationen und Zeichnungen erkennt die Gesichtserkennung keine Gesichter: die Gesichts-Korrektur gibt es nur fuer Fotos.)")
            face = faces[req.index]
            ref_embs, ref_paths, portrait = {}, {}, {}
            for im in card["images"]:
                p_ = cards.image(req.key, im["name"])
                rf = fe.faces(str(p_))
                if rf:
                    ref_embs[im["name"]], ref_paths[im["name"]] = rf[0].embedding, p_
                    with Image.open(p_) as ri:  # Portraet = ein einzelnes, grosses Gesicht (nicht Bogen, Reihe oder Ganzkoerperfoto)
                        portrait[im["name"]] = len(rf) == 1 and (rf[0].bbox[2] - rf[0].bbox[0]) / ri.size[0] >= 0.15
            tile = editor_tile(req.key)
            if tile:
                tf = fe.faces(str(tile))
                if tf:
                    ref_embs["Close-up vorn (Editor)"], ref_paths["Close-up vorn (Editor)"], portrait["Close-up vorn (Editor)"] = tf[0].embedding, tile, True
        if not ref_embs:
            raise StudioError("In der Karte gibt es kein Bild mit erkennbarem Gesicht.")
        sims_before = {n: cosine(face.embedding, e) for n, e in ref_embs.items()}
        good = {n: v for n, v in sims_before.items() if portrait.get(n)}
        ref_warn = []
        if req.ref_file in ref_embs:
            ref_name = req.ref_file
            if not portrait.get(ref_name):
                ref_warn.append("Die gewaehlte Referenz ist kein Portraet (Gesicht klein, mehrere Gesichter oder Ganzkoerperbild): das Ergebnis kann verzerrt sein.")
        elif good:
            ref_name = max(good, key=good.get)
        else:
            raise StudioError("In der Karte gibt es kein Portraet (ein einzelnes, grosses Gesicht). Erzeuge im Charakter-Editor die Close-ups, lege ein Portraet in die Kartei "
                              "oder waehle ein Bild ausdruecklich aus; Ganzkoerperfotos, Boegen und Reihen liefern verzerrte Gesichter.")
        orig = Image.open(src).convert("RGB")
        box = face_fix.crop_box(orig.size, face.bbox)
        crop = orig.crop(box)
        side = box[2] - box[0]
        target = max(640, min(1024, side)) // 16 * 16
        tmp_dir = cache / "face_crops"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        crop_path = tmp_dir / f"{uuid.uuid4().hex[:8]}.png"
        crop.resize((target, target), Image.LANCZOS).save(crop_path)
        try:
            wf_id = face_fix.WORKFLOWS[req.engine]
        except KeyError:
            raise StudioError("Engine fuer die Gesichts-Korrektur: nur flux2_9b (Klein 9B).")
        project = "_face_tmp"
        captured = []
        greq = GenerationRequest(
            scene=face_fix.PROMPTS[req.engine] + (f" Additional instruction: {req.note.strip()[:300]}" if (req.note or "").strip() else ""),
            refs=[Reference(str(crop_path), "style", "crop"),
                                                       Reference(str(ref_paths[ref_name]), "character", card["fields"]["display_name"])],
            fmt="1:1", engine=req.engine, workflow_id=wf_id, project=project, name="crop", seed=req.seed, raw_prompt=True,
            width=target, height=target, expert=True)
        try:
            engine.generate(greq, on_progress=on_progress, on_result=captured.append, cancelled=cancelled)
        finally:
            crop_path.unlink(missing_ok=True)
        raw = Path(captured[0]["path"])
        fixed = Image.open(raw).convert("RGB")
        result = face_fix.blend_back(orig, fixed, box, face.bbox)
        buf = io.BytesIO()
        result.save(buf, "PNG")
        # Pruefen: Aehnlichkeit nach der Korrektur (nur Hinweis)
        tmp_png = tmp_dir / f"{uuid.uuid4().hex[:8]}_after.png"
        result.save(tmp_png)
        after = None
        try:
            with face_lock:
                fa = sorted(fe.faces(str(tmp_png)), key=lambda f: abs((f.bbox[0] + f.bbox[2]) / 2 - (face.bbox[0] + face.bbox[2]) / 2))
            if fa:
                sa = {n: cosine(fa[0].embedding, e) for n, e in ref_embs.items()}
                after = {"max": round(max(sa.values()), 4), "to_ref": round(sa[ref_name], 4)}
        finally:
            tmp_png.unlink(missing_ok=True)
        before = {"max": round(max(sims_before.values()), 4), "to_ref": round(sims_before[ref_name], 4)}
        meta = {"workflow": {"id": "face_fix." + face_fix.WORKFLOWS[req.engine], "version": "1.0.0", "file": "face_fix"},
                "engine": req.engine, "format": "custom", "quality": "custom", "seed": captured[0]["seed"],
                "prompt": greq.scene, "scene": f"Gesicht {req.index + 1} korrigiert nach {card['fields']['display_name']}",
                "references": [{"role": "character", "name": card["fields"]["display_name"], "file": str(ref_paths[ref_name])}],
                "warnings": ref_warn + ([] if after and after["to_ref"] >= before["to_ref"] - 0.02 else
                                         ["Im Ergebnis wurde kein Gesicht mehr erkannt: Ergebnis pruefen, evtl. andere Referenz/Engine/Seed."] if not after else
                                         ["Aehnlichkeit nach der Korrektur niedriger als vorher: Ergebnis pruefen, evtl. andere Referenz/Engine/Seed."]),
                "module": src_meta.get("module"),
                "face_fix": {"source": req.path, "face_index": req.index, "key": req.key, "title": card["fields"]["display_name"],
                             "ref_file": ref_name, "crop_box": list(box), "before": before, "after": after},
                "status": "unreviewed"}
        orig_project = req.path.split("/", 1)[0]
        saved = store.save(orig_project, f"{Path(req.path).stem}_gesicht{req.index + 1}", buf.getvalue(), meta)
        for ext in (".png", ".json"):  # eigene Zwischenergebnisse aufraeumen
            raw.with_suffix(ext).unlink(missing_ok=True)
        on_result({"path": str(saved), "seed": captured[0]["seed"], "workflow": meta["workflow"]["id"], "warnings": meta["warnings"],
                   "face_fix": meta["face_fix"]})

    def run_clip_face_fix(req, on_progress, on_result, cancelled):
        """Clip Bild fuer Bild korrigieren (Gesicht nach Portraet neu zeichnen, weich zurueckblenden) und neu zusammensetzen; Ergebnis ungeprueft."""
        import io
        import shutil

        from PIL import Image

        from ..qc.face import cosine
        src = reviews.resolve(req.path)
        video = reviews.video_of(src)
        if not video:
            raise StudioError("Zu diesem Ergebnis gibt es keinen Clip.")
        card = cards.get(req.key)
        src_meta = reviews.item(src, full=True).get("meta", {})
        youth_face_fix_gate(card, src_meta)
        ref = Path(req.ref_path)
        if not ref.is_file():
            raise StudioError("Bitte ein Portraet der Figur waehlen (ein Gesichts-Close-up, kein Ganzkoerperbild).")
        content_policy.check_request(
            scene="", nsfw_flag=bool(src_meta.get("nsfw")), module_policy=module_policy(src_meta.get("module", "reference"), internal=True),
            refs=[{**content_policy.describe_ref(cards.image(req.key, req.ref_source), cards), "role": "character"}], workflow_youth_safe=None)
        work = cff.workdir()
        try:
            files = cff.extract_frames(video, work)
            fps = cff.fps_of(video)
            with face_lock:
                fe = _face_engine()
                rf = fe.faces(str(ref))
            if not rf:
                raise StudioError("Im gewaehlten Portraet ist kein Gesicht erkennbar. (Bei Illustrationen und Zeichnungen erkennt die Gesichtserkennung keine Gesichter: die Gesichts-Korrektur gibt es nur fuer Fotos.)")
            ref_emb = rf[0].embedding
            seed = req.seed if req.seed is not None else int.from_bytes(__import__("os").urandom(3), "big")
            before, after, done, fixed_frames = [], [], 0, []
            for i, f in enumerate(files):
                if cancelled():
                    raise StudioError("Abgebrochen.")
                img = Image.open(f).convert("RGB")
                with face_lock:
                    faces = fe.faces(str(f))
                if not faces:
                    fixed_frames.append(img)
                    continue
                face = max(faces, key=lambda x: x.bbox[2] - x.bbox[0])
                box = face_fix.crop_box(img.size, face.bbox)
                target = max(640, min(1024, box[2] - box[0])) // 16 * 16
                cp = work / f"crop_{i}.png"
                img.crop(box).resize((target, target), Image.LANCZOS).save(cp)
                got = []
                greq = GenerationRequest(scene=face_fix.PROMPTS["flux2_9b"], refs=[Reference(str(cp), "style", "crop"), Reference(str(ref), "character", card["fields"]["display_name"])],
                                         fmt="1:1", engine="flux2_9b", workflow_id=face_fix.WORKFLOWS["flux2_9b"], project="_face_tmp", name="clipframe", seed=seed,
                                         raw_prompt=True, width=target, height=target, expert=True)
                engine.generate(greq, on_progress=on_progress, on_result=got.append, cancelled=cancelled)
                raw = Path(got[0]["path"])
                res = face_fix.blend_back(img, Image.open(raw).convert("RGB"), box, face.bbox)
                for ext in (".png", ".json"):
                    raw.with_suffix(ext).unlink(missing_ok=True)
                rp = work / f"fix_{i}.png"
                res.save(rp)
                with face_lock:
                    fa = fe.faces(str(rp))
                before.append(float(cosine(face.embedding, ref_emb)))
                if fa:
                    after.append(float(cosine(max(fa, key=lambda x: x.bbox[2] - x.bbox[0]).embedding, ref_emb)))
                fixed_frames.append(res)
                done += 1
            if not done:
                raise StudioError("In keinem Bild des Clips wurde ein Gesicht erkannt. (Bei Illustrationen und Zeichnungen erkennt die Gesichtserkennung keine Gesichter.)")
            for i, im in enumerate(fixed_frames, 1):
                im.save(work / f"o_{i:04d}.png")
            out_mp4 = work / "out.mp4"
            cff.encode(work, fps, out_mp4)
            mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None  # noqa: E731
            sims = {"before_mean": mean(before), "after_mean": mean(after), "frames_fixed": done, "frames": len(files)}
            meta = {"workflow": {"id": "face_fix.clip", "version": "1.0.0", "file": "face_fix"}, "engine": "flux2_9b", "format": "custom", "quality": "custom", "seed": seed,
                    "prompt": face_fix.PROMPTS["flux2_9b"], "scene": f"Gesicht im Clip korrigiert nach {card['fields']['display_name']}",
                    "references": [{"role": "character", "name": card["fields"]["display_name"], "file": str(ref)}], "video": True, "module": src_meta.get("module"),
                    "warnings": [] if sims["after_mean"] is None or sims["before_mean"] is None or sims["after_mean"] >= sims["before_mean"] - 0.02
                    else ["Aehnlichkeit nach der Korrektur niedriger als vorher: Ergebnis pruefen."],
                    "face_fix": {"source": req.path, "key": req.key, "title": card["fields"]["display_name"], "ref_file": req.ref_label, "clip": sims}, "status": "unreviewed"}
            buf = io.BytesIO()
            fixed_frames[len(fixed_frames) // 2].save(buf, "PNG")
            saved = store.save(req.path.split("/", 1)[0], f"{Path(req.path).stem}_gesicht", buf.getvalue(), meta)
            with open(saved.with_suffix(".mp4"), "xb") as o:
                with open(out_mp4, "rb") as i_:
                    shutil.copyfileobj(i_, o)
            on_result({"path": str(saved), "seed": seed, "workflow": "face_fix.clip", "warnings": meta["warnings"], "face_fix": meta["face_fix"]})
        finally:
            shutil.rmtree(work, ignore_errors=True)

    class ClipFaceFixIn(BaseModel):
        path: str
        key: str
        ref_id: str                # Bild des Editors (z. B. 'closeups:0' = Close-up vorn, 'photo') oder 'karte:<Dateiname>'
        seed: int | None = None

    @app.post("/api/clips/face-fix")
    def clip_face_fix(f: ClipFaceFixIn):
        """Gesicht im Clip korrigieren (Bild fuer Bild, ca. 30 s je Bild): Auftrag in der Warteschlange, Ergebnis ist ein neuer, ungeprueftes Clip-Ergebnis."""
        src = reviews.resolve(f.path)
        if not reviews.video_of(src):
            raise StudioError("Zu diesem Ergebnis gibt es keinen Clip.")
        card = cards.get(f.key)
        youth_face_fix_gate(card, reviews.item(src, full=True).get("meta", {}))
        cff.tool("ffmpeg")
        folder = cards.folder(f.key)
        if f.ref_id.startswith("karte:"):
            name = f.ref_id[6:]
            ref_path, source, label = cards.image(f.key, name), name, name
        else:
            st = ce.load(folder)
            _n, c, im = r2v.prepare(folder, st, [f.ref_id], 1)[0]
            refdir = cd.folder(s.data_dir) / "video_refs"
            refdir.mkdir(exist_ok=True)
            h = hashlib.sha1((str(folder) + c["id"] + c["file"] + str((folder / c["file"]).stat().st_mtime_ns)).encode()).hexdigest()[:16]
            ref_path = refdir / f"{h}.png"
            if not ref_path.is_file():
                im.save(ref_path, "PNG")
            source, label = c["file"], c["label"]
        req = cff.ClipFaceFixRequest(path=f.path, key=f.key, ref_path=str(ref_path), ref_source=source, ref_label=label, seed=f.seed)
        title = card["fields"]["display_name"]
        job = jobs.start(req, {"workflow": "face_fix.clip", "count": 1, "engine": "flux2_9b", "scene": f"Gesicht im Clip korrigieren: {title}", "format": "Clip",
                               "refs": 2, "name": Path(f.path).stem, "project": f.path.split("/", 1)[0], "module": "character", "cards": [f.key],
                               "clip_face_fix": {"key": f.key}})
        return {"job": job["id"]}

    @app.post("/api/faces/fix")
    def faces_fix(f: FaceFixIn):
        """Gesicht korrigieren: laeuft als Auftrag (Warteschlange); Ergebnis ist ein neues, ungeprueftes Bild."""
        reviews.resolve(f.path)
        cards.get(f.key)
        if f.engine not in face_fix.WORKFLOWS:
            raise StudioError("Engine fuer die Gesichts-Korrektur: nur flux2_9b (Klein 9B).")
        req = face_fix.FaceFixRequest(path=f.path, index=f.index, key=f.key, ref_file=f.ref_file, engine=f.engine, seed=f.seed, note=f.note)
        title = cards.get(f.key)["fields"]["display_name"]
        job = jobs.start(req, {"workflow": "face_fix." + face_fix.WORKFLOWS[f.engine], "count": 1, "engine": f.engine,
                               "scene": f"Gesicht {f.index + 1} korrigieren: {title}", "format": "Ausschnitt", "refs": 2,
                               "name": Path(f.path).stem, "project": f.path.split("/", 1)[0]})
        return {"job": job["id"], "state": job.get("state", "running"), "position": job.get("position", 0)}

    @app.post("/api/faces/compare")
    def faces_compare(fi: FacesIn):
        """Vergleicht jedes benannte Gesicht mit den Bildern der Charakterkarte; nur ein Hinweis, keine Freigabe."""
        from ..qc.face import MIN_FACE_PX, cosine, verdict
        p = reviews.resolve(fi.path)
        if not fi.assignments:
            raise StudioError("Keine Gesichter benannt.")
        with face_lock:
            fe = _face_engine()
            faces = sorted(fe.faces(str(p)), key=lambda f: f.bbox[0])
            results = []
            for a in fi.assignments:
                if not 0 <= a.index < len(faces):
                    raise StudioError(f"Gesicht {a.index} existiert nicht.")
                card = cards.get(a.key)
                f = faces[a.index]
                per_ref = []
                for im in card["images"]:
                    rf = fe.faces(str(cards.image(a.key, im["name"])))
                    if rf:
                        per_ref.append({"file": im["name"], "similarity": round(cosine(f.embedding, rf[0].embedding), 4)})
                sims = [r["similarity"] for r in per_ref]
                size = max(f.bbox[2] - f.bbox[0], f.bbox[3] - f.bbox[1])
                results.append({
                    "index": a.index, "key": a.key, "title": card["fields"]["display_name"], "faces_in_refs": len(per_ref),
                    "similarity_max": round(max(sims), 4) if sims else None,
                    "similarity_mean": round(sum(sims) / len(sims), 4) if sims else None,
                    "verdict": verdict(max(sims) if sims else None), "per_ref": per_ref, "size_px": round(size),
                    "hint": f"Gesicht nur {round(size)} px gross: Vergleich unzuverlaessig." if size < MIN_FACE_PX else None})
        reviews.set_extra(fi.path, "faces_assigned", {str(a.index): a.key for a in fi.assignments})
        reviews.set_extra(fi.path, "qc_faces", results)
        return results

    @app.post("/api/qc/check")
    def qc_check(body: dict):
        """Weitere Qualitaetspruefung (Format, Schaerfe, Belichtung, Referenzvergleich Ort/Objekt/Kleidung/Licht/Stil).
        Nur ein Hinweis, keine Freigabe und keine Korrektur; die Gesichtsmetrik laeuft getrennt (`/api/faces/compare`)."""
        from ..qc import checks
        rel = str(body.get("path") or "")
        p = reviews.resolve(rel)
        meta = reviews._read(reviews.sidecar(p))
        refs = [{"role": r.get("role"), "path": r.get("file"), "name": r.get("name")}
                for r in meta.get("references", []) if r.get("file") and Path(r["file"]).is_file()]
        import importlib.util as iu
        emb = classifier if models_ready() and all(iu.find_spec(m) for m in ("onnxruntime", "tokenizers", "numpy")) else None
        from ..qc.face import models_present
        fe_ok = bool(iu.find_spec("insightface")) and models_present()
        cfg = settings_store.load()
        # Bildpruefung: immer der lokale Ollama dieses Rechners (Einstellung ollama_url, nur Loopback), nie der Text-Server aus
        # config/local.toml: Bilder verlassen den Rechner nicht.
        vision = {"url": cfg["ollama_url"], "model": cfg["qc_vision_model"]} if cfg["qc_vision_model"] else None
        with face_lock:
            spec = registry.spec_for(meta)
            res = checks.quality_check(str(p), refs, emb, fmt=meta.get("format"), face_engine=_face_engine() if fe_ok else None, vision=vision,
                                       size_from=spec.size_from if spec else None)
        res["missing_references"] = len([r for r in meta.get("references", []) if r.get("file") and not Path(r["file"]).is_file()])
        reviews.set_extra(rel, "qc_check", res)
        return res

    class QcFixIn(BaseModel):
        path: str                 # Ergebnis, das korrigiert werden soll (wird nie veraendert; es entsteht ein neues Bild)
        ref_index: int            # Index in meta["references"] des Ergebnisses (nur Ort/Objekt/Kleidung)
        segment: str              # Text fuer die Segment-Maske (SAM3), z. B. "book" oder "wall"
        max_objects: int = 1      # hoechstens so viele Treffer je Stichwort (1-8; SAM3 liefert sonst nur einen)
        seed: int | None = None

    @app.post("/api/qc/fix")
    def qc_fix(f: QcFixIn):
        """Korrekturlauf nach Bestaetigung des Benutzers: Segment des Ergebnisses per Segment-Swap durch die gewaehlte Referenz
        ersetzen (Workflow qwen.segment_swap). Laeuft als Auftrag; Ergebnis ist ein neues, ungeprueftes Bild, das Original bleibt."""
        p = reviews.resolve(f.path)
        meta = reviews._read(reviews.sidecar(p))
        refs_meta = meta.get("references") or []
        if not 0 <= f.ref_index < len(refs_meta):
            raise StudioError("Die gewaehlte Referenz gibt es im Ergebnis nicht.")
        rm = refs_meta[f.ref_index]
        if rm.get("role") not in ("location", "object", "outfit"):
            raise StudioError("Der Korrekturlauf ersetzt Ort, Objekt oder Kleidung; fuer Personen gibt es die Gesichts-Korrektur.")
        ref_file = Path(rm.get("file") or "")
        if not ref_file.is_file():
            raise StudioError("Das Referenzbild liegt nicht mehr am gespeicherten Ort.")
        from ..qc.checks import MASK_MAX_OBJECTS, mask_terms, sam3_mask_prompt
        segment = ", ".join(mask_terms(f.segment))
        if not segment or len(f.segment) > 60:
            raise StudioError("Bitte angeben, was ersetzt werden soll (z. B. \"book\", hoechstens 60 Zeichen).")
        if not 1 <= f.max_objects <= MASK_MAX_OBJECTS:
            raise StudioError(f"Anzahl der Treffer je Stichwort: 1 bis {MASK_MAX_OBJECTS}.")
        module = meta.get("module") or "reference"
        refs = [Reference(path=str(p), role="location", name="Quelle"), Reference(path=str(ref_file), role=rm["role"], name=rm.get("name") or "")]
        scene = f"Replace the {segment} with the matching item from image 2. Keep everything else unchanged."
        ensure_content_rules(refs, scene, bool(meta.get("nsfw")), module)
        spec = registry.get("qwen.segment_swap")
        req = GenerationRequest(scene=scene, refs=refs, fmt=meta.get("format") if meta.get("format") in formats.RATIOS else "16:9", quality="standard",
                                engine="qwen", mode=spec.mode, workflow_id=spec.id, project=p.relative_to(reviews.root).parts[0],
                                name=p.stem.rsplit("_v", 1)[0] + "_korrektur", seed=f.seed, count=1, vars={"SEGMENT": sam3_mask_prompt(segment, f.max_objects)},
                                raw_prompt=True, expert=expert(), nsfw=bool(meta.get("nsfw")), module=module)
        ensure_allowed(spec, req)
        job = jobs.start(req, {"workflow": spec.id, "count": 1, "engine": "qwen", "scene": f"Korrektur: {segment} ersetzen", "format": req.fmt,
                               "refs": 2, "name": req.name, "project": req.project, "module": module, "cards": []})
        reviews.set_extra(f.path, "qc_fix", {"job": job["id"], "segment": segment, "max_objects": f.max_objects, "reference": rm.get("file"), "role": rm["role"]})
        return {"job": job["id"], "state": job.get("state", "running"), "position": job.get("position", 0)}

    class QcTextIn(BaseModel):
        path: str                 # Ergebnis mit Schrift (wird nie veraendert; es entsteht ein neues Bild)
        segment: str = "lettering, shop sign, text"  # Stichwoerter fuer die SAM3-Maske (Komma-getrennt, je bis 8 Treffer)
        text: str = ""            # leer = Schrift entfernen, sonst genau dieser Text
        max_objects: int = 8      # hoechstens so viele Treffer je Stichwort (1-8); 1 = kleiner Ausschnitt, schaerfer (Test 2026-12-10)
        seed: int | None = None

    @app.post("/api/qc/clean-text")
    def qc_clean_text(f: QcTextIn):
        """Korrekturlauf nach Bestaetigung des Benutzers: Schrift auf einem Bildteil (Schild, Plakat ...) entfernen oder durch einen
        gewuenschten Text ersetzen (Workflow qwen.segment_clean.1, nur im Maskenbereich). Ergebnis ist ein neues, ungeprueftes Bild."""
        from ..qc.checks import MASK_MAX_OBJECTS, mask_terms, sam3_mask_prompt, text_clean_prompt
        if not 1 <= f.max_objects <= MASK_MAX_OBJECTS:
            raise StudioError(f"Anzahl der Treffer je Stichwort: 1 bis {MASK_MAX_OBJECTS}.")
        p = reviews.resolve(f.path)
        meta = reviews._read(reviews.sidecar(p))
        segment = ", ".join(mask_terms(f.segment))
        if not segment or len(f.segment) > 60:
            raise StudioError("Bitte angeben, wo die Schrift steht (englisches Stichwort, z. B. \"sign\", hoechstens 60 Zeichen).")
        text = " ".join(f.text.split()).replace('"', "")
        if len(text) > 40:
            raise StudioError("Der neue Text darf hoechstens 40 Zeichen lang sein.")
        module = meta.get("module") or "reference"
        refs = [Reference(path=str(p), role="location", name="Quelle")]
        scene = text_clean_prompt(segment, text)
        ensure_content_rules(refs, scene, bool(meta.get("nsfw")), module)
        spec = registry.get("qwen.segment_clean.1")
        req = GenerationRequest(scene=scene, refs=refs, fmt=meta.get("format") if meta.get("format") in formats.RATIOS else "16:9", quality="standard",
                                engine="qwen", mode=spec.mode, workflow_id=spec.id, project=p.relative_to(reviews.root).parts[0],
                                name=p.stem.rsplit("_v", 1)[0] + "_schrift", seed=f.seed, count=1, vars={"SEGMENT": sam3_mask_prompt(segment, f.max_objects)},
                                raw_prompt=True, expert=expert(), nsfw=bool(meta.get("nsfw")), module=module)
        ensure_allowed(spec, req)
        what = f"Schrift auf {segment} " + (f"durch \"{text}\" ersetzen" if text else "entfernen")
        job = jobs.start(req, {"workflow": spec.id, "count": 1, "engine": "qwen", "scene": what, "format": req.fmt,
                               "refs": 1, "name": req.name, "project": req.project, "module": module, "cards": []})
        reviews.set_extra(f.path, "qc_text_fix", {"job": job["id"], "segment": segment, "text": text, "max_objects": f.max_objects, "prompt": scene})
        return {"job": job["id"], "state": job.get("state", "running"), "position": job.get("position", 0)}

    face_dl = {"running": False, "error": None}

    @app.post("/api/faces/setup")
    def faces_setup(body: dict):
        """Laedt die InsightFace-Modelle (ca. 280 MB) nach ausdruecklicher Bestaetigung."""
        from ..qc.face import FaceEngine, models_present
        if not body.get("confirm"):
            raise StudioError("Download nicht bestaetigt.")
        if face_dl["running"]:
            raise StudioError("Der Download laeuft bereits.")
        if models_present():
            return {"ready": True}

        def work():
            face_dl.update(running=True, error=None)
            try:
                with face_lock:
                    face_holder["e"] = FaceEngine(allow_download=True)
                    face_holder["e"]._load()
            except Exception as e:
                face_dl["error"] = str(e)
            face_dl["running"] = False
        threading.Thread(target=work, daemon=True).start()
        return {"ready": False, "downloading": True}

    @app.get("/api/faces/status")
    def faces_status():
        from ..qc.face import models_present
        import importlib.util as iu
        return {"ready": bool(iu.find_spec("insightface")) and models_present(), "package": bool(iu.find_spec("insightface")),
                "models": models_present(), "downloading": face_dl["running"], "error": face_dl["error"],
                "model": "InsightFace buffalo_l (ca. 280 MB, nur nicht-kommerzielle Nutzung)"}

    @app.post("/api/refs-apply")
    def refs_apply(items: list[ApplyItem]):
        """Uebernimmt bestaetigte Vorschlaege: Gruppe setzen und/oder in den Kategorie-Ordner verschieben."""
        out = []
        for it in items[:200]:
            try:
                p = ref_path(it.id)
                idx, rel = it.id.split("/", 1)
                parts = rel.split("/")
                new_id = it.id
                if it.category:
                    if len(parts) != 2:
                        raise StudioError("Bild liegt nicht in einem Ordner: Kategorie bitte per Karte aendern.")
                    cur = cards.root_category(int(idx))
                    if cur != it.category:
                        r = cards.set_image_category(f"{idx}/{parts[0]}", parts[1], it.category)
                        new_id = f"{r['moved_to']}/{r['file']}"
                        p = ref_path(new_id)
                if it.group is not None:
                    try:
                        cards.set_group(p, it.group)
                    except Exception as e:  # neue ID trotzdem melden, damit die Oberflaeche nicht ins Leere zeigt
                        out.append({"id": it.id, "new_id": new_id, "ok": False, "error": f"Gruppe nicht gesetzt: {e}"})
                        continue
                out.append({"id": it.id, "new_id": new_id, "ok": True})
            except (StudioError, HTTPException) as e:
                out.append({"id": it.id, "new_id": it.id, "ok": False, "error": getattr(e, "detail", None) or str(e)})
        return out

    # Alte Adressen der frueheren Oberflaeche (/next/, /alt/) leiten auf / um.
    @app.get("/next", include_in_schema=False)
    @app.get("/next/", include_in_schema=False)
    @app.get("/alt", include_in_schema=False)
    @app.get("/alt/", include_in_schema=False)
    def moved():
        return RedirectResponse("/")

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


def main():
    import uvicorn
    try:
        s = load_settings()
    except config.ConfigError as e:
        raise SystemExit(f"Fehler in der Konfiguration: {e}")
    host = "127.0.0.1"
    if s.network_enabled:
        if not netsec.AuthStore().configured():
            raise SystemExit("Netzzugriff ist in config/local.toml eingeschaltet, aber es gibt kein Passwort. "
                             "Zuerst: python -m no0bz_production_studio.cli set-password")
        if not s.allowed_hosts:
            raise SystemExit("Netzzugriff braucht [network] allowed_hosts in config/local.toml (Adressen/Namen, unter denen das Studio erreichbar ist).")
        host = s.bind_host
        print(f"Netzzugriff AN: {host}:{s.ui_port} (nur mit Anmeldung; HTTP ist unverschluesselt: nur im Heimnetz oder ueber Tailscale benutzen)")
    uvicorn.run(create_app(s), host=host, port=s.ui_port, log_level="warning", proxy_headers=False)


if __name__ == "__main__":
    main()
