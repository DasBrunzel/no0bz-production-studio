"""Orchestrierung: Referenzen -> Prompt -> Workflow -> ComfyUI -> gespeichertes Ergebnis.

Keine automatischen Schleifen: ein Aufruf erzeugt hoechstens `count` Bilder (max. 4),
jede Wiederholung ist eine bewusste Entscheidung des Benutzers.
"""
import dataclasses
import json
import random
import re
import tempfile
import time
from pathlib import Path
from dataclasses import dataclass, field

from .comfy_client import ComfyClient
from .comfy_env import ComfyEnv
from .model_info import ModelInfo
from .comfy_client import combo_options
from .errors import StudioError, WorkflowError
from . import ingredients_sheet as ing
from .formats import cap_edge, resolve_size
from .loras import MAX_USER_LORAS, LoraCatalog, norm as lora_norm
from .ref_video import add_to_workflow as add_video_refs, check_video, fit_clip, probe as probe_video, prepare as prepare_video
from .results import ResultStore, sha256_file
from .roles import REALISM_SUFFIX, Reference, build_prompt, filter_words
from .workflows import WorkflowRegistry

MAX_COUNT = 4
VIDEO_SUFFIXES = {".mp4", ".webm", ".mov"}
MAX_COUNT_EXPERT = 16


@dataclass
class GenerationRequest:
    scene: str
    refs: list[Reference]
    fmt: str = "16:9"
    quality: str = "standard"
    engine: str = "qwen"          # qwen (Referenztreue) oder flux2 (schnell)
    mode: str = "generate"        # generate | edit | inpaint
    workflow_id: str | None = None
    project: str = "default"
    name: str = "scene"
    seed: int | None = None
    count: int = 1
    vars: dict | None = None      # z. B. {"SEGMENT": "bass guitar"}
    single_subject: bool = False
    realism: bool = False         # True = Anti-Filter-Text anhaengen (natuerlicher Foto-Look)
    raw_prompt: bool = False      # True = scene unveraendert als Prompt verwenden (z. B. Kamera-LoRA)
    width: int | None = None      # freie Aufloesung (zusammen mit height), sonst fmt/quality
    height: int | None = None
    expert: bool = False          # Experten-Modus: hoehere Grenzen (Anzahl, Megapixel)
    module: str = "reference"      # Modul, aus dem der Auftrag kommt (Inhaltsrichtlinie des Moduls)
    nsfw: bool = False            # Erwachsenen-Inhalt (nur Vermerk im Sidecar; Pruefung geschieht in der Oberflaeche/API)
    videos: list[str] = field(default_factory=list)  # Pfade von Video-Referenzen (<Video n>, bis 3) fuer Workflows mit "video_refs"
    prompt_assist: dict | None = None  # Vermerk des Prompt-Helfers (Anbieter, Ollama-Modell, Version) fuers Protokoll
    video_secs: float = 12.0      # Video-Referenzen auf diese Laenge kuerzen (hoechstens 15 s)
    source_video: str | None = None  # Pfad eines fertigen Clips (Studio-Ergebnis) fuer Nachbearbeitungs-Workflows ("source_video": true im Manifest)
    audio: str | None = None      # Pfad einer Audio-Referenz (<Audio 1>, z. B. Musik) fuer Workflows mit "audio": true
    loras: list = field(default_factory=list)  # frei gewaehlte LoRAs [{"file", "strength", "enabled"}] fuer Workflows mit "lora_slot"
    commercial: bool = False      # True = nur LoRAs mit kommerziell erlaubter Lizenz
    pose_source: str | None = None  # Pfad eines Fotos: das Studio erzeugt daraus die Pose-Map (pose.extract.1) und nutzt sie als Bild 1 (Workflows mit needs: pose_map)


