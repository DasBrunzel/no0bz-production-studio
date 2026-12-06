"""Bilderkennung fuer Vorschlaege (Kategorie/Gruppe): CLIP-Zero-Shot ueber ONNX Runtime, laeuft auf der CPU.

Das Ergebnis ist nur ein Vorschlag; Verschieben/Gruppieren geschieht erst nach Bestaetigung durch den Benutzer.
Modell: Xenova/clip-vit-base-patch32 (ONNX, quantisiert, ca. 150 MB, Quelle huggingface.co), liegt in `models/clip_onnx/`.
"""
import json
import threading
import urllib.request
from pathlib import Path

from .config import ROOT
from .errors import StudioError

MODEL_DIR = ROOT / "models" / "clip_onnx"
BASE = "https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/"
FILES = {"vision_model_quantized.onnx": "onnx/vision_model_quantized.onnx",
         "text_model_quantized.onnx": "onnx/text_model_quantized.onnx",
         "tokenizer.json": "tokenizer.json", "preprocessor_config.json": "preprocessor_config.json"}

# Prompt -> (Kategorie, Gruppe, Anzeige). Kategorien entsprechen den Referenzordnern (Charakter/Ort/Requisit).
LABELS = [
    ("a portrait photo of a person", "Charakter", "", "Person (Portrait)"),
    ("a full body photo of a person", "Charakter", "", "Person (Ganzkoerper)"),
    ("a group of people", "Charakter", "", "Personengruppe"),
    ("a cartoon or 3d render of a character", "Charakter", "", "Figur / Illustration"),
    ("a wooden marionette puppet", "Charakter", "", "Puppe"),
    ("an interior of a room", "Ort", "Innenraum", "Innenraum"),
    ("a concert stage with lights", "Ort", "Bühne", "Bühne"),
    ("a kitchen", "Ort", "Innenraum", "Küche"),
    ("a bedroom or living room", "Ort", "Innenraum", "Wohnraum"),
    ("a street or building outdoors", "Ort", "Draußen", "Straße / Gebäude"),
    ("a rooftop or a landscape outdoors", "Ort", "Draußen", "Dach / Landschaft"),
    ("a basement band rehearsal room", "Ort", "Innenraum", "Probenraum"),
    ("an electric guitar", "Requisit", "Instrumente", "E-Gitarre"),
    ("an acoustic guitar", "Requisit", "Instrumente", "Akustikgitarre"),
    ("a bass guitar", "Requisit", "Instrumente", "Bass"),
    ("a drum kit", "Requisit", "Instrumente", "Schlagzeug"),
    ("a microphone on a stand", "Requisit", "Instrumente", "Mikrofon"),
    ("a keyboard synthesizer or dj mixer", "Requisit", "Instrumente", "Keyboard / DJ-Pult"),
    ("a television or computer monitor", "Requisit", "Technik", "Fernseher / Monitor"),
    ("a smartphone or camera", "Requisit", "Technik", "Handy / Kamera"),
    ("a speaker or guitar amplifier", "Requisit", "Technik", "Lautsprecher / Verstärker"),
    ("a chair or a table", "Requisit", "Möbel", "Möbel"),
    ("a car or motorcycle", "Requisit", "Fahrzeuge", "Fahrzeug"),
    ("a jacket, shirt or shoes", "Requisit", "Kleidung", "Kleidung"),
    ("a bottle, cup or food", "Requisit", "Alltag", "Flasche / Essen"),
    ("a cd disc or a book", "Requisit", "Medien", "CD / Buch"),
    ("a logo, text or graphic", "Requisit", "Grafik", "Logo / Schrift"),
]


def models_ready() -> bool:
    return all((MODEL_DIR / f).is_file() and (MODEL_DIR / f).stat().st_size > 100 for f in FILES)


