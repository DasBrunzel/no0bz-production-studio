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

    def test_format_size_from_workflow(self):
        """Workflows mit eigener Ausgabegroesse (Manifest `size_from` != "format") werden nicht gegen das Format geprueft."""
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "sheet.png"
            _noise(p, (1536, 768))  # z. B. Charakterbogen 2:1, Sidecar nennt trotzdem 16:9
            for src in ("reference1", "workflow"):
                r = c.check_format(p, fmt="16:9", size_from=src)
                self.assertEqual(r["status"], c.SKIPPED)
                self.assertEqual(r["size_from"], src)
                self.assertIn("Format gilt hier nicht", r["hint"])
            # normale Workflows und unbekannte Workflows: echte Formatfehler werden weiter gemeldet
            self.assertEqual(c.check_format(p, fmt="16:9", size_from="format")["status"], c.DEVIATION)
            self.assertEqual(c.check_format(p, fmt="16:9", size_from=None)["status"], c.DEVIATION)
            self.assertEqual(c.check_format(p, fmt="16:9")["status"], c.DEVIATION)
            q = Path(t) / "ok.png"
            _noise(q, (1280, 720))
            self.assertEqual(c.check_format(q, fmt="16:9", size_from="format")["status"], c.OK)
            rep = c.quality_check(p, fmt="16:9", size_from="workflow")
            self.assertEqual([x["status"] for x in rep["checks"] if x["area"] == "Ausgabeformat"], [c.SKIPPED])

    def test_manifest_size_from(self):
        """Das Manifest kennt fuer jeden Workflow `size_from`; der Sidecar-Eintrag findet den Workflow."""
        from no0bz_production_studio.workflows import WorkflowRegistry
        reg = WorkflowRegistry(Path(__file__).resolve().parents[2] / "workflows")
        self.assertTrue(all(s.size_from in ("format", "reference1", "workflow") for s in reg.specs))
        self.assertEqual(reg.spec_for({"workflow": {"id": "h3.charsheet.1"}}).size_from, "reference1")
        self.assertEqual(reg.spec_for({"workflow": {"id": "ltx.ingredients.3"}}).size_from, "workflow")
        self.assertEqual(reg.spec_for({"workflow": {"id": "flux2_9b.text_to_image"}}).size_from, "format")
        self.assertIsNone(reg.spec_for({"workflow": {"id": "gibt.es.nicht"}}))
        self.assertIsNone(reg.spec_for({}))
        self.assertTrue(reg.get("h3.charsheet.1").data.get("faces_same_person"))
        self.assertTrue(reg.get("h3.charsheet_closeups.2").data.get("faces_same_person"))
        self.assertFalse(reg.get("seedvr2.upscale.1").data.get("faces_same_person"))
        self.assertEqual({s.id for s in reg.specs if s.data.get("faces_same_person")}, {"h3.charsheet_closeups.2", "h3.charsheet.1"})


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

    def test_location_uses_best_of_whole_and_tiles(self):
        """Person im Vordergrund: Gesamtbild weicht ab, ein Ausschnitt zeigt den Ort (echte Messung 2026-12-10)."""
        class TileEmbedder:
            def embed(self, images):
                if isinstance(images[0], (str, Path)):
                    return np.array([[1.0, 0.0]])                      # Referenz
                vecs = [[0.6, 0.8]] + [[0.0, 1.0]] * (len(images) - 1)   # Gesamtbild 0,60, Ausschnitte 0
                vecs[3] = [0.95, 0.312]                                # ein Ausschnitt ~0,95
                return np.array([np.array(v) / np.linalg.norm(v) for v in vecs])
        r = c.check_reference(TileEmbedder(), self.gen, [{"role": "location", "path": str(self.loc)}])[0]
        self.assertEqual(r["status"], c.OK)
        self.assertEqual(r["method"], "clip-best")
        self.assertGreater(r["similarity"], 0.9)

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


