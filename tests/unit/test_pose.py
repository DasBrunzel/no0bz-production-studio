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


class FakeComfy:
    """Minimaler ComfyUI-Ersatz: pose.extract.1 (DWPreprocessor) liefert eine Pose-Map, der Pose-Workflow ein Bild."""
    def __init__(self, skeleton=True):
        self.skeleton, self.sent, self.uploads = skeleton, [], []

    def available_nodes(self):
        return set(self.all_nodes)

    def upload_image(self, path):
        self.uploads.append(Path(path).name)
        return f"up_{Path(path).name}"

    def queue(self, wf):
        self.sent.append(wf)
        return len(self.sent)

    def wait(self, pid, on_progress=None):
        return [{"filename": "o.png", "subfolder": "", "type": "output"}]

    def fetch_image(self, im):
        import io
        from PIL import Image, ImageDraw
        pose_step = any(n.get("class_type") == "DWPreprocessor" for n in self.sent[-1].values())
        img = Image.new("RGB", (64, 64), (0, 0, 0) if pose_step else (120, 90, 60))
        if pose_step and self.skeleton:
            ImageDraw.Draw(img).line((5, 5, 60, 60), fill=(255, 80, 80), width=3)
        b = io.BytesIO()
        img.save(b, "PNG")
        return b.getvalue()


class TestPoseChain(unittest.TestCase):
    def setUp(self):
        from no0bz_production_studio.engine import Engine
        from no0bz_production_studio.results import ResultStore
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.reg = WorkflowRegistry(ROOT / "workflows")
        self.store = ResultStore(Path(self.tmp.name) / "data")
        self.make = lambda skeleton=True: (FakeComfy(skeleton), Engine(self._client(skeleton), self.reg, self.store))
        for n in ("foto.png", "person.png"):
            (Path(self.tmp.name) / n).write_bytes(b"x")

    def _client(self, skeleton):
        c = FakeComfy(skeleton)
        c.all_nodes = {n for s in self.reg.specs for n in s.nodes}
        self.client = c
        return c

    def req(self, **kw):
        from no0bz_production_studio.engine import GenerationRequest
        from no0bz_production_studio.roles import Reference
        d = Path(self.tmp.name)
        base = dict(scene="a woman in a park", refs=[Reference(str(d / "person.png"), "character", "Person")],
                    workflow_id="flux2_9b.pose_ref.2", engine="flux2_9b", mode="pose", pose_source=str(d / "foto.png"),
                    name="chain", seed=5)
        base.update(kw)
        return GenerationRequest(**base)

    def test_chain_makes_pose_map_bild1(self):
        _, eng = self.make()
        out = eng.generate(self.req())
        c = self.client
        self.assertEqual(len(c.sent), 2)                                   # 1. pose.extract.1, 2. Pose-Workflow
        self.assertEqual(c.uploads[0], "foto.png")
        self.assertTrue(c.uploads[1].startswith("chain_posemap"))           # Bild 1 = erzeugte Pose-Map
        self.assertEqual(c.uploads[2], "person.png")                        # Bild 2 = Person
        pose = Path(out[0]["pose_map"])
        self.assertTrue(pose.is_file())                                     # Zwischenergebnis bleibt erhalten
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text(encoding="utf-8"))
        ch = meta["pose_chain"]
        self.assertEqual(ch["pose_map"]["workflow"], "pose.extract.1")
        self.assertTrue(ch["source"]["file"].endswith("foto.png"))
        self.assertEqual(len(ch["source"]["sha256"]), 64)
        self.assertEqual([r["name"] for r in meta["references"]], ["Pose-Map", "Person"])
        pmeta = json.loads(pose.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(pmeta["workflow"]["id"], "pose.extract.1")
        self.assertEqual(pmeta["status"], "unreviewed")

    def test_no_person_gives_clear_error_and_keeps_map(self):
        _, eng = self.make(skeleton=False)
        from no0bz_production_studio.errors import WorkflowError
        with self.assertRaises(WorkflowError) as cm:
            eng.generate(self.req())
        self.assertIn("keine Person erkannt", str(cm.exception))
        self.assertEqual(len(self.client.sent), 1)                          # Pose-Workflow lief nicht
        self.assertEqual(len(list((Path(self.tmp.name) / "data").rglob("*posemap*.png"))), 1)

    def test_rejects_pose_source_elsewhere_and_wrong_count(self):
        from no0bz_production_studio.errors import WorkflowError
        _, eng = self.make()
        with self.assertRaises(WorkflowError):
            eng.generate(self.req(workflow_id="flux2_9b.multiref.2", mode="generate"))
        with self.assertRaises(WorkflowError):
            eng.generate(self.req(refs=[]))                                 # nur 1 von 2 Referenzen
        self.assertEqual(self.client.sent, [])


class TestComfyVenvChoice(unittest.TestCase):
    def test_t214_venv_preferred(self):
        from no0bz_production_studio.comfy_process import ComfyProcess
        sub = ("Scripts", "python.exe") if __import__("os").name == "nt" else ("bin", "python")
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            d = root / "ComfyUI"
            d.mkdir()
            for name in ("venv", "venv-cu130-t214"):
                p = root.joinpath(name, *sub)
                p.parent.mkdir(parents=True)
                p.write_text("")
            self.assertEqual(ComfyProcess.venv_python(d), root / "venv-cu130-t214" / Path(*sub))
            (root / "venv-cu130-t214" / sub[0] / sub[1]).unlink()
            self.assertEqual(ComfyProcess.venv_python(d), root / "venv" / Path(*sub))
