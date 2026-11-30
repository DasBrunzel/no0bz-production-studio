"""Gesichtsvergleich per ArcFace-Embedding (InsightFace buffalo_l).

Misst die Aehnlichkeit (Kosinus) zwischen einem erzeugten Bild und Referenzbildern derselben
Person. Optionale Abhaengigkeiten: siehe requirements-qc.txt. Ergebnis ist ein Hinweis fuer
den Benutzer, keine automatische Freigabe/Ablehnung.
"""
from dataclasses import dataclass

from ..errors import StudioError


def models_present(model: str = "buffalo_l") -> bool:
    """Sind die InsightFace-Modelle schon lokal da? (sonst wuerde InsightFace sie beim ersten Aufruf selbst laden)"""
    from pathlib import Path
    d = Path.home() / ".insightface" / "models" / model
    return d.is_dir() and any(d.glob("*.onnx"))


MIN_FACE_PX = 110  # darunter fallen die Aehnlichkeitswerte erfahrungsgemaess deutlich ab


@dataclass
class Face:
    embedding: object   # normierter numpy-Vektor
    bbox: tuple
    det_score: float


def cosine(a, b) -> float:
    """Kosinus-Aehnlichkeit zweier (beliebig normierter) Vektoren."""
    import numpy as np
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


class FaceEngine:
    def __init__(self, model="buffalo_l", det_size=(640, 640), providers=None, allow_download=False):
        self._allow_download = allow_download
        self._model, self._det, self._providers = model, det_size, providers or ["CPUExecutionProvider"]
        self._app = None

    def _load(self):
        if self._app is None:
            if not self._allow_download and not models_present(self._model):
                raise StudioError("Die Gesichts-Modelle (InsightFace buffalo_l, ca. 280 MB) fehlen. "
                                  "Bitte in den Einstellungen mit Bestaetigung herunterladen.")
            try:
                from insightface.app import FaceAnalysis
            except ImportError as e:
                raise StudioError("Die Gesichtsmetrik braucht InsightFace: .venv/bin/pip install -r requirements-qc.txt") from e
            self._app = FaceAnalysis(name=self._model, providers=self._providers,
                                     allowed_modules=["detection", "recognition"])
            self._app.prepare(ctx_id=-1, det_size=self._det)
        return self._app

    def faces(self, path: str) -> list[Face]:
        import cv2
        img = cv2.imread(str(path))
        if img is None:
            raise StudioError(f"Bild nicht lesbar: {path}")
        out = [Face(f.normed_embedding, tuple(float(x) for x in f.bbox), float(f.det_score)) for f in self._load().get(img)]
        return sorted(out, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)

    def compare(self, generated: str, references: list[str], any_face: bool = False) -> dict:
        """Aehnlichkeit des Ergebnisses zu jeder Referenz.

        Standard: nur das groesste Gesicht des Ergebnisses. any_face=True: bestes Gesicht von allen
        (fuer Szenen mit mehreren Personen).
        """
        gen = self.faces(generated)
        pick = gen if any_face else gen[:1]
        result = {"generated": str(generated), "faces_in_generated": len(gen), "references": [],
                  "largest_face_px": round(max(gen[0].bbox[2] - gen[0].bbox[0], gen[0].bbox[3] - gen[0].bbox[1])) if gen else 0}
        if gen and result["largest_face_px"] < MIN_FACE_PX:
            result["hint"] = (f"Gesicht nur {result['largest_face_px']} px gross: Vergleich unzuverlaessig "
                              "(Werte fallen bei kleinen Gesichtern ab).")
        for ref in references:
            rf = self.faces(ref)
            entry = {"reference": str(ref), "faces_in_reference": len(rf), "similarity": None}
            if gen and rf:
                entry["similarity"] = round(max(cosine(g.embedding, r.embedding) for g in pick for r in rf[:1]), 4)
            result["references"].append(entry)
        sims = [r["similarity"] for r in result["references"] if r["similarity"] is not None]
        result["mean_similarity"] = round(sum(sims) / len(sims), 4) if sims else None
        return result


def verdict(sim, thresholds=(0.35, 0.5)) -> str:
    """Grobe Einordnung gegen freigegebene Referenzen (kalibriert 2026-11-29, siehe docs/QC_FACE.md)."""
    if sim is None:
        return "kein Gesicht erkannt"
    low, high = thresholds
    return "passt" if sim >= high else ("unsicher" if sim >= low else "weicht ab")
