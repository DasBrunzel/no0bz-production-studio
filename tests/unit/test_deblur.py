"""LTX-Deblur: Groessenberechnung (ref_video.fit_clip) und Studio-Workflow ltx.deblur.1."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio.engine import Engine, GenerationRequest
from no0bz_production_studio.errors import StudioError, WorkflowError
from no0bz_production_studio.ref_video import fit_clip
from no0bz_production_studio.results import ResultStore
from no0bz_production_studio.workflows import WorkflowRegistry
from test_ingredients import FakeComfy


class TestFit(unittest.TestCase):
    def test_landscape_portrait_square(self):
        self.assertEqual(fit_clip(768, 448, 3.04, 24), {"VID_W": 768, "VID_H": 448, "FRAMES": 73})
        self.assertEqual(fit_clip(448, 768, 4.04, 24), {"VID_W": 448, "VID_H": 768, "FRAMES": 97})
        self.assertEqual(fit_clip(1536, 896, 2.0, 24)["VID_W"], 768)       # grosse Clips werden verkleinert
        w = fit_clip(1000, 1000, 2.0, 24)
        self.assertEqual((w["VID_W"], w["VID_H"]), (448, 448))             # Seiten durch 32 teilbar, in der Box
        self.assertTrue(all(v % 32 == 0 for v in (w["VID_W"], w["VID_H"])))

    def test_frames_8k_plus_1_and_cap(self):
        for secs in (1.1, 2.5, 3.3, 10.0):
            f = fit_clip(768, 448, secs, 24)["FRAMES"]
            self.assertEqual(f % 8, 1)
            self.assertLessEqual(f, 97)

    def test_errors(self):
        with self.assertRaises(StudioError):
            fit_clip(768, 448, 3.0, 48)          # 48-fps-Nachbearbeitung: falscher Takt
        with self.assertRaises(StudioError):
            fit_clip(768, 448, 0.5, 24)          # zu kurz


class TestWorkflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.reg = WorkflowRegistry(ROOT / "workflows")
        self.client = FakeComfy({n for s in self.reg.specs for n in s.nodes})
        self.client.upload_image = lambda p: "up_clip.mp4"
        self.eng = Engine(self.client, self.reg, ResultStore(self.d / "data"))

    def clip(self, size="320x192", secs=2, fps=24):
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg fehlt")
        p = self.d / "in.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate={fps}", "-t", str(secs),
                        "-pix_fmt", "yuv420p", str(p), "-y"], check=True)
        return str(p)

    def req(self, src, **kw):
        base = dict(scene="a woman, sharp focus", refs=[], workflow_id="ltx.deblur.1", engine="ltx", mode="generate", name="d", seed=3,
                    raw_prompt=True, source_video=src)
        base.update(kw)
        return GenerationRequest(**base)

    def test_manifest_and_template(self):
        s = self.reg.get("ltx.deblur.1")
        self.assertTrue(s.data["source_video"] and s.data["source_fit"] and s.data["free_before"])
        self.assertIn("ltx-2.3-22b-ic-lora-deblur-0.9.safetensors", s.models)
        wf = s.render({"PROMPT": "p", "SEED": 5, "VIDEO": "c.mp4", "VID_W": 448, "VID_H": 768, "FRAMES": 49})
        self.assertEqual(wf["9"]["inputs"]["file"], "c.mp4")
        self.assertEqual(wf["9c"]["inputs"]["length"], 49)
        self.assertEqual(wf["10"]["inputs"]["resize_type.width"], 448)
        self.assertEqual(wf["12"]["inputs"], {"width": 448, "height": 768, "length": 49, "batch_size": 1})
        self.assertEqual(wf["19"]["inputs"]["noise_seed"], 5)

    def test_size_taken_from_clip(self):
        out = self.eng.generate(self.req(self.clip("320x192", 2)))
        wf = self.client.sent[0]
        self.assertEqual((wf["12"]["inputs"]["width"], wf["12"]["inputs"]["height"], wf["12"]["inputs"]["length"]), (736, 448, 41))
        self.assertEqual(wf["9"]["inputs"]["file"], "up_clip.mp4")
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(meta["vars"]["FRAMES"], 41)
        self.assertIn("sha256", meta["source_video"])

    def test_needs_source_and_rejects_48fps(self):
        with self.assertRaises(WorkflowError):
            self.eng.generate(self.req(None))
        with self.assertRaises(StudioError):
            self.eng.generate(self.req(self.clip(fps=48)))
        self.assertEqual(self.client.sent, [])


if __name__ == "__main__":
    unittest.main()
