"""Testmatrix: Konfiguration, Zellen, Fortsetzen, Auswertung, Bericht, Kontaktbogen."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import testmatrix as tm
from no0bz_production_studio.errors import StudioError
from no0bz_production_studio.workflows import WorkflowRegistry


def row(w, sc, seed, sim, s=10.0, status="ok", **kw):
    r = {"workflow": w, "scene": sc, "seed": seed, "status": status, "sim": sim, "seconds": s, "face_px": 200, "small_face": False}
    r.update(kw)
    return r


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.cfg = tm.load_config(ROOT / "workflows" / "testmatrix.json")

    def test_shipped_config_valid(self):
        reg = WorkflowRegistry(ROOT / "workflows")
        for w in self.cfg["workflows"]:
            self.assertEqual(reg.get(w["id"]).n_refs, len(self.cfg["references"]))
        self.assertEqual(len(tm.make_cells(self.cfg)), 4 * 3 * 4)
        self.assertEqual(len(tm.make_cells(self.cfg, self.cfg["stages"]["core"])), 4 * 3 * 2)

    def test_v2_config(self):
        v2 = tm.load_config(ROOT / "workflows" / "testmatrix_v2.json")
        self.assertEqual(len(v2["face_references"]), 3)
        self.assertEqual(len(tm.make_cells(v2)), 4 * 4 * 4)
        self.assertEqual(v2["references"], self.cfg["references"])   # Modell-Eingaben wie v1
        self.assertEqual(self.cfg["face_references"], [self.cfg["face_reference"]])   # v1 wird auf eine Liste normiert

    def test_score_faces(self):
        import numpy as np

        class F:
            def __init__(self, e, bbox=(0, 0, 100, 120)):
                self.embedding, self.bbox = np.array(e, float), bbox
        refs = {"a": [1, 0], "b": [0, 1]}
        r = tm.score_faces([F([1, 0.1]), F([0.1, 1], (0, 0, 300, 200))], refs)
        self.assertEqual(r["sim_ref"], "a")   # beide Gesichter ~0,995; das erste passt zu a minimal besser oder gleich
        self.assertGreater(r["sim"], 0.99)
        self.assertEqual(set(r["sim_by_ref"]), {"a", "b"})
        self.assertEqual(r["faces"], 2)
        self.assertEqual(tm.score_faces([], refs)["sim"], None)
        o = tm.score_faces([F([1, 0])], {"a": [1, 0], "b": [0, 1]})
        self.assertEqual((o["sim"], o["sim_by_ref"]["b"], o["face_px"]), (1.0, 0.0, 120))

    def test_invalid(self):
        for mut in (lambda c: c.pop("seeds"), lambda c: c["seeds"].append(11),
                    lambda c: c["scenes"].append(copy.deepcopy(c["scenes"][0])),
                    lambda c: c["stages"].update(x=[999]), lambda c: c["scenes"][0].pop("prompt")):
            c = copy.deepcopy(self.cfg)
            mut(c)
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "c.json"
                p.write_text(json.dumps(c))
                with self.assertRaises(StudioError):
                    tm.load_config(p)

    def test_cells_filter_and_order(self):
        cells = tm.make_cells(self.cfg, [11], ["qwen.multiref.2"], ["ganzkoerper"])
        self.assertEqual([c.key for c in cells], ["qwen.multiref.2|ganzkoerper|11"])
        with self.assertRaises(StudioError):
            tm.make_cells(self.cfg, [5])
        wfs = [c.workflow for c in tm.make_cells(self.cfg)]
        self.assertEqual(wfs, sorted(wfs, key=wfs.index))   # Workflow aussen: kein Hin-und-her


class TestResume(unittest.TestCase):
    def test_pending(self):
        with tempfile.TemporaryDirectory() as d:
            img = Path(d) / "a.png"
            img.write_bytes(b"x")
            cells = [tm.Cell("w", "s", i) for i in (1, 2, 3, 4)]
            rows = [row("w", "s", 1, 0.6, path=str(img)), row("w", "s", 2, None, status="error"),
                    row("w", "s", 3, 0.6, path=str(Path(d) / "weg.png"))]
            self.assertEqual([c.seed for c in tm.pending(cells, rows)], [3, 4])           # Fehler bleibt stehen, fehlendes Bild neu
            self.assertEqual([c.seed for c in tm.pending(cells, rows, True)], [2, 3, 4])

    def test_merge_and_roundtrip(self):
        rows = tm.merge_row([row("w", "s", 1, None, status="error")], row("w", "s", 1, 0.7))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "ok")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "results.json"
            self.assertEqual(tm.load_results(p)["rows"], [])
            tm.save_results(p, {"schema": tm.SCHEMA, "rows": rows})
            self.assertEqual(tm.load_results(p)["rows"], rows)
            p.write_text(json.dumps({"schema": 99, "rows": []}))
            with self.assertRaises(StudioError):
                tm.load_results(p)


class TestAggregate(unittest.TestCase):
    def test_stats(self):
        rows = [row("w", "s", 1, 0.4, 10), row("w", "s", 2, 0.6, 20), row("w", "s", 3, None, 30),
                row("w", "s", 4, None, status="error", s=None), row("w", "t", 1, 0.5, small_face=True)]
        a = tm.aggregate(rows)[("w", "s")]
        self.assertEqual((a["cells"], a["errors"], a["no_face"]), (4, 1, 1))
        self.assertEqual((a["sim"]["n"], a["sim"]["mean"], a["sim"]["min"], a["sim"]["max"]), (2, 0.5, 0.4, 0.6))
        self.assertAlmostEqual(a["sim"]["sd"], 0.141, places=3)
        self.assertEqual(a["seconds"]["mean"], 20.0)
        self.assertEqual(tm.aggregate(rows)[("w", "t")]["small_face"], 1)
        self.assertEqual(tm.aggregate([row("w", "s", 1, None, status="error", s=None)])[("w", "s")]["sim"]["mean"], None)

    def test_report_and_sheet(self):
        from PIL import Image
        cfg = {"name": "t", "workflows": [{"id": "w", "label": "W"}], "thresholds": {"unsicher": 0.35, "passt": 0.5},
               "scenes": [{"id": "s", "label": "S", "fmt": "3:4", "prompt": "p"}]}
        with tempfile.TemporaryDirectory() as d:
            img = Path(d) / "a.png"
            Image.new("RGB", (60, 80), "gray").save(img)
            rows = [row("w", "s", 1, 0.62, path=str(img)), row("w", "s", 2, None, status="error", s=None, error="boom")]
            md = tm.markdown_report(cfg, rows)
            self.assertIn("0,62", md)
            self.assertIn("FEHLER", md)
            self.assertIn("boom", md)
            p = tm.contact_sheet(cfg, rows, "s", Path(d) / "k.jpg")
            self.assertTrue(p.exists())
            p2 = tm.contact_sheet(cfg, rows, "s", Path(d) / "k.jpg")   # nie ueberschreiben
            self.assertNotEqual(p, p2)
            self.assertIsNone(tm.contact_sheet(cfg, rows, "nix", Path(d) / "n.jpg"))


if __name__ == "__main__":
    unittest.main()
