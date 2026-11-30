"""Lokale Studio-Oberflaeche (FastAPI). Nur 127.0.0.1; Freigabe/Ablehnung ausschliesslich durch den Benutzer."""
import hashlib
import io
import re
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..cards import CardStore
from ..comfy_client import ComfyClient
from ..config import ROOT, Settings, load_settings
from ..engine import MAX_COUNT, Engine, GenerationRequest
from ..errors import StudioError
from ..formats import resolve_size
from ..jobs import JobManager
from ..results import ResultStore
from ..review import IMAGE_SUFFIXES, ReviewStore
from ..roles import REALISM_SUFFIX, ROLES, Reference, build_prompt, filter_words
from ..workflows import WorkflowRegistry

STATIC = Path(__file__).parent / "static"
UI_FORMATS = ["16:9", "9:16"]
ENGINES = {
    "qwen": "Qwen-Image-Edit-2511 (Referenztreue, Objekte, stilisierte Figuren)",
    "flux2_9b": "FLUX.2 Klein 9B (fotografischer Look, nicht-kommerziell)",
    "h3image": "MiniMax H3 Image (Ort + mehrere Figuren, langsam)",
    "flux2": "FLUX.2 Klein 4B (schnelle Entwuerfe)",
}
MODEL_FOLDERS = {"qwen": "qwen_image_edit_2511", "flux2": "flux2_klein_4b", "flux2_9b": "flux2_klein_9b",
                 "h3image": "minimax_h3_image"}
MAX_UPLOAD = 50 * 1024 * 1024
REF12 = re.compile(r"(^|[^a-z0-9])ref[ _-]?[12]([^0-9]|$)", re.I)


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
    count: int = Field(1, ge=1, le=MAX_COUNT)
    vars: dict = {}
    single_subject: bool = False
    realism: bool = False
    raw_prompt: bool = False
    kade_mode: bool = False


class ReviewIn(BaseModel):
    path: str
    status: str
    note: str | None = None


class PromoteIn(BaseModel):
    path: str
    dir_index: int = 0       # Index in reference_dirs (nicht kade_dirs)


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