class Engine:
    def __init__(self, client: ComfyClient, registry: WorkflowRegistry, store: ResultStore, catalog: LoraCatalog | None = None,
                 comfy_dir: Path | None = None, hash_cache: Path | None = None):
        self.client, self.registry, self.store = client, registry, store
        self.model_info = ModelInfo(comfy_dir, hash_cache)
        self.env = ComfyEnv(client, comfy_dir)   # Umgebungsangaben fuers Protokoll (lesend, nie fehlerhaft fuer den Auftrag)
        self.catalog = catalog if catalog is not None else LoraCatalog.load(registry.dir)

    def available_loras(self) -> set[str] | None:
        """LoRA-Dateien, die ComfyUI kennt (inkl. extra_model_paths); None = nicht ermittelbar."""
        if not hasattr(self.client, "object_info"):
            return None
        try:
            spec = self.client.object_info().get("LoraLoaderModelOnly", {}).get("input", {}).get("required", {}).get("lora_name")
        except StudioError:
            return None
        names = combo_options(spec)
        return {lora_norm(n) for n in names} if names else None

    def check_loras(self, spec, req) -> tuple[list[dict], list[str]]:
        """Preflight der frei gewaehlten LoRAs (Datei, Basis, Teststatus, Lizenz/Inhalt). Gibt (Auswahl, Warnungen) zurueck."""
        picks = [p for p in (req.loras or []) if p.get("enabled", True)]
        slot = spec.data.get("lora_slot")
        if slot and slot.get("required") and not picks:
            raise WorkflowError(f"{spec.id} braucht mindestens eine LoRA (Auswahl LoRAs auf Erzeugen, Staerke 0 = unwirksam).")
        if not picks:
            return [], []
        if not slot:
            raise WorkflowError(f"{spec.id} hat keinen LoRA-Slot (Manifest-Feld lora_slot): keine frei waehlbaren LoRAs.")
        if len(picks) > min(int(slot.get("max", 3)), MAX_USER_LORAS):
            raise WorkflowError(f"{spec.id}: hoechstens {min(int(slot.get('max', 3)), MAX_USER_LORAS)} LoRAs.")
        fixed = fixed_loras(spec.path.read_text(encoding="utf-8"))
        v = {**spec.defaults, **(req.vars or {})}
        if v.get("LORA") and float(v.get("STRENGTH", 1) or 0) != 0:
            fixed.append(v["LORA"])  # die ueber die Variable LORA gewaehlte Stil-LoRA gilt als fest
        return self.catalog.validate_selection(slot["base"], picks, fixed=fixed, commercial=req.commercial, available=self.available_loras(),
                                               nsfw=bool(req.nsfw))

    def extract_pose(self, req: GenerationRequest, on_progress=None, cancelled=None) -> tuple[GenerationRequest, dict]:
        """Schritt 1 der Verkettung: erzeugt aus `req.pose_source` mit pose.extract.1 die Pose-Map und setzt sie als Bild 1 vor `req.refs`.

        Die Pose-Map wird wie jedes Ergebnis gespeichert (Galerie, ungeprueft); bei leerer Pose-Map bricht der Auftrag klar ab."""
        src = req.pose_source
        if not Path(src).is_file():
            raise WorkflowError("Pose-Quelle nicht gefunden.")
        sub = GenerationRequest(
            scene="pose map", refs=[Reference(path=src, role="character", name="Pose-Quelle")], workflow_id="pose.extract.1",
            engine="pose", mode="generate", project=req.project, name=f"{req.name}_posemap", seed=req.seed, count=1,
            raw_prompt=True, expert=req.expert, module=req.module, nsfw=req.nsfw)
        pose_spec = self.registry.get("pose.extract.1")
        out = self.generate(sub, on_progress=on_progress, cancelled=cancelled)
        pose_path = out[0]["path"]
        if pose_map_is_empty(pose_path):
            raise WorkflowError(f"Auf dem Foto der Pose-Quelle wurde keine Person erkannt (Pose-Map leer, gespeichert als {Path(pose_path).name}). "
                                "Bitte ein Foto mit einer gut sichtbaren Person waehlen.")
        # Rolle "style": die Pose-Map ist keine Person; die Pose-Workflows nutzen ohnehin einen festen Prompt (force_raw_prompt)
        pose_ref = Reference(path=pose_path, role="style", name="Pose-Map")
        chain = {"source": {"file": src, "sha256": sha256_file(src)},
                 "pose_map": {"file": pose_path, "sha256": sha256_file(pose_path), "workflow": pose_spec.id, "version": pose_spec.version}}
        return dataclasses.replace(req, refs=[pose_ref, *req.refs], pose_source=None), chain

    def preflight(self, spec) -> None:
        """Prueft vor dem Senden, ob ComfyUI alle benoetigten Nodes kennt."""
        missing = sorted(set(spec.nodes) - self.client.available_nodes())
        if missing:
            raise WorkflowError(f"In ComfyUI fehlen Nodes fuer {spec.id}: {', '.join(missing)}")

    def generate(self, req: GenerationRequest, on_progress=None, on_result=None, cancelled=None) -> list[dict]:
        limit = MAX_COUNT_EXPERT if req.expert else MAX_COUNT
        if not 1 <= req.count <= limit:
            raise WorkflowError(f"count muss zwischen 1 und {limit} liegen (keine unbegrenzten Schleifen).")
        spec = (self.registry.get(req.workflow_id) if req.workflow_id
                else self.registry.select(req.engine, req.mode, len(req.refs)))
        needs_pose = "pose_map" in (spec.data.get("needs") or [])
        if req.pose_source and not needs_pose:
            raise WorkflowError(f"{spec.id} nimmt keine Pose-Quelle (nur Pose-Workflows mit needs: pose_map).")
        n_given = len(req.refs) + (1 if req.pose_source else 0)
        if n_given != spec.n_refs:
            raise WorkflowError(f"{spec.id} braucht genau {spec.n_refs} Referenz(en), erhalten: {n_given}"
                                + (" (inkl. Pose-Quelle)." if req.pose_source else "."))
        audio_mode = spec.data.get("audio")  # True = Pflicht, "optional" = wahlfrei, sonst keine Audio-Referenz
        if audio_mode is True and not req.audio:
            raise WorkflowError(f"{spec.id} braucht eine Audio-Referenz.")
        if not audio_mode and req.audio:
            raise WorkflowError(f"{spec.id} nimmt keine Audio-Referenz (Workflow mit Endung _a verwenden).")
        if req.audio:
            check_audio(req.audio)
        if bool(spec.data.get("source_video")) != bool(req.source_video):
            raise WorkflowError(f"{spec.id} " + ("braucht einen fertigen Clip (source_video)." if spec.data.get("source_video") else "nimmt keinen source_video."))
        if req.source_video:
            check_video(req.source_video)
        vr = spec.data.get("video_refs")
        if req.videos and not vr:
            raise WorkflowError(f"{spec.id} nimmt keine Video-Referenzen (Workflow mit Endung _a verwenden).")
        if vr and len(req.videos) > vr["max"]:
            raise WorkflowError(f"Hoechstens {vr['max']} Video-Referenzen, erhalten: {len(req.videos)}.")
        for v in req.videos:
            check_video(v)
        merged_vars = {**spec.defaults, **(req.vars or {})}
        if spec.data.get("source_fit") and req.source_video:  # Groesse und Laenge aus dem Quellclip (Deblur), nicht aus Vorgaben
            pi = probe_video(req.source_video)
            merged_vars.update(fit_clip(pi["w"], pi["h"], pi["secs"], pi["fps"]))
        missing_vars = [v for v in spec.vars if v not in merged_vars]
        if missing_vars:
            raise WorkflowError(f"Fuer {spec.id} fehlen Variablen: {', '.join(missing_vars)}")
        spec.check_vars(merged_vars)
        self.preflight(spec)
        user_loras, lora_warnings = self.check_loras(spec, req)
        chain = None
        if req.pose_source:  # Verkettung: Foto -> Pose-Map (Zwischenergebnis wird gespeichert, nie verworfen) -> Bild 1
            req, chain = self.extract_pose(req, on_progress, cancelled)
        if spec.data.get("free_before") and hasattr(self.client, "free_memory"):
            self.client.free_memory()  # grosse Modelle (H3 mit vielen Referenzen): vorher Speicher frei raeumen

        prompt = req.scene if req.raw_prompt or spec.data.get("force_raw_prompt") or not req.refs else build_prompt(req.scene, req.refs, req.single_subject, spec.data.get("ref_label", "Image {n}"))
        warnings = [] if req.realism else [f"Filter-Wort im Prompt: '{w}' (kann AI-Look verstaerken)" for w in filter_words(prompt)]
        warnings += lora_warnings
        if needs_pose:
            if pose_map_is_empty(req.refs[0].path if req.refs else None):
                raise WorkflowError("Bild 1 ist eine leere Pose-Map (kein Skelett erkannt). Foto ohne Person? Mit einem Foto, auf dem eine Person zu sehen ist, neu erzeugen.")
            if not chain:
                warnings += pose_map_warnings(req.refs[0].path if req.refs else None)
        if req.realism:
            prompt = f"{prompt} {REALISM_SUFFIX}"
        sheet_img, sheet_info = None, None
        if spec.data.get("sheet"):  # Referenzbogen aus den Bildern bauen (Original bleibt unveraendert) und als einziges Bild REF1 verwenden
            vw, vh = int(merged_vars.get("VID_W", 0)), int(merged_vars.get("VID_H", 0))
            if (vw, vh) not in ing.CLIP_SIZES.values():
                raise WorkflowError(f"{spec.id}: Groesse {vw}x{vh} nicht vorgesehen (erlaubt: {', '.join(f'{a}x{b}' for a, b in ing.CLIP_SIZES.values())}).")
            if int(merged_vars.get("FRAMES", 0)) not in ing.FRAME_CHOICES:
                raise WorkflowError(f"{spec.id}: FRAMES muss {', '.join(map(str, ing.FRAME_CHOICES))} sein (8*k+1 Bilder, 2 bis 4 s).")
            orient = ing.orientation(vw, vh)
            prompt = ing.compose_prompt(len(req.refs), orient, str((req.vars or {}).get("CHARACTER", "")), req.scene)
            warnings = [] if req.realism else [f"Filter-Wort im Prompt: '{w}' (kann AI-Look verstaerken)" for w in filter_words(prompt)]
            warnings += lora_warnings
            sheet_img = ing.build([r.path for r in req.refs], orient)
            sheet_info = {"panels": len(req.refs), "orientation": orient, "size": list(sheet_img.size)}
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td) / "ingredients_sheet.png"
                sheet_img.save(tmp, "PNG")
                uploaded = [self.client.upload_image(str(tmp))]
        else:
            uploaded = [self.client.upload_image(r.path) for r in req.refs]
        audio_up = self.client.upload_image(req.audio) if req.audio else None
        source_up = self.client.upload_image(req.source_video) if req.source_video else None
        video_up = []
        if req.videos:
            area = int(merged_vars.get("VID_W", 640)) * int(merged_vars.get("VID_H", 352))
            with tempfile.TemporaryDirectory() as td:
                for i, v in enumerate(req.videos):
                    out_p = Path(td) / f"{Path(v).stem}_ref24.mp4"
                    prepare_video(v, out_p, req.video_secs, area)
                    video_up.append(self.client.upload_image(str(out_p)))
        base_seed = req.seed if req.seed is not None else random.randint(0, 2**31 - 1)
        out = []
        for i in range(req.count):
            if cancelled and cancelled():
                raise WorkflowError("Abgebrochen.")
            seed = base_seed + i
            values = {"PROMPT": prompt, "SEED": seed, **merged_vars}
            if source_up:
                values["VIDEO"] = source_up
            if audio_mode:
                values["AUDIO"] = audio_up or "-"
                values["AUDIO_SECS"] = round(int(merged_vars.get("FRAMES", 24)) / 24.0, 2)  # Audio auf Clip-Laenge kuerzen (24 Bilder/s)
            for n, up in enumerate(uploaded, 1):
                values[f"REF{n}"] = up
            if spec.size_from == "format":
                values["WIDTH"], values["HEIGHT"] = cap_edge(*resolve_size(
                    req.fmt, spec.data.get("force_quality", req.quality), req.width, req.height, req.expert),
                    spec.data.get("max_edge"))
            wf = spec.render(values)
            slot_ids = apply_lora_slot(wf, spec.data["lora_slot"], user_loras) if user_loras else []
            if audio_mode and not audio_up:  # wahlfrei und nicht angegeben: Audio-Knoten entfernen
                for nid in ("32", "33"):
                    wf.pop(nid, None)
                wf["5"]["inputs"].pop("ref_audios.ref_audio_0", None)
            if video_up:
                add_video_refs(wf, video_up, vr.get("node", "5"))
            t0 = time.time()
            images = self.client.wait(self.client.queue(wf), on_progress=on_progress)
            videos = [im for im in images if Path(im.get("filename", "")).suffix.lower() in VIDEO_SUFFIXES]
            images = [im for im in images if im not in videos] or images
            final = _pick(images, spec.data["pick_output"]) if spec.data.get("pick_output") else images[-1]  # z. B. Segment-Workflows: Composite statt Rohbild
            meta = {
                "workflow": {"id": spec.id, "version": spec.version, "file": spec.data["file"]},
                "engine": spec.engine, "format": req.fmt, "quality": req.quality, "seed": seed,
                "prompt": prompt, "scene": req.scene, "vars": merged_vars,
                "references": [{"role": r.role, "name": r.name, "file": r.path, "sha256": sha256_file(r.path)}
                               for r in req.refs],
                "warnings": warnings, "realism": req.realism, "nsfw": req.nsfw, "module": req.module,
                "models": list(spec.models), "model_files": self.model_info.describe(list(spec.models)), "loras": collect_loras(wf, self.catalog, slot_ids, merged_vars.get("LORA")),
                "lora_catalog_version": self.catalog.version, "duration_s": round(time.time() - t0, 1),
                "environment": self.env.snapshot({n.get("class_type") for n in wf.values() if isinstance(n, dict) and n.get("class_type")}),
                "status": "unreviewed",  # Freigabe erfolgt nur durch den Benutzer
            }
            if sheet_info:
                meta["ingredients_sheet"] = sheet_info
            if req.prompt_assist:
                meta["prompt_assist"] = req.prompt_assist
            if chain:
                meta["pose_chain"] = chain
            if req.source_video:
                meta["source_video"] = {"file": req.source_video, "sha256": sha256_file(req.source_video)}
            if req.videos:
                meta["videos"] = [{"file": v, "sha256": sha256_file(v)} for v in req.videos]
            if req.audio:
                meta["audio"] = {"file": req.audio, "sha256": sha256_file(req.audio)}
            if videos:  # Clip neben dem Vorschaubild ablegen; das Vorschaubild ist das Ergebnis, der Clip gehoert dazu
                meta["video"] = True
            path = self.store.save(req.project, req.name, self.client.fetch_image(final), meta)
            if sheet_img is not None:  # den gebauten Bogen mit dem Ergebnis aufbewahren (nie ueberschreiben)
                sp = path.parent / "_sheets" / (path.stem + ".png")  # Unterordner mit "_": erscheint nicht als eigenes Ergebnis in der Galerie
                sp.parent.mkdir(exist_ok=True)
                if not sp.exists():
                    sheet_img.save(sp, "PNG")
            if videos:
                vp = path.with_suffix(Path(videos[-1]["filename"]).suffix.lower())
                with open(vp, "xb") as f:
                    f.write(self.client.fetch_image(videos[-1]))
            out.append({"path": str(path), "seed": seed, "workflow": spec.id, "warnings": warnings})
            if chain:
                out[-1]["pose_map"] = chain["pose_map"]["file"]
            if on_result:
                on_result(out[-1])
        return out


