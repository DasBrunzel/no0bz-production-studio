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
# Erkennungswert, ab dem ein Gesicht als "groesstes Gesicht" zaehlt (2026-12-10: Hinterkopf einer Rueckansicht 0,60;
# kleinster Wert eines echten groessten Gesichts in 200 Ergebnissen 0,67, Median 0,89). Siehe docs/QC_FACE.md.
MIN_DET_SCORE = 0.65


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

    def compare(self, generated: str, references: list[str], any_face: bool = False, same_person: bool = False) -> dict:
        """Aehnlichkeit des Ergebnisses zu jeder Referenz.

        Standard: das groesste Gesicht mit ausreichendem Erkennungswert (`MIN_DET_SCORE`); erreicht keines
        den Wert, das groesste ueberhaupt. same_person=True (Workflow-Eigenschaft `faces_same_person`, z. B.
        Charakterbogen mit Vorder-, Seiten- und Rueckansicht): das Gesicht mit der hoechsten mittleren
        Aehnlichkeit zu allen Referenzen. any_face=True: je Referenz das beste Gesicht von allen (Szenen mit
        mehreren Personen, Haken in der Oberflaeche). Begruendung: docs/QC_FACE.md.
        """
        gen = self.faces(generated)
        ref_faces = [self.faces(ref) for ref in references]
        idx = pick_face(gen, [rf[0].embedding for rf in ref_faces if rf], same_person) if gen else None
        rule = "jedes" if any_face else ("bestes" if same_person else "groesstes")
        result = {"generated": str(generated), "faces_in_generated": len(gen), "references": [],
                  "largest_face_px": _px(gen[0]) if gen else 0, "face_px": _px(gen[idx]) if gen else 0,
                  "face_index": idx, "face_det": round(gen[idx].det_score, 3) if gen else None, "face_rule": rule}
        if gen and result["face_px"] < MIN_FACE_PX:
            result["hint"] = (f"Gesicht nur {result['face_px']} px gross: Vergleich unzuverlaessig "
                              "(Werte fallen bei kleinen Gesichtern ab).")
        pick = gen if any_face else gen[idx:idx + 1] if gen else []
        for ref, rf in zip(references, ref_faces):
            entry = {"reference": str(ref), "faces_in_reference": len(rf), "similarity": None}
            if pick and rf:
                entry["similarity"] = round(max(cosine(g.embedding, rf[0].embedding) for g in pick), 4)
            result["references"].append(entry)
        sims = [r["similarity"] for r in result["references"] if r["similarity"] is not None]
        result["mean_similarity"] = round(sum(sims) / len(sims), 4) if sims else None
        return result


def _px(f: Face) -> int:
    return round(max(f.bbox[2] - f.bbox[0], f.bbox[3] - f.bbox[1]))


def pick_face(faces: list[Face], ref_embeddings: list, same_person: bool = False, min_det: float = None) -> int:
    """Index des zu vergleichenden Gesichts in `faces` (nach Flaeche absteigend sortiert, wie `FaceEngine.faces`).

    Standard: das groesste Gesicht mit Erkennungswert >= min_det (sonst das groesste). same_person: das Gesicht
    mit der hoechsten mittleren Aehnlichkeit zu den Referenzen; nur fuer Bilder, in denen alle Gesichter dieselbe
    Person zeigen sollen, weil es in einer Szene sonst eine kleine passende Nebenfigur statt der Hauptperson waehlt.
    """
    if not faces:
        raise ValueError("keine Gesichter")
    if same_person and ref_embeddings:
        return max(range(len(faces)), key=lambda i: sum(cosine(faces[i].embedding, e) for e in ref_embeddings))
    min_det = MIN_DET_SCORE if min_det is None else min_det
    return next((i for i, f in enumerate(faces) if f.det_score >= min_det), 0)


def verdict(sim, thresholds=(0.35, 0.5)) -> str:
    """Grobe Einordnung gegen freigegebene Referenzen (kalibriert 2026-11-29, siehe docs/QC_FACE.md)."""
    if sim is None:
        return "kein Gesicht erkannt"
    low, high = thresholds
    return "passt" if sim >= high else ("unsicher" if sim >= low else "weicht ab")
