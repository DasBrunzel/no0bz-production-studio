"""Gesichtswahl der Gesichtsmetrik (qc/face.py) mit kuenstlichen Embeddings, ohne InsightFace."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import numpy as np

from no0bz_production_studio.qc import face as fm
from no0bz_production_studio.qc.face import Face, FaceEngine, pick_face

PERSON = np.array([1.0, 0.0, 0.0])      # Referenzperson
STRANGER = np.array([0.0, 1.0, 0.0])    # fremde Person
BACK = np.array([0.03, 0.2, 0.98])      # Hinterkopf: kaum Aehnlichkeit


def face(vec, size, det, x=0):
    v = np.asarray(vec, float)
    return Face(v / np.linalg.norm(v), (x, 0, x + size, size), det)


def sort(faces):
    return sorted(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)


class FakeEngine(FaceEngine):
    def __init__(self, by_path):
        super().__init__()
        self.by_path = by_path

    def faces(self, path):
        return sort(self.by_path[path])


class PickTests(unittest.TestCase):
    def test_charsheet_back_view_not_picked(self):
        """Fall 2026-12-10: Hinterkopf der Rueckansicht ist das groesste 'Gesicht' (Erkennungswert 0,60)."""
        g = sort([face(BACK, 329, 0.599), face(PERSON + [0, .2, 0], 264, 0.838, 400), face(PERSON + [0, .6, 0], 260, 0.792, 800)])
        self.assertEqual(pick_face(g, [PERSON]), 1)                    # groesstes mit Erkennungswert >= 0,65
        self.assertEqual(pick_face(g, [PERSON], same_person=True), 1)  # Bogen: bestes Gesicht
        eng = FakeEngine({"sheet": g, "ref": [face(PERSON, 300, 0.9)]})
        for kw in ({}, {"same_person": True}):
            r = eng.compare("sheet", ["ref"], **kw)
            self.assertGreater(r["mean_similarity"], 0.9)
            self.assertEqual(r["face_index"], 1)
            self.assertEqual(r["largest_face_px"], 329)
            self.assertEqual(r["face_px"], 264)

    def test_sheet_profile_view_largest_but_confident(self):
        """Bogen, bei dem eine schwache Ansicht mit gutem Erkennungswert die groesste ist: nur same_person hilft."""
        g = sort([face(BACK, 330, 0.70), face(PERSON, 260, 0.86, 400)])
        self.assertEqual(pick_face(g, [PERSON]), 0)
        self.assertEqual(pick_face(g, [PERSON], same_person=True), 1)

    def test_scene_main_person_wrong_stays_flagged(self):
        """Szene: Hauptperson (gross) ist fremd, die Referenzperson nur klein im Hintergrund.
        Standard und Bogen-Regel duerfen hier nicht auseinanderlaufen, ohne dass es auffaellt: Standard waehlt die
        Hauptperson und meldet 'weicht ab'; nur die (fuer Szenen nicht gesetzte) same_person-Regel wuerde 'passt' liefern."""
        g = sort([face(STRANGER, 400, 0.90), face(PERSON, 90, 0.80, 500)])
        eng = FakeEngine({"scene": g, "ref": [face(PERSON, 300, 0.9)]})
        r = eng.compare("scene", ["ref"])
        self.assertEqual(r["face_index"], 0)
        self.assertEqual(fm.verdict(r["mean_similarity"]), "weicht ab")
        self.assertEqual(r["face_rule"], "groesstes")
        self.assertEqual(eng.compare("scene", ["ref"], same_person=True)["face_index"], 1)

    def test_low_confidence_everywhere_falls_back_to_largest(self):
        g = sort([face(PERSON, 200, 0.55), face(STRANGER, 100, 0.60, 300)])
        self.assertEqual(pick_face(g, [PERSON]), 0)

    def test_single_face_unchanged(self):
        g = [face(PERSON, 200, 0.9)]
        self.assertEqual(pick_face(g, [PERSON]), 0)
        self.assertEqual(pick_face(g, [PERSON], same_person=True), 0)

    def test_same_person_uses_mean_over_references(self):
        """Bei mehreren Referenzen zaehlt das Mittel, nicht der Bestwert einer einzelnen Referenz."""
        a, b = np.array([1.0, 0, 0]), np.array([0.6, 0.8, 0])
        g = sort([face([1, 0, 0], 300, 0.9), face([0.8, 0.6, 0], 250, 0.9, 400)])
        self.assertEqual(pick_face(g, [a, b], same_person=True), 1)

    def test_any_face_and_no_face(self):
        g = sort([face(STRANGER, 400, 0.9), face(PERSON, 150, 0.8, 500)])
        eng = FakeEngine({"scene": g, "empty": [], "ref": [face(PERSON, 300, 0.9)]})
        r = eng.compare("scene", ["ref"], any_face=True)
        self.assertEqual(r["face_rule"], "jedes")
        self.assertGreater(r["mean_similarity"], 0.99)
        e = eng.compare("empty", ["ref"])
        self.assertIsNone(e["mean_similarity"])
        self.assertIsNone(e["face_index"])
        with self.assertRaises(ValueError):
            pick_face([], [PERSON])


if __name__ == "__main__":
    unittest.main()
