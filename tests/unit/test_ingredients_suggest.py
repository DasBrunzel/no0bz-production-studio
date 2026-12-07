"""Vorschlag der Ingredients-Bilder aus einer Charakterkarte (ingredients_sheet.suggest_*)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image

from no0bz_production_studio import ingredients_sheet as ing
from no0bz_production_studio.errors import WorkflowError


def state(approved=("sheet", "closeups")):
    steps = {s: {"status": "approved", "approved": f"{s}.png"} for s in approved}
    return {"photo": "", "steps": steps, "videos": [], "upscales": {}}


class TestSuggest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.f = Path(self.tmp.name) / "karte"
        self.f.mkdir()
        Image.new("RGB", (3072, 1536), (10, 20, 30)).save(self.f / "sheet.png")
        c = Image.new("RGB", (3072, 768))
        for i, col in enumerate([(200, 0, 0), (0, 200, 0), (0, 0, 200), (200, 200, 0)]):
            c.paste(Image.new("RGB", (768, 768), col), (i * 768, 0))
        c.save(self.f / "closeups.png")
        (self.f / "card.json").write_text(json.dumps({"age": "minor", "origin": "fictional"}), "utf-8")

    def test_parts_order_and_content(self):
        self.assertEqual([p["id"] for p in ing.suggest_parts(state())], ["closeups:0", "closeups:1", "sheet"])

    def test_only_approved(self):
        with self.assertRaises(WorkflowError):
            ing.suggest_parts(state(approved=("sheet",)))
        with self.assertRaises(WorkflowError):
            ing.suggest_parts({"photo": "", "steps": {"sheet": {"status": "done", "approved": None}}, "videos": [], "upscales": {}})

    def test_export_writes_new_files_and_keeps_originals(self):
        before = (self.f / "closeups.png").read_bytes()
        r = ing.suggest_export(self.f, state())
        d = self.f / r["folder"]
        self.assertEqual(r["folder"], "Export_Ingredients")
        self.assertEqual(len(r["files"]), 3)
        self.assertEqual(Image.open(d / r["files"][0]["file"]).getpixel((100, 100)), (200, 0, 0))   # frontal = Teil 0
        self.assertEqual(Image.open(d / r["files"][1]["file"]).getpixel((100, 100)), (0, 200, 0))   # Dreiviertel = Teil 1
        self.assertEqual(Image.open(d / r["files"][2]["file"]).size, (768, 1100))                   # Oberkoerper
        self.assertEqual(before, (self.f / "closeups.png").read_bytes())
        self.assertEqual(json.loads((d / "card.json").read_text("utf-8"))["age"], "minor")          # Alter/Herkunft gelten weiter
        self.assertEqual(ing.suggest_export(self.f, state())["folder"], "Export_Ingredients_2")      # nichts ueberschrieben

    def test_missing_file(self):
        (self.f / "sheet.png").unlink()
        with self.assertRaises(WorkflowError):
            ing.suggest_export(self.f, state())
        self.assertFalse((self.f / "Export_Ingredients").exists())


if __name__ == "__main__":
    unittest.main()