class TestCompressionAndText(unittest.TestCase):
    def _photo(self, path):
        rng = np.random.default_rng(4)
        base = rng.integers(0, 255, (96, 128, 3), dtype=np.uint8)
        Image.fromarray(base).resize((640, 480), Image.BICUBIC).save(path)

    def test_jpeg_blocks_detected(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.png", Path(d) / "b.png"
            self._photo(a)
            Image.open(a).convert("RGB").save(Path(d) / "q.jpg", quality=8)
            Image.open(Path(d) / "q.jpg").save(b)
            self.assertEqual(c.check_compression(a)["status"], c.OK)
            self.assertEqual(c.check_compression(b)["status"], c.DEVIATION)

    def test_small_image_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.png"
            Image.new("RGB", (32, 32)).save(p)
            self.assertEqual(c.check_compression(p)["status"], c.SKIPPED)

    def test_text_found_and_clean(self):
        import shutil
        if not shutil.which("tesseract"):
            self.skipTest("Tesseract fehlt")
        from PIL import ImageDraw, ImageFont
        font = None
        for f in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
            if Path(f).exists():
                font = f
                break
        if font is None:
            self.skipTest("keine Schrift")
        with tempfile.TemporaryDirectory() as d:
            clean, txt = Path(d) / "c.png", Path(d) / "t.png"
            Image.new("RGB", (800, 450), (90, 120, 150)).save(clean)
            im = Image.new("RGB", (800, 450), (90, 120, 150))
            ImageDraw.Draw(im).text((60, 150), "CAFE BAR", font=ImageFont.truetype(font, 90), fill=(255, 255, 255))
            im.save(txt)
            self.assertEqual(c.check_text(clean)["status"], c.OK)
            self.assertEqual(c.check_text(txt)["status"], c.UNSURE)

    def test_quality_check_contains_new_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.png"
            self._photo(p)
            areas = [x["area"] for x in c.quality_check(p)["checks"]]
            self.assertIn("Kompression", areas)
            self.assertIn("Text", areas)


class TestPropsTemplate(unittest.TestCase):
    def test_props_template_has_no_text_negation(self):
        """Die Negation "no text" erzeugte im Test Buchstaben auf den Gegenstaenden (docs/knowledge/modelltests.md, 2026-12-09)."""
        from no0bz_production_studio.modules.props import MODULE
        t = MODULE["prompt_template"].lower()
        self.assertNotIn("no text", t)
        self.assertIn("unprinted", t)
        self.assertIn("{scene}", t)


class TestVisionText(unittest.TestCase):
    """Text-Pruefung ueber ein lokales Vision-Modell (Ollama), mit einem kleinen Scheinserver."""

    def _server(self, reply):
        import http.server
        import json
        import threading
        seen = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append(body)
                out = json.dumps({"message": {"content": reply}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_port}", seen

    def _img(self, d):
        p = Path(d) / "p.png"
        Image.new("RGB", (400, 300), (120, 130, 140)).save(p)
        return p

    def test_found_none_and_unloaded(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._img(d)
            url, seen = self._server('```json\n{"text_found": true, "items": ["A", "A", "EXIT"]}\n```')
            r = c.check_text(p, {"url": url, "model": "qwen3-vl:4b"})
            self.assertEqual((r["status"], r["words"], r["method"]), (c.UNSURE, ["A", "EXIT"], "vision"))
            self.assertEqual(seen[0]["keep_alive"], c.VISION_KEEP_ALIVE)   # bleibt geladen, bis ein ComfyUI-Auftrag es entlaedt
            self.assertEqual(len(seen[0]["messages"][0]["images"]), 1)
            url2, _ = self._server('{"text_found": false, "items": []}')
            r2 = c.check_text(p, {"url": url2, "model": "m"})
            self.assertEqual((r2["status"], r2["method"]), (c.OK, "vision"))

    def test_no_images_to_non_loopback_or_cloud_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._img(d)
            self.assertIsNone(c.vision_text(p, "http://203.0.113.5:11434", "m"))
            self.assertIsNone(c.vision_text(p, "http://127.0.0.1:11434", "x:cloud"))
            url, _ = self._server("kein JSON")
            self.assertIsNone(c.vision_text(p, url, "m"))        # unlesbare Antwort -> None -> Tesseract
            self.assertIsNone(c.vision_text(p, "http://127.0.0.1:9", "m"))   # nicht erreichbar
            r = c.check_text(p, {"url": "http://127.0.0.1:9", "model": "m"})
            self.assertNotEqual(r.get("method"), "vision")

    def test_unload_sends_keep_alive_zero_only_to_loopback(self):
        url, seen = self._server("{}")
        self.assertTrue(c.unload_vision(url, "qwen3-vl:4b"))
        self.assertEqual((seen[0]["model"], seen[0]["keep_alive"]), ("qwen3-vl:4b", 0))
        self.assertFalse(c.unload_vision("http://203.0.113.5:11434", "m"))
        self.assertFalse(c.unload_vision(url, ""))
        self.assertFalse(c.unload_vision("http://127.0.0.1:9", "m"))   # nicht erreichbar: kein Fehler

    def test_setting_rejects_cloud_model(self):
        from no0bz_production_studio.errors import StudioError
        from no0bz_production_studio.settings_store import SettingsStore
        with tempfile.TemporaryDirectory() as d:
            st = SettingsStore(Path(d) / "s.json")
            self.assertEqual(st.update({"qc_vision_model": "qwen3-vl:4b"})["qc_vision_model"], "qwen3-vl:4b")
            with self.assertRaises(StudioError):
                st.update({"qc_vision_model": "foo:cloud"})
