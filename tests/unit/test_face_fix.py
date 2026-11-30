import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import face_fix as ff  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


class GeometryTests(unittest.TestCase):
    def test_crop_box_is_square_inside_image(self):
        b = ff.crop_box((1280, 720), (369, 97, 535, 320))
        self.assertEqual(b[2] - b[0], b[3] - b[1])
        self.assertTrue(0 <= b[0] and b[2] <= 1280 and 0 <= b[1] and b[3] <= 720)
        self.assertTrue(b[0] <= 369 and b[2] >= 535 and b[1] <= 97 and b[3] >= 320)
        # Gesicht am Rand: Ausschnitt wird an den Rand geschoben, nicht aus dem Bild
        e = ff.crop_box((400, 300), (0, 0, 80, 100))
        self.assertEqual((e[0], e[1]), (0, 0))
        self.assertLessEqual(e[2], 400)
        # kleines Bild: Seite wird begrenzt
        self.assertLessEqual(ff.crop_box((200, 100), (50, 20, 90, 70))[2] - ff.crop_box((200, 100), (50, 20, 90, 70))[0], 100)

    def test_blend_changes_only_inside_crop_and_keeps_original(self):
        from PIL import ImageChops
        orig = Image.new("RGB", (400, 300), (100, 100, 100))
        fixed = Image.new("RGB", (300, 300), (200, 50, 50))
        for x in range(150, 300):  # Struktur im korrigierten Bild (sonst gleicht die Farbanpassung alles an das graue Original an)
            for y in range(300):
                fixed.putpixel((x, y), (50, 50, 200))
        box = (100, 50, 300, 250)
        out = ff.blend_back(orig, fixed, box, (170, 110, 230, 190))
        self.assertEqual(out.size, orig.size)
        diff = ImageChops.difference(out, orig).getbbox()
        self.assertIsNotNone(diff)                                       # im Gesichtsbereich hat sich etwas geaendert
        self.assertTrue(box[0] <= diff[0] and diff[2] <= box[2] and box[1] <= diff[1] and diff[3] <= box[3])  # nur im Ausschnitt
        self.assertEqual(out.getpixel((10, 10)), (100, 100, 100))
        self.assertEqual(out.getpixel((105, 55)), (100, 100, 100))      # Ausschnittsrand bleibt Original
        self.assertEqual(orig.getpixel((200, 150)), (100, 100, 100))    # Original-Objekt wurde nicht veraendert

    def test_prompts_do_not_name_beard_or_glasses(self):
        for t in ff.PROMPTS.values():
            for word in ("beard", "glasses", "tattoo"):
                self.assertNotIn(word, t.lower())


class ApiGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "ref" / "X").mkdir(parents=True)
        Image.new("RGB", (32, 32)).save(self.tmp / "ref" / "X" / "a.png")
        img = self.tmp / "d" / "p" / "2026-11-30" / "s_v01.png"
        img.parent.mkdir(parents=True)
        Image.new("RGB", (64, 64)).save(img)
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.tmp / "ref"], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(s, client=type("C", (), {"status": lambda self: {"system": {"comfyui_version": "x"}, "devices": []}})(),
                                       settings_store=SettingsStore(self.tmp / "st.json"), cache_dir=self.tmp / "cache"))

    def test_validation(self):
        base = {"path": "p/2026-11-30/s_v01.png", "index": 0, "key": "0/X"}
        self.assertEqual(self.c.post("/api/faces/fix", json={**base, "engine": "qwen"}).status_code, 400)  # Qwen bewusst nicht erlaubt
        self.assertEqual(self.c.post("/api/faces/fix", json={**base, "path": "../x.png"}).status_code, 400)
        self.assertEqual(self.c.post("/api/faces/fix", json={**base, "key": "9/Y"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