def download_models(progress: dict | None = None) -> None:
    """Laedt die Modelldateien (nur von huggingface.co). Nur nach ausdruecklicher Aktion des Benutzers aufrufen."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for i, (name, rel) in enumerate(FILES.items()):
        dest = MODEL_DIR / name
        if dest.is_file() and dest.stat().st_size > 100:
            continue
        tmp = dest.with_name(name + ".part")
        req = urllib.request.Request(BASE + rel, headers={"User-Agent": "no0bz-production-studio"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                got = 0
                while chunk := r.read(1 << 20):
                    f.write(chunk)
                    got += len(chunk)
                    if progress is not None:
                        progress.update(file=name, done_mb=round(got / 2**20, 1), total_mb=round(total / 2**20, 1),
                                        step=i + 1, steps=len(FILES))
        except Exception as e:
            tmp.unlink(missing_ok=True)
            raise StudioError(f"Download von {name} fehlgeschlagen: {e}")
        tmp.replace(dest)


class Classifier:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.dir = Path(model_dir)
        self._lock = threading.Lock()
        self._ready = False

    def _load(self):
        if self._ready:
            return
        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as e:
            raise StudioError("Die Bilderkennung braucht onnxruntime und tokenizers: "
                              ".venv/bin/pip install -r requirements-classify.txt") from e
        if not models_ready():
            raise StudioError("Die Modelldateien fehlen. In den Einstellungen die Bilderkennung einrichten (ca. 150 MB).")
        self.np = np
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.vis = ort.InferenceSession(str(self.dir / "vision_model_quantized.onnx"), opts, providers=["CPUExecutionProvider"])
        txt = ort.InferenceSession(str(self.dir / "text_model_quantized.onnx"), opts, providers=["CPUExecutionProvider"])
        tok = Tokenizer.from_file(str(self.dir / "tokenizer.json"))
        tok.enable_padding(length=77)
        tok.enable_truncation(max_length=77)
        enc = [tok.encode(f"a photo of {p}" if not p.startswith("a ") else p) for p, *_ in LABELS]
        feeds = {"input_ids": np.array([e.ids for e in enc], dtype=np.int64)}
        names = {i.name for i in txt.get_inputs()}
        if "attention_mask" in names:
            feeds["attention_mask"] = np.array([e.attention_mask for e in enc], dtype=np.int64)
        emb = txt.run(None, feeds)[0]
        self.text = emb / np.linalg.norm(emb, axis=1, keepdims=True)
        self._ready = True

    def _prep(self, path):
        from PIL import Image
        with Image.open(path) as im:
            return self._prep_image(im)

    def _prep_image(self, im):
        from PIL import Image
        np = self.np
        im = im.convert("RGB")
        w, h = im.size
        s = 224 / min(w, h)
        im = im.resize((max(224, round(w * s)), max(224, round(h * s))), Image.BICUBIC)
        w, h = im.size
        l, t = (w - 224) // 2, (h - 224) // 2
        a = np.asarray(im.crop((l, t, l + 224, t + 224)), dtype=np.float32) / 255.0
        mean = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
        std = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)
        return ((a - mean) / std).transpose(2, 0, 1)

    def classify(self, paths: list[str], top: int = 3) -> list[dict]:
        with self._lock:
            self._load()
            np = self.np
            out = []
            for p in paths:
                try:
                    x = self._prep(p)[None]
                except Exception as e:
                    out.append({"error": f"Bild nicht lesbar: {e}"})
                    continue
                emb = self.vis.run(None, {"pixel_values": x})[0]
                emb = emb / np.linalg.norm(emb, axis=1, keepdims=True)
                logits = 100.0 * (emb @ self.text.T)[0]
                e = np.exp(logits - logits.max())
                probs = e / e.sum()
                order = np.argsort(-probs)[:top]
                sug = [{"label": LABELS[i][3], "category": LABELS[i][1], "group": LABELS[i][2], "prob": round(float(probs[i]), 3)}
                       for i in order]
                out.append({"top": sug[0], "suggestions": sug})
            return out

    def embed(self, images: list) -> "object":
        """Normierte CLIP-Bildvektoren (Zeile je Bild) fuer Pfade oder PIL-Bilder; Grundlage der Referenzvergleiche der QC."""
        from PIL import Image
        with self._lock:
            self._load()
            np = self.np
            xs = []
            for im in images:
                if isinstance(im, (str, Path)):
                    with Image.open(im) as f:
                        xs.append(self._prep_image(f))
                else:
                    xs.append(self._prep_image(im))
            emb = self.vis.run(None, {"pixel_values": np.stack(xs)})[0]
            return emb / np.linalg.norm(emb, axis=1, keepdims=True)
