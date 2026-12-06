import json
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import loras  # noqa: E402
from no0bz_production_studio.errors import WorkflowError  # noqa: E402


def lora_dir():
    cfg = ROOT / "config" / "local.toml"
    if not cfg.is_file():
        return None
    d = tomllib.loads(cfg.read_text(encoding="utf-8")).get("comfyui", {}).get("install_dir")
    p = Path(d).expanduser() / "models" / "loras" if d else None
    return p if p and p.is_dir() else None


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.cat = loras.LoraCatalog.load(ROOT / "workflows")

    def test_loads_and_is_consistent(self):
        self.assertGreaterEqual(len(self.cat.entries), 30)
        self.assertGreaterEqual(self.cat.version, 1)
        for e in self.cat.entries.values():
            self.assertIn(e.base, loras.BASES, e.file)
            s = e.strength
            self.assertLessEqual(s["min"], s["default"], e.file)
            self.assertLessEqual(s["default"], s["max"], e.file)
            self.assertTrue(e.license, e.file)
            if e.sha256:
                self.assertRegex(e.sha256, r"^[0-9a-f]{64}$", e.file)
            if e.test_status == "getestet":
                self.assertTrue(e.test_date, e.file)
            if e.selectable:
                self.assertEqual(e.content, "neutral", e.file)
            for need in e.needs:
                self.assertFalse(e.selectable, e.file)  # Voraussetzungen fehlen -> nie frei waehlbar

    def test_new_entries(self):
        c = self.cat.get("dx8152_flux2_klein9b_consistency_v2.safetensors")
        self.assertEqual((c.test_status, c.base, c.commercial), ("getestet", "flux2_klein_9b", False))
        p = self.cat.get("refcontrol_klein9b_pose_v2.safetensors")
        self.assertEqual(p.trigger, "apply pose from image 1 with reference from image 2")
        self.assertIn("pose_map", p.needs)
        self.assertEqual(p.test_status, "ungetestet")
        a = self.cat.get("qie2511_anylight.safetensors")
        self.assertEqual((a.base, a.selectable), ("qwen_image_edit_2511", False))
        self.assertIn("blender_rendering", a.needs)

    def test_every_workflow_lora_is_catalogued(self):
        manifest = json.loads((ROOT / "workflows" / "manifest.json").read_text(encoding="utf-8"))
        used = set()
        for w in manifest["workflows"]:
            text = (ROOT / "workflows" / w["file"]).read_text(encoding="utf-8")
            used |= set(re.findall(r'"lora_name"\s*:\s*"([^"{}]+)"', text))
            used |= set((w.get("defaults") or {}).get("LORA", "") and [w["defaults"]["LORA"]])
        self.assertEqual(self.cat.unknown(used), [], "Workflow-LoRAs ohne Katalogeintrag")

    def test_catalog_against_folder(self):
        d = lora_dir()
        if d is None:
            self.skipTest("kein ComfyUI-LoRA-Ordner konfiguriert")
        res = loras.problems(self.cat, d)
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["base_mismatch"], [])
        self.assertEqual(res["no_hash"], [])

    def test_unknown_is_not_released(self):
        self.assertEqual(self.cat.unknown(["neu/irgendwas.safetensors", "PULPKHOR.safetensors"]), ["neu/irgendwas.safetensors"])
        with self.assertRaises(WorkflowError) as cm:
            self.cat.validate_selection("flux2_klein_9b", [{"file": "neu.safetensors", "strength": 1}])
        self.assertIn("nicht freigegeben", str(cm.exception))

    def test_missing_catalog_is_empty(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(loras.LoraCatalog.load(Path(td)).entries, {})

    def test_broken_catalog_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "lora_catalog.json").write_text(json.dumps({"loras": [{"file": "a.safetensors", "base": "gibt_es_nicht"}]}))
            with self.assertRaises(WorkflowError):
                loras.LoraCatalog.load(Path(td))


class TestSelection(unittest.TestCase):
    def setUp(self):
        self.cat = loras.LoraCatalog.load(ROOT / "workflows")
        self.K9 = "flux2_klein_9b"

    def v(self, picks, base=None, **kw):
        return self.cat.validate_selection(base or self.K9, picks, **kw)

    def test_ok_and_disabled_dropped(self):
        out, w = self.v([{"file": "PULPKHOR.safetensors", "strength": 0.8}, {"file": "dever_arcane_f2k_9b.safetensors", "strength": 1, "enabled": False}])
        self.assertEqual(out, [{"file": "PULPKHOR.safetensors", "strength": 0.8}])
        self.assertEqual(w, [])

    def test_wrong_base_and_range(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 1}])
        with self.assertRaises(WorkflowError):
            self.v([{"file": "PULPKHOR.safetensors", "strength": 2.5}])

    def test_max_three_and_duplicates(self):
        four = [{"file": f, "strength": 0.5} for f in ("PULPKHOR.safetensors", "dever_arcane_f2k_9b.safetensors",
                                                       "dever_devil_may_cry_f2k_9b.safetensors", "gmsspritesheet1.safetensors")]
        with self.assertRaises(WorkflowError):
            self.v(four)
        with self.assertRaises(WorkflowError):
            self.v(four[:1] * 2)

    def test_person_and_workflow_only_blocked(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "krea2/krea2_identity_edit_v2.safetensors", "strength": 1}], base="krea2")
        with self.assertRaises(WorkflowError) as cm:
            self.v([{"file": "refcontrol_klein9b_pose_v2.safetensors", "strength": 1}])
        self.assertIn("pose_map", str(cm.exception))
        with self.assertRaises(WorkflowError):
            self.v([{"file": "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", "strength": 1}], base="qwen_image_edit_2511")

    def test_commercial_flag(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "PULPKHOR.safetensors", "strength": 1}], commercial=True)
        out, _ = self.v([{"file": "limbicnation_pixel_art_klein4b.safetensors", "strength": 1}], base="flux2_klein_4b", commercial=True)
        self.assertEqual(len(out), 1)
        with self.assertRaises(WorkflowError):  # unbekannte Lizenz zaehlt als nicht kommerziell
            self.v([{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 1}], base="krea2", commercial=True)

    def test_available_files_checked(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "PULPKHOR.safetensors", "strength": 1}], available={"andere.safetensors"})
        self.v([{"file": "PULPKHOR.safetensors", "strength": 1}], available={"PULPKHOR.safetensors"})

    def test_warnings_untested_conflict_sum(self):
        _, w = self.v([{"file": "gmsspritesheet1.safetensors", "strength": 1.0}])
        self.assertTrue(any("ungetestet" in x for x in w))
        _, w = self.v([{"file": "PULPKHOR.safetensors", "strength": 1.2}, {"file": "dever_arcane_f2k_9b.safetensors", "strength": 1.2}])
        self.assertTrue(any("Summe" in x for x in w))
        _, w = self.cat.validate_selection("h3_image", [], fixed=[])  # leere Auswahl: nichts
        self.assertEqual(w, [])

    def test_snapshot(self):
        row = self.cat.snapshot("PULPKHOR.safetensors", 0.8, 2, "user")
        self.assertEqual((row["order"], row["source"], row["base"]), (2, "user", "flux2_klein_9b"))
        self.assertEqual(len(row["sha256"]), 64)
        unk = self.cat.snapshot("neu.safetensors", 1.0, 1, "workflow")
        self.assertIsNone(unk["sha256"])
        self.assertIn("nicht freigegeben", unk["license"])


if __name__ == "__main__":
    unittest.main()