def create_app(settings: Settings | None = None, client=None) -> FastAPI:
    s = settings or load_settings()
    app = FastAPI(title="no0bz Production Studio", docs_url=None, redoc_url=None)
    client = client or ComfyClient(s.comfy_url)
    registry = WorkflowRegistry(s.workflows_dir)
    store = ResultStore(s.data_dir)
    reviews = ReviewStore(s.data_dir)
    s.data_dir.mkdir(parents=True, exist_ok=True)
    engine = Engine(client, registry, store)
    thumb_dir = ROOT / ".cache" / "thumbs"
    face_lock, face_holder = threading.Lock(), {}

    def run_job(req, on_progress, on_result):
        engine.generate(req, on_progress=on_progress, on_result=on_result)
    jobs = JobManager(run_job)

    # --- Schutz: nur lokale Aufrufe (Host-Pruefung gegen DNS-Rebinding, Origin-Pruefung gegen CSRF) ---
    @app.middleware("http")
    async def local_only(request: Request, call_next):
        host = (request.headers.get("host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost", "[::1]", "testserver"):
            return JSONResponse({"detail": "Nur lokaler Zugriff."}, status_code=403)
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD") and origin and (origin.split("://", 1)[-1].split(":")[0] not in ("127.0.0.1", "localhost", "[::1]", "testserver")):
            return JSONResponse({"detail": "Fremde Herkunft abgelehnt."}, status_code=403)
        return await call_next(request)

    @app.exception_handler(StudioError)
    async def studio_error(_r, e):
        return JSONResponse({"detail": str(e)}, status_code=400)

    # --- Referenzordner (nur lesen) ---
    def ref_roots():
        return [d.resolve() for d in s.reference_dirs] + [d.resolve() for d in s.kade_dirs]

    def is_kade(p: Path) -> bool:
        p = p.resolve()
        return any(d.resolve() == p or d.resolve() in p.parents for d in s.kade_dirs)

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
                "formats": UI_FORMATS, "engines": ENGINES, "roles": list(ROLES), "max_count": MAX_COUNT,
                "ref_dir_names": [d.name for d in s.reference_dirs], "upload_dirs": [d.name for d in s.reference_dirs + s.kade_dirs], "has_kade_dirs": bool(s.kade_dirs), "ref_dirs": len(s.reference_dirs) + len(s.kade_dirs)}

    @app.get("/api/workflows")
    def workflows():
        return [{"id": w.id, "engine": w.engine, "mode": w.mode, "refs": w.data["refs"], "vars": w.vars,
                 "defaults": w.defaults, "description": w.data.get("description", ""), "tested": w.data.get("tested"),
                 "size_from": w.size_from} for w in registry.specs]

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
            kade_root = i >= len(s.reference_dirs)
            if not root.is_dir():
                continue
            for p in sorted(root.rglob("*")):
                if p.suffix.lower() in IMAGE_SUFFIXES and p.is_file():
                    if "_papierkorb" in p.relative_to(root).parts:
                        continue
                    if not kade_root and is_kade(p):
                        continue  # Kade-Bilder erscheinen nur einmal (als freigegebene Kade-Referenz)
                    rel = p.relative_to(root).as_posix()
                    parent = Path(rel).parent
                    folder = root.name + ("/" + str(parent) if str(parent) != "." else "")
                    label = folder
                    if str(parent) != ".":
                        title = _json_field(p.parent / "card.json", "display_name")
                        label = root.name + "/" + (title or parent.name.replace("-", " "))
                    out.append({"id": f"{i}/{rel}", "file": p.stem,
                                "name": _json_field(p.with_suffix(".info.json"), "title") or p.stem,
                                "folder": folder, "label": label, "kade": kade_root,
                                "category": cards.root_category(i), "group": cards.group_of(p)})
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
        return {"saved": str(dest), "folder": name, "file": dest.name}

    # --- Karten / Kartei ---
    cards = CardStore(ref_roots(), skip_names=set(MODEL_FOLDERS.values()))

    @app.get("/api/cards")
    def cards_list():
        return cards.list()

    @app.get("/api/card")
    def card_get(key: str):
        return cards.get(key)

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
    def ref_image(id: str, thumb_: int = 1):
        p = ref_path(id)
        return thumb(p) if thumb_ else FileResponse(p)

    # --- Erzeugen ---
    def build_request(g: GenIn):
        if g.fmt not in UI_FORMATS:
            raise StudioError(f"Format nur {', '.join(UI_FORMATS)}.")
        if g.engine not in ENGINES:
            raise StudioError(f"Unbekannte Engine '{g.engine}'.")
        refs = []
        for r in g.refs:
            p = ref_path(r.id)
            if g.kade_mode and (not is_kade(p) or REF12.search(p.name)):
                raise StudioError(f"Kade-Modus: nur freigegebene Kade-Bilder, keine Zusatzreferenzen ({p.name}).")
            refs.append(Reference(path=str(p), role=r.role, name=r.name))
        mode = "generate"
        if g.workflow_id:
            mode = registry.get(g.workflow_id).mode
        return GenerationRequest(
            scene=g.scene, refs=refs, fmt=g.fmt, quality=g.quality, engine=g.engine, mode=mode,
            workflow_id=g.workflow_id, project=g.project or "default", name=g.name or "scene", seed=g.seed,
            count=g.count, vars=g.vars or None, single_subject=g.single_subject, realism=g.realism,
            raw_prompt=g.raw_prompt)

    @app.post("/api/preview")
    def preview(g: GenIn):
        req = build_request(g)
        spec = registry.get(req.workflow_id) if req.workflow_id else registry.select(req.engine, req.mode, len(req.refs))
        prompt = req.scene if req.raw_prompt or not req.refs else build_prompt(
            req.scene, req.refs, req.single_subject, spec.data.get("ref_label", "Image {n}"))
        warnings = [] if req.realism else [f"Filter-Wort im Prompt: '{w}'" for w in filter_words(prompt)]
        if req.realism:
            prompt = f"{prompt} {REALISM_SUFFIX}"
        tips = []
        n_people = sum(1 for r in req.refs if r.role == "character")
        if n_people >= 3 and req.engine == "qwen":
            tips.append("Ab 3 Figuren vermischt Qwen Merkmale: besser Klein 9B oder MiniMax H3.")
        if any(r.role == "location" for r in req.refs) and n_people:
            tips.append("Ortsreferenzen am besten ohne Personen, sonst werden Personen und Gegenstaende mitgenommen.")
        if req.engine == "h3image" and len(req.refs) > 4:
            tips.append("MiniMax H3 schafft auf 8 GB hoechstens 4 Referenzen.")
        if req.realism and req.engine == "qwen":
            tips.append("Fuer stilisierte Figuren (Puppen, Illustration) den Realismus-Modus NICHT verwenden.")
        w, h = resolve_size(req.fmt, spec.data.get("force_quality", req.quality)) if spec.size_from == "format" else (None, None)
        return {"workflow": spec.id, "n_refs_needed": spec.n_refs, "prompt": prompt, "warnings": warnings,
                "tips": tips, "size": [w, h]}

    @app.post("/api/generate")
    def generate(g: GenIn):
        req = build_request(g)
        spec = registry.get(req.workflow_id) if req.workflow_id else registry.select(req.engine, req.mode, len(req.refs))
        if len(req.refs) != spec.n_refs:
            raise StudioError(f"{spec.id} braucht genau {spec.n_refs} Referenz(en), gewaehlt: {len(req.refs)}.")
        job = jobs.start(req, {"workflow": spec.id, "count": req.count, "engine": req.engine, "scene": req.scene[:120]})
        return {"job": job["id"]}

    @app.get("/api/job")
    def job():
        j = jobs.current
        if not j:
            return {"state": "idle"}
        return {k: j[k] for k in ("id", "state", "elapsed", "summary", "results", "error")} | {
            "results": [{**r, "path": reviews.rel(Path(r["path"]))} for r in j["results"]]}

    # --- Ergebnisse und Freigabe ---
    @app.get("/api/results")
    def results():
        return reviews.list()

    @app.get("/api/result")
    def result(path: str):
        return reviews.item(reviews.resolve(path), full=True)

    @app.get("/api/result-image")
    def result_image(path: str, thumb_: int = 0):
        p = reviews.resolve(path)
        return thumb(p) if thumb_ else FileResponse(p)

    @app.post("/api/review")
    def review(r: ReviewIn):
        return reviews.set_status(r.path, r.status, r.note)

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
            res = fe.compare(str(p), chars, any_face=q.any_face)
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
        if not 0 <= pr.dir_index < len(s.reference_dirs):
            raise StudioError("Unbekannter Referenzordner.")
        engine_name = reviews.item(p).get("engine") or "unbekannt"
        folder = s.reference_dirs[pr.dir_index].resolve() / MODEL_FOLDERS.get(engine_name, engine_name)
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
        return {"saved": str(dest), "id": f"{pr.dir_index}/{dest.relative_to(s.reference_dirs[pr.dir_index].resolve()).as_posix()}"}

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


def main():
    import uvicorn
    s = load_settings()
    uvicorn.run(create_app(s), host="127.0.0.1", port=s.ui_port, log_level="warning")


if __name__ == "__main__":
    main()
