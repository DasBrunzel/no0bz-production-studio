"""Pose-Map-Schritt (pose.extract.1) und Pose-Workflow mit Klein-Base-9B."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import model_catalog as mc
from no0bz_production_studio.workflows import WorkflowRegistry


class TestPoseWorkflows(unittest.TestCase):
    def setUp(self):
        self.reg = WorkflowRegistry(ROOT / "workflows")

    def test_extract_wiring(self):
        s = self.reg.get("pose.extract.1")
        self.assertEqual((s.engine, s.n_refs), ("pose", 1))
        wf = s.render({"REF1": "foto.png", **s.defaults})
        self.assertEqual(wf["1"]["inputs"]["image"], "foto.png")
        n = wf["2"]
        self.assertEqual(n["class_type"], "DWPreprocessor")
        self.assertEqual(n["inputs"]["bbox_detector"], "yolox_l.torchscript.pt")   # TorchScript: kein onnxruntime noetig
        self.assertEqual(n["inputs"]["resolution"], 1024)
        self.assertEqual(sorted(s.models), ["dw-ll_ucoco_384_bs5.torchscript.pt", "yolox_l.torchscript.pt"])

    def test_base_workflow(self):
        b, d = self.reg.get("flux2_9b_base.pose_ref.2"), self.reg.get("flux2_9b.pose_ref.2")
        self.assertTrue(b.data["experimental"])
        self.assertIn("pose_map", b.data["needs"])
        self.assertIn("flux-2-klein-base-9b-Q8_0.gguf", b.models)
        self.assertNotIn("flux-2-klein-9b-Q8_0.gguf", b.models)
        wf = b.render({"PROMPT": "a woman", "SEED": 1, "WIDTH": 768, "HEIGHT": 1024, "REF1": "pose.png", "REF2": "ref.png", **b.defaults})
        self.assertEqual(wf["1"]["inputs"]["unet_name"], "flux-2-klein-base-9b-Q8_0.gguf")
        self.assertEqual(wf["4"]["inputs"]["text"], "apply pose from image 1 with reference from image 2. a woman")
        self.assertEqual(wf["21"]["inputs"]["steps"], 28)
        self.assertEqual(wf["24"]["inputs"]["cfg"], 4.0)
        self.assertEqual(wf["10"]["inputs"]["image"], "pose.png")
        self.assertEqual(wf["120"]["inputs"]["image"], "ref.png")
        self.assertEqual(wf["300"]["inputs"]["lora_name"], "refcontrol_klein9b_pose_v2.safetensors")
        self.assertEqual(self.reg.select("flux2_9b", "generate", 2).id, "flux2_9b.multiref.2")  # nie automatisch gewaehlt
        self.assertEqual(d.data["tested"], "2026-12-06")

    def test_catalog_entries_and_custom_node_paths(self):
        cat = {e["file"]: e for e in mc.load_catalog()}
        for f in ("flux-2-klein-base-9b-Q8_0.gguf", "yolox_l.torchscript.pt", "dw-ll_ucoco_384_bs5.torchscript.pt"):
            self.assertIn(f, cat)
            self.assertEqual(len(cat[f]["sha256"]), 64)
        self.assertIn("pose.extract.1", cat["yolox_l.torchscript.pt"]["workflows"])
        with tempfile.TemporaryDirectory() as t:
            comfy = Path(t)
            e = cat["yolox_l.torchscript.pt"]
            self.assertIsNone(mc.find_installed(comfy, e))
            p = comfy / "custom_nodes" / "comfyui_controlnet_aux" / "ckpts" / "hr16" / "yolox-onnx" / "yolox_l.torchscript.pt"
            p.parent.mkdir(parents=True)
            p.write_bytes(b"x")
            self.assertEqual(mc.find_installed(comfy, e), p)
            (comfy / "main.py").write_text("")
            self.assertEqual(mc.target_dir(comfy, e), p.parent)


if __name__ == "__main__":
    unittest.main()


class TestEmptyPoseMap(unittest.TestCase):
    def _img(self, d, name, draw):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (256, 256), (0, 0, 0))
        if draw:
            ImageDraw.Draw(im).line((20, 20, 200, 220), fill=(255, 80, 80), width=4)
        p = Path(d) / name
        im.save(p)
        return p

    def test_empty_and_skeleton(self):
        from no0bz_production_studio.engine import pose_map_is_empty
        with tempfile.TemporaryDirectory() as t:
            self.assertTrue(pose_map_is_empty(self._img(t, "leer.png", False)))
            self.assertFalse(pose_map_is_empty(self._img(t, "skelett.png", True)))
        self.assertFalse(pose_map_is_empty(Path("/gibt/es/nicht.png")))
        self.assertFalse(pose_map_is_empty(None))
