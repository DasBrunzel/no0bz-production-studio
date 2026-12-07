"""LTX-Ingredients: Referenzbogen (ingredients_sheet) und Studio-Workflow ltx.ingredients.N."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image

from no0bz_production_studio import ingredients_sheet as ing
from no0bz_production_studio.engine import Engine, GenerationRequest
from no0bz_production_studio.errors import WorkflowError
from no0bz_production_studio.results import ResultStore
from no0bz_production_studio.roles import Reference
from no0bz_production_studio.workflows import WorkflowRegistry


def make_png(path, size, color):
    Image.new("RGB", size, color).save(path, "PNG")


class TestSheet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.p = [str(d / f"{i}.png") for i in range(4)]
        for i, (s, c) in enumerate([((768, 768), (200, 30, 30)), ((768, 768), (30, 200, 30)), ((768, 1536), (30, 30, 200)), ((900, 600), (200, 200, 30))]):
            make_png(self.p[i], s, c)

    def test_sizes_match_clip_aspect(self):
        for orient, (w, h) in ing.SHEET_SIZES.items():
            cw, ch = ing.CLIP_SIZES[orient]
            self.assertAlmostEqual(w / h, cw / ch, delta=0.03)

    def test_build_all_counts_and_orientations(self):
        for n in (2, 3, 4):
            for orient in ("landscape", "portrait"):
                im = ing.build(self.p[:n], orient)
                self.assertEqual(im.size, ing.SHEET_SIZES[orient])

    def test_images_not_distorted_or_cropped(self):
        im = ing.build(self.p[:2], "landscape")  # zwei Quadrate nebeneinander: je 864x1008 Feld -> 864x864 Bild
        self.assertEqual(im.getpixel((432, 504)), (200, 30, 30))
        self.assertEqual(im.getpixel((1296, 504)), (30, 200, 30))
        self.assertEqual(im.getpixel((432, 5)), im.getpixel((5, 5)))  # oben im Feld nur Hintergrund (Bild nicht gestreckt)

    def test_originals_unchanged(self):
        before = [Path(x).read_bytes() for x in self.p]
        ing.build(self.p, "portrait")
        self.assertEqual(before, [Path(x).read_bytes() for x in self.p])

    def test_errors(self):
        with self.assertRaises(WorkflowError):
            ing.build(self.p[:1])
        with self.assertRaises(WorkflowError):
            ing.build(self.p + self.p)
        with self.assertRaises(WorkflowError):
            ing.build(self.p[:2], "diagonal")
        with self.assertRaises(WorkflowError):
            ing.build([self.p[0], str(Path(self.tmp.name) / "fehlt.png")])

    def test_prompt_format(self):
        t = ing.compose_prompt(2, "landscape", "a woman with long blonde hair", "she walks")
        self.assertTrue(t.startswith("### Reference Sheet Description\n"))
        self.assertIn("two panels side by side", t)
        self.assertIn("a woman with long blonde hair", t)
        self.assertTrue(t.endswith("### Target Description\nshe walks"))
        self.assertIn("2x2 grid", ing.compose_prompt(4, "portrait", "", "x"))
        self.assertIn("stacked", ing.compose_prompt(2, "portrait", "", "x"))
        with self.assertRaises(WorkflowError):
            ing.compose_prompt(2, "landscape", "x", "  ")

    def test_orientation(self):
        self.assertEqual(ing.orientation(768, 448), "landscape")
        self.assertEqual(ing.orientation(448, 768), "portrait")


class FakeComfy:
    def __init__(self, nodes):
        self.nodes, self.sent, self.uploads = nodes, [], []

    def available_nodes(self):
        return set(self.nodes)

    def upload_image(self, path):
        with Image.open(path) as im:
            self.uploads.append(im.size)
        return "up_sheet.png"

    def queue(self, wf):
        self.sent.append(wf)
        return 1

    def wait(self, pid, on_progress=None):
        return [{"filename": "o_still.png", "subfolder": "", "type": "output"}, {"filename": "o.mp4", "subfolder": "", "type": "output"}]

    def fetch_image(self, im):
        if im["filename"].endswith(".mp4"):
            return b"video"
        b = io.BytesIO()
        Image.new("RGB", (64, 64), (1, 2, 3)).save(b, "PNG")
        return b.getvalue()


class TestWorkflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        for i in (1, 2, 3):
            make_png(self.d / f"r{i}.png", (768, 768), (50 * i, 20, 20))
        self.reg = WorkflowRegistry(ROOT / "workflows")
        self.client = FakeComfy({n for s in self.reg.specs for n in s.nodes})
        self.eng = Engine(self.client, self.reg, ResultStore(self.d / "data"))

    def req(self, n=2, **kw):
        base = dict(scene="she looks into the camera", refs=[Reference(str(self.d / f"r{i}.png"), "character", f"R{i}") for i in range(1, n + 1)],
                    workflow_id=f"ltx.ingredients.{n}", engine="ltx", mode="generate", name="clip", seed=7, raw_prompt=True,
                    vars={"CHARACTER": "a woman with long blonde hair", "VID_W": 768, "VID_H": 448, "FRAMES": 73})
        base.update(kw)
        return GenerationRequest(**base)

    def test_manifest_entries(self):
        for n in (2, 3, 4):
            s = self.reg.get(f"ltx.ingredients.{n}")
            self.assertEqual((s.engine, s.n_refs, s.data["sheet"]), ("ltx", n, True))
            self.assertIn("ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors", s.models)
            self.assertIn("LTXAddVideoICLoRAGuide", s.nodes)

    def test_template_wiring(self):
        s = self.reg.get("ltx.ingredients.2")
        wf = s.render({"PROMPT": 'a "q"', "SEED": 5, "REF1": "sheet.png", "VID_W": 448, "VID_H": 768, "FRAMES": 97})
        self.assertEqual(wf["9"]["inputs"]["image"], "sheet.png")
        self.assertEqual(wf["12"]["inputs"], {"width": 448, "height": 768, "length": 97, "batch_size": 1})
        self.assertEqual(wf["11"]["inputs"]["amount"], 97)
        self.assertEqual(wf["19"]["inputs"]["noise_seed"], 5)
        self.assertEqual(wf["5"]["inputs"]["lora_name"], "ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors")

    def test_generate_builds_sheet_and_keeps_it(self):
        out = self.eng.generate(self.req(3))
        c = self.client
        self.assertEqual(c.uploads, [ing.SHEET_SIZES["landscape"]])          # nur der Bogen wird hochgeladen
        wf = c.sent[0]
        self.assertEqual(wf["9"]["inputs"]["image"], "up_sheet.png")
        self.assertEqual(wf["12"]["inputs"]["length"], 73)
        self.assertIn("### Reference Sheet Description", wf["6"]["inputs"]["text"])
        self.assertIn("a woman with long blonde hair", wf["6"]["inputs"]["text"])
        path = Path(out[0]["path"])
        sheet = path.parent / "_sheets" / (path.stem + ".png")
        self.assertTrue(sheet.is_file())
        with Image.open(sheet) as im:
            self.assertEqual(im.size, ing.SHEET_SIZES["landscape"])
        self.assertTrue(path.with_suffix(".mp4").is_file())
        meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(meta["ingredients_sheet"]["panels"], 3)
        self.assertEqual(len(meta["references"]), 3)                          # die Originale stehen im Protokoll

    def test_portrait(self):
        self.eng.generate(self.req(2, vars={"CHARACTER": "x", "VID_W": 448, "VID_H": 768, "FRAMES": 49}))
        self.assertEqual(self.client.uploads, [ing.SHEET_SIZES["portrait"]])
        self.assertIn("stacked", self.client.sent[0]["6"]["inputs"]["text"])

    def test_bad_size_and_frames(self):
        with self.assertRaises(WorkflowError):
            self.eng.generate(self.req(2, vars={"VID_W": 640, "VID_H": 352, "FRAMES": 73}))
        with self.assertRaises(WorkflowError):
            self.eng.generate(self.req(2, vars={"VID_W": 768, "VID_H": 448, "FRAMES": 100}))
        self.assertEqual(self.client.sent, [])

    def test_wrong_ref_count(self):
        with self.assertRaises(WorkflowError):
            self.eng.generate(self.req(2, refs=self.req(3).refs))


if __name__ == "__main__":
    unittest.main()
