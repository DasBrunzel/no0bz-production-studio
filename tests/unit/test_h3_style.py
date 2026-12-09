"""H3-Stil-Clip (`h3.style_transfer.1`): Aufbau, LoRA-Kette, Trigger, Katalogeintraege."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio import loras  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402

WID = "h3.style_transfer.1"
STYLE = "h3_style_transfer_DS_step1080.safetensors"
TURBO = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"


class StyleWorkflow(unittest.TestCase):
    def setUp(self):
        self.reg = WorkflowRegistry(ROOT / "workflows")
        self.spec = self.reg.get(WID)
        self.wf = self.spec.render({"PROMPT": "anime, flat colors.\nintegrated_multimodal_description: [Shot 1] a walk", "SEED": 7,
                                    "VID_W": 672, "VID_H": 384, "FRAMES": 73, "REF1": "stil.png"})

    def test_one_reference_and_variables(self):
        self.assertEqual(self.spec.n_refs, 1)
        self.assertEqual(self.wf["5"]["inputs"]["length"], 73)
        self.assertEqual(self.wf["5"]["inputs"]["width"], 672)
        self.assertEqual(self.wf["20"]["inputs"]["image"], "stil.png")
        self.assertEqual(self.spec.defaults["FRAMES"], 73)

    def test_trigger_is_fixed_in_the_prompt(self):
        text = self.wf["5"]["inputs"]["prompt"]
        self.assertTrue(text.startswith("Styl3_transf3r, Use <Picture 1> as the exact style reference. "))
        self.assertIn("integrated_multimodal_description: [Shot 1] a walk", text)

    def test_lora_chain_turbo_then_style_8_steps(self):
        self.assertEqual(self.wf["4"]["inputs"]["lora_name"], TURBO)
        self.assertEqual(self.wf["41"]["class_type"], "LoraLoaderModelOnly")
        self.assertEqual(self.wf["41"]["inputs"]["model"], ["4", 0])
        self.assertEqual(self.wf["41"]["inputs"]["lora_name"], STYLE)
        self.assertEqual(self.wf["41"]["inputs"]["strength_model"], 1.0)
        # Sampler und Guider arbeiten mit dem Modell hinter beiden LoRAs
        self.assertEqual(self.wf["8"]["inputs"]["model"], ["41", 0])
        self.assertEqual(self.wf["9"]["inputs"]["model"], ["41", 0])
        self.assertEqual(self.wf["8"]["inputs"]["steps"], 8)
        self.assertEqual(self.wf["7"]["inputs"]["sampler_name"], "er_sde")

    def test_links_resolve_and_outputs(self):
        for nid, node in self.wf.items():
            for v in node["inputs"].values():
                if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                    self.assertIn(v[0], self.wf, f"{nid} verweist auf fehlenden Knoten {v[0]}")
        self.assertEqual(self.wf["15"]["class_type"], "SaveVideo")
        self.assertEqual(self.wf["13"]["class_type"], "SaveImage")
        self.assertTrue(self.wf["15"]["inputs"]["filename_prefix"].startswith("studio/h3_style"))
        self.assertNotIn("LoadAudio", {n["class_type"] for n in self.wf.values()})   # keine Audio-Referenz

    def test_models_listed_and_catalogued(self):
        for n in self.wf.values():
            for k in ("unet_name", "vae_name", "lora_name", "clip_name"):
                if k in n["inputs"]:
                    self.assertIn(n["inputs"][k], self.spec.models)
        cat = json.loads((ROOT / "workflows/models_catalog.json").read_text("utf-8"))["models"]
        e = next(x for x in cat if x["file"] == STYLE)
        self.assertIn(WID, e["workflows"])
        self.assertEqual(e["size"], 155106568)
        self.assertEqual(len(e["sha256"]), 64)
        for m in self.spec.models:   # jedes benutzte Modell kennt den Workflow im Katalog
            self.assertIn(WID, next(x for x in cat if x["file"] == m)["workflows"], m)

    def test_lora_catalog_entry(self):
        e = loras.LoraCatalog.load(ROOT / "workflows").entries[loras.norm(STYLE)]
        self.assertEqual((e.base, e.type, e.trigger), ("h3_video", "style", "Styl3_transf3r"))
        self.assertFalse(e.selectable)           # nur im festen Workflow, nicht frei waehlbar
        self.assertEqual(e.test_status, "getestet")


if __name__ == "__main__":
    unittest.main()
