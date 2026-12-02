"""Ref2Video-HD-Workflows (H3 Ref2VA + LTX-2.3-Upscaler): Aufbau, Verknuepfungen, Platzhalter."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402


class HdWorkflows(unittest.TestCase):
    def setUp(self):
        self.reg = WorkflowRegistry(ROOT / "workflows")

    def render(self, n):
        spec = self.reg.get(f"h3.ref2video_hd.{n}")
        vals = {"PROMPT": 'a "test"', "SEED": 5, "VID_W": 640, "VID_H": 352, "FRAMES": 56}
        vals.update({f"REF{i}": f"r{i}.png" for i in range(1, n + 1)})
        return spec, spec.render(vals)

    def test_all_sizes_render_and_links_resolve(self):
        for n in range(2, 6):
            spec, wf = self.render(n)
            self.assertEqual(spec.n_refs, n)
            for nid, node in wf.items():
                for v in node["inputs"].values():
                    if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                        self.assertIn(v[0], wf, f"{nid} verweist auf fehlenden Knoten {v[0]}")
            self.assertEqual(wf["5"]["inputs"]["length"], 56)
            self.assertIn('a "test"', wf["50"]["inputs"]["text"])

    def test_chain_and_outputs(self):
        _, wf = self.render(3)
        ct = {n["class_type"] for n in wf.values()}
        self.assertTrue({"MiniMaxH3ReferenceToVideo", "LTXVLatentUpsampler", "LTXVAddGuide", "VAEDecodeAudio", "SaveVideo", "SaveImage"} <= ct)
        self.assertEqual(wf["64"]["inputs"]["audio"], ["31", 0])  # Ton des H3-Schritts bleibt unveraendert
        self.assertEqual(wf["15"]["class_type"], "SaveVideo")
        self.assertEqual(wf["13"]["class_type"], "SaveImage")

    def test_full_variant_adds_rife_and_vsr(self):
        spec = self.reg.get("h3.ref2video_full.2")
        wf = spec.render({"PROMPT": "x", "SEED": 1, "VID_W": 640, "VID_H": 352, "FRAMES": 22, "REF1": "a.png", "REF2": "b.png"})
        self.assertEqual(wf["70"]["class_type"], "RIFE VFI")
        self.assertEqual(wf["71"]["inputs"]["images"], ["70", 0])
        self.assertEqual(wf["64"]["inputs"]["images"], ["71", 0])
        self.assertEqual(wf["64"]["inputs"]["fps"], 48)
        self.assertIn("rife49.pth", spec.models)

    def test_models_listed_in_manifest(self):
        spec, wf = self.render(2)
        for n in wf.values():
            for k in ("unet_name", "vae_name", "lora_name", "clip_name", "clip_name1", "clip_name2", "model_name"):
                if k in n["inputs"]:
                    self.assertIn(n["inputs"][k], spec.models)


class AudioWorkflows(unittest.TestCase):
    def test_audio_variants_render_and_wire_ref_audio(self):
        reg = WorkflowRegistry(ROOT / "workflows")
        for fam in ("hd", "full"):
            for n in range(2, 6):
                spec = reg.get(f"h3.ref2video_{fam}_a.{n}")
                self.assertTrue(spec.data["audio"])
                vals = {"PROMPT": "x", "SEED": 1, "VID_W": 640, "VID_H": 352, "FRAMES": 56, "AUDIO": "m.wav", "AUDIO_SECS": 2.33,
                        **{f"REF{i}": "a.png" for i in range(1, n + 1)}}
                wf = spec.render(vals)
                self.assertEqual(wf["32"]["inputs"]["audio"], "m.wav")
                self.assertEqual(wf["33"]["inputs"]["duration"], 2.33)
                self.assertEqual(wf["5"]["inputs"]["ref_audios.ref_audio_0"], ["33", 0])

    def test_base_workflows_have_no_ltx_and_optional_audio(self):
        reg = WorkflowRegistry(ROOT / "workflows")
        for n in range(1, 10):
            spec = reg.get(f"h3.ref2video_base_a.{n}")
            self.assertEqual(spec.data["audio"], "optional")
            self.assertEqual(spec.data["video_refs"]["max"], 3)
            vals = {"PROMPT": "x", "SEED": 1, "VID_W": 640, "VID_H": 352, "FRAMES": 362, "AUDIO": "-", "AUDIO_SECS": 15.08, **{f"REF{i}": "a.png" for i in range(1, n + 1)}}
            wf = spec.render(vals)
            ct = {v["class_type"] for v in wf.values()}
            self.assertNotIn("LTXVLatentUpsampler", ct)
            self.assertEqual(wf["14"]["inputs"]["audio"], ["31", 0])
            self.assertEqual(wf["15"]["class_type"], "SaveVideo")

    def test_post_workflow_and_source_video_rules(self):
        reg = WorkflowRegistry(ROOT / "workflows")
        spec = reg.get("video.post_full.1")
        self.assertTrue(spec.data["source_video"] and spec.data["free_before"])
        wf = spec.render({"VIDEO": "clip.mp4"})
        self.assertEqual(wf["1"]["inputs"]["file"], "clip.mp4")
        self.assertEqual(wf["7"]["inputs"]["fps"], 48)
        self.assertEqual(wf["7"]["inputs"]["audio"], ["2", 1])  # Ton des Quellclips bleibt
        self.assertEqual(wf["4"]["inputs"]["images"], ["3", 0])  # erst RIFE, dann VSR

    def test_engine_audio_rules(self):
        import tempfile
        from no0bz_production_studio.engine import check_audio
        from no0bz_production_studio.errors import WorkflowError
        with tempfile.TemporaryDirectory() as d:
            ok = Path(d) / "a.wav"
            ok.write_bytes(b"RIFF")
            check_audio(ok)
            bad = Path(d) / "a.exe"
            bad.write_bytes(b"x")
            with self.assertRaises(WorkflowError):
                check_audio(bad)
            with self.assertRaises(WorkflowError):
                check_audio(Path(d) / "fehlt.wav")


if __name__ == "__main__":
    unittest.main()
