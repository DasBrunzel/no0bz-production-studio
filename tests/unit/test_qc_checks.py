"""Tests der weiteren QC-Pruefungen (Format, Bildfehler, Referenzvergleiche) mit synthetischen Bildern."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import numpy as np
from PIL import Image, ImageFilter

from no0bz_production_studio.qc import checks as c


def _noise(path, size=(640, 360), seed=0):
    rng = np.random.default_rng(seed)
    Image.fromarray(rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)).save(path)


class FakeEmbedder:
    """Liefert je Bild einen festen Vektor: Dateiname bestimmt die Richtung."""
    def __init__(self, vec_by_name):
        self.v = vec_by_name
        self.calls = 0

    def embed(self, images):
        self.calls += 1
        out = []
        for im in images:
            name = Path(im).stem if isinstance(im, (str, Path)) else "gen"
            v = np.array(self.v.get(name, self.v["gen"]), dtype=float)
            out.append(v / np.linalg.norm(v))
        return np.stack(out)


class FormatTests(unittest.TestCase):
    def test_format(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.png"
            _noise(p, (1280, 720))
            self.assertEqual(c.check_format(p, fmt="16:9")["status"], c.OK)
            self.assertEqual(c.check_format(p, fmt="9:16")["status"], c.DEVIATION)
            self.assertEqual(c.check_format(p, fmt="9:16")["hint"], "Seitenverhältnis 1,778 statt 0,562.")
            self.assertEqual(c.check_format(p, width=1280, height=720)["status"], c.OK)
            self.assertEqual(c.check_format(p, fmt="frei")["status"], c.SKIPPED)
            self.assertEqual(c.check_format(p)["status"], c.SKIPPED)


class DefectTests(unittest.TestCase):
    def test_sharp_vs_blurred_vs_flat(self):
        with tempfile.TemporaryDirectory() as t:
            sharp, blur, flat, white = (Path(t) / n for n in ("s.png", "b.png", "f.png", "w.png"))
            _noise(sharp)
            Image.open(sharp).filter(ImageFilter.GaussianBlur(12)).save(blur)
            Image.new("RGB", (640, 360), (120, 120, 120)).save(flat)
            a = np.zeros((360, 640, 3), np.uint8)
            a[:, :400] = 255
            a[:, 400:] = rng = np.random.default_rng(1).integers(0, 255, (360, 240, 3))
            Image.fromarray(a).save(white)
            self.assertEqual(c.check_defects(sharp)[0]["status"], c.OK)
            self.assertEqual(c.check_defects(blur)[0]["status"], c.DEVIATION)
            self.assertEqual(c.check_defects(flat)[1]["status"], c.DEVIATION)
            self.assertEqual(c.check_defects(white)[1]["status"], c.UNSURE)


class FakeFace:
    def __init__(self, bbox):
        self.bbox = bbox


class FakeFaceEngine:
    def __init__(self, boxes):
        self.boxes = boxes

    def faces(self, path):
        return [FakeFace(b) for b in self.boxes]


class CompositionTests(unittest.TestCase):
    def test_cut_face(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.png"
            _noise(p, (640, 360))
            ok = c.check_composition(p, FakeFaceEngine([(200, 50, 300, 170)]))
            self.assertEqual((ok["status"], ok["faces"]), (c.OK, 1))
            right = c.check_composition(p, FakeFaceEngine([(560, 50, 700, 190)]))   # ragt 60 px ueber den Rand
            self.assertEqual((right["status"], right["cut"]), (c.UNSURE, [1]))
            top = c.check_composition(p, FakeFaceEngine([(200, -40, 300, 80)]))
            self.assertEqual(top["status"], c.UNSURE)
            touch = c.check_composition(p, FakeFaceEngine([(540, 50, 640, 170)]))    # genau am Rand, nicht darueber
            self.assertEqual(touch["status"], c.OK)
            mixed = c.check_composition(p, FakeFaceEngine([(200, 50, 300, 170), (600, 50, 700, 170)]))
            self.assertEqual((mixed["status"], mixed["cut"]), (c.UNSURE, [2]))

    def test_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.png"
            _noise(p)
            self.assertEqual(c.check_composition(p, None)["status"], c.SKIPPED)
            self.assertEqual(c.check_composition(p, FakeFaceEngine([]))["status"], c.SKIPPED)
            self.assertEqual(c.check_composition(p, FakeFaceEngine([(1, 1, 20, 20)]))["status"], c.SKIPPED)  # zu klein
            r = c.quality_check(p, [], None, fmt="16:9", face_engine=FakeFaceEngine([(600, 10, 700, 130)]))
            self.assertEqual(r["overall"], c.UNSURE)


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        d = Path(self.t.name)
        self.gen, self.loc, self.obj = d / "gen.png", d / "loc.png", d / "obj.png"
        for p in (self.gen, self.loc, self.obj):
            _noise(p, seed=hash(p.name) % 100)

    def tearDown(self):
        self.t.cleanup()

    def test_location_verdicts(self):
        refs = [{"role": "location", "path": str(self.loc), "name": "Bank"}]
        same = FakeEmbedder({"gen": [1, 0.05], "loc": [1, 0]})   # Kosinus ~0,999
        r = c.check_reference(same, self.gen, refs)[0]
        self.assertEqual(r["status"], c.OK)
        far = FakeEmbedder({"gen": [1, 1], "loc": [1, -1]})       # Kosinus 0
        r = c.check_reference(far, self.gen, refs)[0]
        self.assertEqual(r["status"], c.DEVIATION)
        self.assertIn("Inpainting", r["hint"])
        mid = FakeEmbedder({"gen": [1, 0.55], "loc": [1, 0]})     # Kosinus ~0,876
        self.assertEqual(c.check_reference(mid, self.gen, refs)[0]["status"], c.UNSURE)

    def test_object_only_value(self):
        e = FakeEmbedder({"gen": [1, 0], "obj": [0, 1]})
        r = c.check_reference(e, self.gen, [{"role": "object", "path": str(self.obj)}])[0]
        self.assertEqual(r["status"], c.SKIPPED)   # nie ein Urteil
        self.assertIn("similarity", r)

    def test_character_skipped_and_unknown_role(self):
        e = FakeEmbedder({"gen": [1, 0]})
        rows = c.check_reference(e, self.gen, [{"role": "character", "path": str(self.loc)}])
        self.assertEqual(rows, [])
        self.assertEqual(e.calls, 0)

    def test_color_roles(self):
        d = Path(self.t.name)
        dark, light = d / "dark.png", d / "light.png"
        Image.new("RGB", (64, 64), (10, 10, 10)).save(dark)
        Image.new("RGB", (64, 64), (240, 240, 240)).save(light)
        e = FakeEmbedder({"gen": [1, 0]})
        same = c.check_reference(e, dark, [{"role": "lighting", "path": str(dark)}])[0]
        diff = c.check_reference(e, dark, [{"role": "style", "path": str(light)}])[0]
        self.assertEqual(same["status"], c.OK)
        self.assertEqual(diff["status"], c.DEVIATION)

    def test_quality_check_without_embedder_and_overall(self):
        r = c.quality_check(self.gen, [{"role": "location", "path": str(self.loc)}], None, fmt="16:9")
        self.assertTrue(any(x["status"] == c.SKIPPED and x["area"] == "Referenz" for x in r["checks"]))
        self.assertEqual(r["overall"], c.OK)
        r2 = c.quality_check(self.gen, [], None, fmt="9:16")
        self.assertEqual(r2["overall"], c.DEVIATION)


if __name__ == "__main__":
    unittest.main()
