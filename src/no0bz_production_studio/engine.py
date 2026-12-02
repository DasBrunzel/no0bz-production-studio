"""Orchestrierung: Referenzen -> Prompt -> Workflow -> ComfyUI -> gespeichertes Ergebnis.

Keine automatischen Schleifen: ein Aufruf erzeugt hoechstens `count` Bilder (max. 4),
jede Wiederholung ist eine bewusste Entscheidung des Benutzers.
"""
import random
import tempfile
import time
from pathlib import Path
from dataclasses import dataclass, field

from .comfy_client import ComfyClient
from .errors import WorkflowError
from .formats import resolve_size
from .ref_video import add_to_workflow as add_video_refs, check_video, prepare as prepare_video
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
    video_secs: float = 12.0      # Video-Referenzen auf diese Laenge kuerzen (hoechstens 15 s)
    source_video: str | None = None  # Pfad eines fertigen Clips (Studio-Ergebnis) fuer Nachbearbeitungs-Workflows ("source_video": true im Manifest)
    audio: str | None = None      # Pfad einer Audio-Referenz (<Audio 1>, z. B. Musik) fuer Workflows mit "audio": true


class Engine:
    def __init__(self, client: ComfyClient, registry: WorkflowRegistry, store: ResultStore):
        self.client, self.registry, self.store = client, registry, store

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
        if len(req.refs) != spec.n_refs:
            raise WorkflowError(f"{spec.id} braucht genau {spec.n_refs} Referenz(en), erhalten: {len(req.refs)}.")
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
        missing_vars = [v for v in spec.vars if v not in merged_vars]
        if missing_vars:
            raise WorkflowError(f"Fuer {spec.id} fehlen Variablen: {', '.join(missing_vars)}")
        self.preflight(spec)
        if spec.data.get("free_before") and hasattr(self.client, "free_memory"):
            self.client.free_memory()  # grosse Modelle (H3 mit vielen Referenzen): vorher Speicher frei raeumen

        prompt = req.scene if req.raw_prompt or not req.refs else build_prompt(req.scene, req.refs, req.single_subject, spec.data.get("ref_label", "Image {n}"))
        warnings = [] if req.realism else [f"Filter-Wort im Prompt: '{w}' (kann AI-Look verstaerken)" for w in filter_words(prompt)]
        if req.realism:
            prompt = f"{prompt} {REALISM_SUFFIX}"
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
                values["WIDTH"], values["HEIGHT"] = resolve_size(
                    req.fmt, spec.data.get("force_quality", req.quality), req.width, req.height, req.expert)
            wf = spec.render(values)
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
            final = images[-1] if spec.id != "qwen.segment_swap" else _pick(images, "composite")
            meta = {
                "workflow": {"id": spec.id, "version": spec.version, "file": spec.data["file"]},
                "engine": spec.engine, "format": req.fmt, "quality": req.quality, "seed": seed,
                "prompt": prompt, "scene": req.scene, "vars": merged_vars,
                "references": [{"role": r.role, "name": r.name, "file": r.path, "sha256": sha256_file(r.path)}
                               for r in req.refs],
                "warnings": warnings, "realism": req.realism, "nsfw": req.nsfw, "module": req.module,
                "models": list(spec.models), "duration_s": round(time.time() - t0, 1),
                "status": "unreviewed",  # Freigabe erfolgt nur durch den Benutzer
            }
            if req.source_video:
                meta["source_video"] = {"file": req.source_video, "sha256": sha256_file(req.source_video)}
            if req.videos:
                meta["videos"] = [{"file": v, "sha256": sha256_file(v)} for v in req.videos]
            if req.audio:
                meta["audio"] = {"file": req.audio, "sha256": sha256_file(req.audio)}
            if videos:  # Clip neben dem Vorschaubild ablegen; das Vorschaubild ist das Ergebnis, der Clip gehoert dazu
                meta["video"] = True
            path = self.store.save(req.project, req.name, self.client.fetch_image(final), meta)
            if videos:
                vp = path.with_suffix(Path(videos[-1]["filename"]).suffix.lower())
                with open(vp, "xb") as f:
                    f.write(self.client.fetch_image(videos[-1]))
            out.append({"path": str(path), "seed": seed, "workflow": spec.id, "warnings": warnings})
            if on_result:
                on_result(out[-1])
        return out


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
