"""Segment-Workflows 1.2.0: Qwen bearbeitet nur einen Ausschnitt um die SAM3-Maske.

Geprueft wird die Verdrahtung im gerenderten Workflow (ohne ComfyUI):
Maske auf dem Original, Ausschnitt per AusBoss Crop For Inpaint, Qwen nur auf dem
Ausschnitt, Zuruecksetzen per Stitch Inpaint in Originalgroesse.
"""
import unittest
from pathlib import Path

from no0bz_production_studio.workflows import WorkflowRegistry

ROOT = Path(__file__).resolve().parents[2]
CROP = "AUSBOSS_NODES_CropForInpaint"
STITCH = "AUSBOSS_NODES_StitchInpaint"
IDS = {
    "qwen.segment_clean.1": {"REF1": "a.png", "PROMPT": "p", "SEED": 1, "SEGMENT": "sign", "THRESHOLD": 0.5},
    "qwen.segment_swap": {"REF1": "a.png", "REF2": "b.png", "PROMPT": "p", "SEED": 1, "SEGMENT": "book"},
}


def _one(wf, cls):
    found = [nid for nid, n in wf.items() if n["class_type"] == cls]
    assert len(found) == 1, (cls, found)
    return found[0]


class SegmentCropTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = WorkflowRegistry(ROOT / "workflows")

    def render(self, wid):
        return self.reg.get(wid), self.reg.get(wid).render(IDS[wid])

    def test_version_and_nodes_match_file(self):
        for wid in IDS:
            spec, wf = self.render(wid)
            self.assertEqual(spec.version, "1.2.0")
            self.assertEqual(sorted(spec.nodes), sorted({n["class_type"] for n in wf.values()}))
            for gone in ("ImageCompositeMasked", "ImageScale", "GetImageSize", "ImageBlur"):
                self.assertNotIn(gone, spec.nodes, (wid, gone))

    def test_mask_from_original_and_crop_around_it(self):
        for wid in IDS:
            _, wf = self.render(wid)
            src = _one(wf, "LoadImage") if wid.endswith("clean.1") else next(
                nid for nid, n in wf.items() if n["class_type"] == "LoadImage" and n["inputs"]["image"] == "a.png")
            sam = _one(wf, "SAM3_Detect")
            self.assertEqual(wf[sam]["inputs"]["image"], [src, 0])
            grow = _one(wf, "GrowMask")
            self.assertEqual(wf[grow]["inputs"]["mask"], [sam, 0])
            crop = wf[_one(wf, CROP)]["inputs"]
            self.assertEqual(crop["image"], [src, 0])
            self.assertEqual(crop["mask"], [grow, 0])
            self.assertEqual(crop["target_megapixels"], 1.0)
            self.assertGreater(crop["context_factor"], 1.0)
            self.assertTrue(crop["keep_inside"])
            self.assertFalse(crop["invert_mask"])
            self.assertEqual(crop["output_multiple"] % 16, 0)

    def test_qwen_only_sees_crop(self):
        for wid in IDS:
            _, wf = self.render(wid)
            crop = _one(wf, CROP)
            enc = [n for n in wf.values() if n["class_type"] == "TextEncodeQwenImageEditPlus"]
            self.assertEqual(len(enc), 2)
            for n in enc:
                self.assertEqual(n["inputs"]["image1"], [crop, 0])
            self.assertEqual(wf[_one(wf, "VAEEncode")]["inputs"]["pixels"], [crop, 0])

    def test_stitch_back_into_original(self):
        for wid, vals in IDS.items():
            _, wf = self.render(wid)
            crop, stitch, dec = _one(wf, CROP), _one(wf, STITCH), _one(wf, "VAEDecode")
            st = wf[stitch]["inputs"]
            self.assertEqual(st["stitcher"], [crop, 2])
            self.assertEqual(st["inpainted"], [dec, 0])
            self.assertEqual(st["paste_onto"], "crop")
            self.assertFalse(st["follow_changes"])
            self.assertEqual(st["color_match"], 0.0)
            saves = {n["inputs"]["filename_prefix"]: n["inputs"]["images"]
                     for n in wf.values() if n["class_type"] == "SaveImage"}
            comp = [k for k in saves if k.endswith("_composite")]
            self.assertEqual(len(comp), 1)
            self.assertEqual(saves[comp[0]], [stitch, 0])
            # Maskenvorschau bleibt in Originalgroesse (aus GrowMask, nicht aus dem Ausschnitt)
            mask_save = [k for k in saves if k.endswith("_mask")][0]
            m2i = saves[mask_save][0]
            self.assertEqual(wf[m2i]["class_type"], "MaskToImage")
            self.assertEqual(wf[m2i]["inputs"]["mask"], [_one(wf, "GrowMask"), 0])

    def test_swap_reference_still_scaled_separately(self):
        _, wf = self.render("qwen.segment_swap")
        ref2 = next(nid for nid, n in wf.items() if n["class_type"] == "LoadImage" and n["inputs"]["image"] == "b.png")
        scaler = next(nid for nid, n in wf.items()
                      if n["class_type"] == "ImageScaleToTotalPixels" and n["inputs"]["image"] == [ref2, 0])
        for n in wf.values():
            if n["class_type"] == "TextEncodeQwenImageEditPlus":
                self.assertEqual(n["inputs"]["image2"], [scaler, 0])


if __name__ == "__main__":
    unittest.main()