def pose_map_is_empty(path) -> bool:
    """True, wenn das Bild praktisch einfarbig dunkel ist (DWPose hat auf einem Foto ohne Person nichts gezeichnet)."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("L")
            im.thumbnail((256, 256))
            return im.getextrema()[1] < 24
    except Exception:  # nicht lesbar: nicht blockieren
        return False


def pose_map_warnings(path) -> list[str]:
    """Bild 1 muss eine Pose-Map sein (Skelett auf dunklem Grund). Nur ein Hinweis, geprueft wird die mittlere Helligkeit."""
    msg = ["Experimentell: Bild 1 muss eine Pose-Map (Skelett, z. B. OpenPose) sein; Erzeugen kannst du sie mit dem Workflow \"Pose-Map aus Foto\" (pose.extract.1)."]
    try:
        from PIL import Image, ImageStat
        with Image.open(path) as im:
            im = im.convert("L")
            im.thumbnail((128, 128))
            if ImageStat.Stat(im).mean[0] > 70:
                msg.append("Bild 1 ist hell und sieht nicht wie eine Pose-Map aus (erwartet: Skelett auf dunklem Hintergrund).")
    except Exception:  # Pillow fehlt oder Datei nicht lesbar: nur der Grundhinweis
        pass
    return msg


LORA_CLASSES = ("LoraLoaderModelOnly", "LoraLoader")


def fixed_loras(workflow_text: str) -> list[str]:
    """Feste, wirksame LoRA-Dateien einer Workflow-Vorlage (ohne Platzhalter), fuer die Konfliktpruefung.

    Knoten mit fester Staerke 0 sind unwirksam und zaehlen nicht als fest (die LoRA bleibt waehlbar)."""
    try:
        wf = json.loads(re.sub(r"(?<!\")\{\{\w+\}\}(?!\")", "1", workflow_text))  # unquotierte Platzhalter (Zahlen)
    except ValueError:
        return sorted(set(re.findall(r'"lora_name"\s*:\s*"([^"{}]+)"', workflow_text)))
    out = set()
    for node in (wf.values() if isinstance(wf, dict) else []):
        if not isinstance(node, dict) or node.get("class_type") not in LORA_CLASSES:
            continue
        inp = node.get("inputs", {})
        name, s = inp.get("lora_name"), inp.get("strength_model")
        if not isinstance(name, str) or re.search(r"[{}]", name):
            continue
        if isinstance(s, (int, float)) and s == 0:
            continue
        out.add(name)
    return sorted(out)


def apply_lora_slot(wf: dict, slot: dict, picks: list[dict]) -> list[str]:
    """Haengt eine Kette LoraLoaderModelOnly hinter `after_node` ein und leitet alle Verbraucher auf das Kettenende um.

    Die Kette steht hinter den festen Workflow-LoRAs. Gibt die neuen Knoten-IDs zurueck."""
    after = str(slot["after_node"])
    if after not in wf:
        raise WorkflowError(f"lora_slot: Knoten {after} fehlt im Workflow.")
    prev, ids = after, []
    chain = {}
    for i, p in enumerate(picks, 1):
        nid = f"lora_slot_{i}"
        if nid in wf:
            raise WorkflowError(f"lora_slot: Knoten-ID {nid} schon belegt.")
        chain[nid] = {"class_type": "LoraLoaderModelOnly",
                      "inputs": {"model": [prev, 0], "lora_name": p["file"], "strength_model": float(p["strength"])}}
        prev = nid
        ids.append(nid)
    for nid, node in wf.items():
        for k, v in node.get("inputs", {}).items():
            if isinstance(v, list) and len(v) == 2 and str(v[0]) == after and v[1] == 0:
                node["inputs"][k] = [prev, 0]
    wf.update(chain)
    return ids


def collect_loras(wf: dict, catalog: LoraCatalog, slot_ids=(), var_lora=None) -> list[dict]:
    """Protokollzeilen aller wirksamen LoRAs (Staerke != 0) eines gerenderten Workflows, in Anwendungsreihenfolge."""
    nodes = {nid: n for nid, n in wf.items() if n.get("class_type") in LORA_CLASSES}

    def depth(nid, seen=()):
        src = nodes[nid]["inputs"].get("model")
        d = 1
        if isinstance(src, list) and src and str(src[0]) in nodes and str(src[0]) not in seen:
            d += depth(str(src[0]), seen + (nid,))
        return d
    rows = []
    for nid in sorted(nodes, key=lambda n: (depth(n), str(n))):
        inp = nodes[nid]["inputs"]
        s = inp.get("strength_model")
        if not isinstance(s, (int, float)) or s == 0:
            continue
        user = nid in slot_ids or (var_lora is not None and lora_norm(inp.get("lora_name", "")) == lora_norm(var_lora))
        rows.append((inp.get("lora_name", ""), float(s), "user" if user else "workflow"))
    return [catalog.snapshot(f, s, i, src) for i, (f, s, src) in enumerate(rows, 1)]


AUDIO_SUFFIXES = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
MAX_AUDIO = 50 * 1024 * 1024


def check_audio(path) -> None:
    p = Path(path)
    if p.suffix.lower() not in AUDIO_SUFFIXES:
        raise WorkflowError(f"Audio-Typ {p.suffix or '?'} nicht erlaubt (wav, mp3, flac, ogg, m4a).")
    if not p.is_file():
        raise WorkflowError(f"Audio-Referenz nicht gefunden: {p.name}")
    if p.stat().st_size > MAX_AUDIO:
        raise WorkflowError("Audio-Datei zu gross (max. 50 MB).")


def _pick(images, token):
    for im in images:
        if token in im.get("filename", ""):
            return im
    return images[-1]
