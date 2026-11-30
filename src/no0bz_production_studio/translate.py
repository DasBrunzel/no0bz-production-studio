"""Uebersetzer Deutsch -> Englisch fuer Szenenbeschreibungen: Opus-MT (ONNX, CPU, ca. 110 MB), optional Ollama.

Opus-MT: Xenova/opus-mt-de-en (ONNX, quantisiert) + Helsinki-NLP/opus-mt-de-en (SentencePiece, Vokabular), huggingface.co in `models/opus_mt_de_en/`.
Ollama (optional, lokal): http://127.0.0.1:11434, Modell frei waehlbar.
"""
import json
import threading
import urllib.request
from pathlib import Path

from .config import ROOT
from .errors import StudioError

MODEL_DIR = ROOT / "models" / "opus_mt_de_en"
BASE = "https://huggingface.co/"
FILES = {"encoder_model_quantized.onnx": "Xenova/opus-mt-de-en/resolve/main/onnx/encoder_model_quantized.onnx",
         "decoder_model_quantized.onnx": "Xenova/opus-mt-de-en/resolve/main/onnx/decoder_model_quantized.onnx",
         "source.spm": "Helsinki-NLP/opus-mt-de-en/resolve/main/source.spm",
         "target.spm": "Helsinki-NLP/opus-mt-de-en/resolve/main/target.spm",
         "vocab.json": "Helsinki-NLP/opus-mt-de-en/resolve/main/vocab.json"}
START, EOS, PAD = 58100, 0, 58100


def models_ready(model_dir: Path = MODEL_DIR) -> bool:
    return all((Path(model_dir) / f).is_file() and (Path(model_dir) / f).stat().st_size > 100 for f in FILES)


def download_models(progress: dict | None = None, model_dir: Path = MODEL_DIR) -> None:
    Path(model_dir).mkdir(parents=True, exist_ok=True)
    for i, (name, rel) in enumerate(FILES.items()):
        dest = Path(model_dir) / name
        if dest.is_file() and dest.stat().st_size > 100:
            continue
        tmp = dest.with_name(name + ".part")
        req = urllib.request.Request(BASE + rel, headers={"User-Agent": "no0bz-production-studio"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                total, got = int(r.headers.get("Content-Length") or 0), 0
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


class OpusMT:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.dir, self._lock, self._ready = Path(model_dir), threading.Lock(), False

    def _load(self):
        if self._ready:
            return
        try:
            import numpy as np
            import onnxruntime as ort
            import sentencepiece as spm
        except ImportError as e:
            raise StudioError("Der Uebersetzer braucht onnxruntime und sentencepiece (pip install -r requirements-classify.txt).") from e
        if not models_ready(self.dir):
            raise StudioError("Die Uebersetzer-Modelle fehlen (ca. 110 MB). In den Einstellungen einrichten.")
        self.np = np
        o = ort.SessionOptions()
        o.intra_op_num_threads = 4
        self.enc = ort.InferenceSession(str(self.dir / "encoder_model_quantized.onnx"), o, providers=["CPUExecutionProvider"])
        self.dec = ort.InferenceSession(str(self.dir / "decoder_model_quantized.onnx"), o, providers=["CPUExecutionProvider"])
        self.sp_src, self.sp_tgt = spm.SentencePieceProcessor(), spm.SentencePieceProcessor()
        self.sp_src.Load(str(self.dir / "source.spm"))
        self.sp_tgt.Load(str(self.dir / "target.spm"))
        self.vocab = json.loads((self.dir / "vocab.json").read_text("utf-8"))
        self.inv = {v: k for k, v in self.vocab.items()}
        self._ready = True

    def _sentence(self, text: str, max_len: int = 160) -> str:
        np = self.np
        unk = self.vocab.get("<unk>", 1)
        pieces = self.sp_src.EncodeAsPieces(text)
        ids = np.array([[self.vocab.get(p, unk) for p in pieces] + [EOS]], dtype=np.int64)
        mask = np.ones_like(ids)
        hidden = self.enc.run(None, {"input_ids": ids, "attention_mask": mask})[0]
        out = [START]
        for _ in range(max_len):
            logits = self.dec.run(None, {"input_ids": np.array([out], dtype=np.int64), "encoder_attention_mask": mask,
                                         "encoder_hidden_states": hidden})[0][0, -1].copy()
            logits[PAD] = -1e9
            nxt = int(logits.argmax())
            if nxt == EOS:
                break
            out.append(nxt)
        return self.sp_tgt.DecodePieces([self.inv.get(i, "") for i in out[1:]]).strip()

    def translate(self, text: str) -> str:
        import re
        with self._lock:
            self._load()
            parts = [p for p in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if p.strip()]
            return " ".join(self._sentence(p) for p in parts)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # Weiterleitungen nie folgen


def no_redirect_opener():
    return urllib.request.build_opener(_NoRedirect)


def ollama_chat(url: str, model: str, system: str, user: str, timeout: float = 120) -> str:
    """Einfacher Aufruf eines Ollama-Servers im eigenen Netz (localhost, private Adresse, Tailscale)."""
    from .netsec import check_ollama_url
    url = check_ollama_url(url)
    if "cloud" in model.lower():
        raise StudioError("Cloud-Modelle von Ollama sind nicht erlaubt.")
    body = json.dumps({"model": model, "stream": False, "options": {"temperature": 0.3},
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(url + "/api/chat", body, {"Content-Type": "application/json"})
    try:
        with no_redirect_opener().open(req, timeout=timeout) as r:
            return json.load(r)["message"]["content"].strip()
    except Exception as e:
        raise StudioError(f"Ollama nicht erreichbar oder Fehler ({e}). Server starten (ollama serve) und Modell pruefen.")
