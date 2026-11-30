import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import trash  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


def png(p: Path, side_files=()):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (16, 16)).save(p)
    for sfx in side_files:
        p.with_name(p.stem + sfx).write_text("{}")


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 8 * 2**30}]}


class TrashTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data, self.ref = self.tmp / "data", self.tmp / "ref"
        for n in ("a_v01", "b_v01"):
            png(self.data / "p" / "2026-11-30" / f"{n}.png", (".json", ".review.json"))
        png(self.ref / "Jessy-Fraser" / "p1.png", (".json", ".info.json"))
        png(self.ref / "Jessy-Fraser" / "p2.png")
        (self.ref / "Jessy-Fraser" / "card.json").write_text(json.dumps({"role": "x"}))
        s = Settings(comfy_url="http://x", data_dir=self.data, workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))

    def test_trash_marked_results_with_companions_and_hidden_from_gallery(self):
        r = self.c.post("/api/results/trash", json={"paths": ["p/2026-11-30/a_v01.png"]}).json()
        self.assertEqual(r["trashed"], 1)
        t = self.data / "_papierkorb" / "p" / "2026-11-30"
        self.assertEqual(sorted(x.name for x in t.iterdir()), ["a_v01.json", "a_v01.png", "a_v01.review.json"])
        self.assertEqual([i["name"] for i in self.c.get("/api/results").json()], ["b_v01.png"])
        self.assertEqual(self.c.post("/api/results/trash", json={"paths": ["../x.png"]}).status_code, 400)
        self.assertEqual(self.c.post("/api/results/trash", json={"paths": []}).status_code, 400)

    def test_trash_marked_refs_unique_names(self):
        ids = [r["id"] for r in self.c.get("/api/refs").json() if r["file"] == "p1"]
        self.assertEqual(self.c.post("/api/refs/trash", json={"ids": ids}).json()["trashed"], 1)
        self.assertTrue((self.ref / "_papierkorb" / "Jessy-Fraser" / "p1.png").is_file())
        self.assertTrue((self.ref / "_papierkorb" / "Jessy-Fraser" / "p1.info.json").is_file())
        png(self.ref / "Jessy-Fraser" / "p1.png")  # gleicher Name nochmal -> nichts ueberschreiben
        ids = [r["id"] for r in self.c.get("/api/refs").json() if r["file"] == "p1"]
        self.c.post("/api/refs/trash", json={"ids": ids})
        self.assertTrue((self.ref / "_papierkorb" / "Jessy-Fraser" / "p1_02.png").is_file())
        self.assertFalse(any("_papierkorb" in r["id"] for r in self.c.get("/api/refs").json()))
        self.assertEqual(self.c.post("/api/refs/trash", json={"ids": ["9/x.png"]}).status_code, 404)

    def test_same_stem_different_extension_does_not_overwrite_sidecar(self):
        folder = self.ref / "Gemischt"
        png(folder / "a.png")
        (folder / "a.json").write_text('{"von": "png"}')
        Image.new("RGB", (8, 8)).save(folder / "a.jpg")
        # a.jpg teilt sich a.json mit a.png: erst das PNG in den Papierkorb, dann das JPG mit neuer Begleitdatei
        ids = {r["file"] + Path(r["id"]).suffix: r["id"] for r in self.c.get("/api/refs").json() if "Gemischt" in r["id"]}
        self.c.post("/api/refs/trash", json={"ids": [ids["a.png"]]})
        (folder / "a.json").write_text('{"von": "jpg"}')
        self.c.post("/api/refs/trash", json={"ids": [ids["a.jpg"]]})
        t = self.ref / "_papierkorb" / "Gemischt"
        contents = sorted(f.read_text() for f in t.glob("*.json"))
        self.assertEqual(contents, ['{"von": "jpg"}', '{"von": "png"}'])  # beide Sidecars erhalten
        self.assertEqual(len(list(t.glob("*.png"))) + len(list(t.glob("*.jpg"))), 2)

    def test_trash_whole_card(self):
        before = {c["key"] for c in self.c.get("/api/cards").json()}
        self.assertIn("0/Jessy-Fraser", before)
        r = self.c.post("/api/card-trash", json={"key": "0/Jessy-Fraser"}).json()
        self.assertEqual(r["trashed_files"], 5)  # 2 Bilder, p1.json, p1.info.json, card.json
        self.assertFalse((self.ref / "Jessy-Fraser").exists())
        moved = list((self.ref / "_papierkorb").glob("*-karte/Jessy-Fraser/card.json"))
        self.assertEqual(len(moved), 1)
        self.assertEqual({c["key"] for c in self.c.get("/api/cards").json()}, set())
        # gleichnamige Karte nochmal -> kein Ueberschreiben im Papierkorb
        png(self.ref / "Jessy-Fraser" / "neu.png")
        self.c.post("/api/card-trash", json={"key": "0/Jessy-Fraser"})
        self.assertEqual(len(list((self.ref / "_papierkorb").glob("*-karte/Jessy-Fraser*/*"))), 6)
        for bad in ("0/..", "0/a/b", "5/x", ""):
            self.assertEqual(self.c.post("/api/card-trash", json={"key": bad}).status_code, 400, bad)

    def test_purge_needs_exact_text_and_goes_to_trash(self):
        body = {"scopes": ["results"], "confirm_text": "alles loeschen"}
        self.assertEqual(self.c.post("/api/purge", json=body).status_code, 400)
        self.assertEqual(len(self.c.get("/api/results").json()), 2)
        prev = self.c.get("/api/purge/preview").json()
        self.assertEqual((prev["results"], prev["references"][0]["images"], prev["cards"]), (2, 2, 2))
        self.assertEqual(self.c.post("/api/purge", json={"scopes": ["nope"], "confirm_text": trash.CONFIRM_PURGE}).status_code, 400)
        r = self.c.post("/api/purge", json={"scopes": ["results", "references", "cards"], "confirm_text": trash.CONFIRM_PURGE}).json()
        self.assertEqual((r["results"], r["references"], r["cards"]), (2, 2, 1))  # info.json wanderte schon mit den Bildern
        self.assertEqual(self.c.get("/api/results").json(), [])
        self.assertEqual(self.c.get("/api/refs").json(), [])
        self.assertTrue(any((self.data / "_papierkorb").rglob("a_v01.png")))  # nichts ist weg, nur im Papierkorb
        self.assertTrue(any((self.ref / "_papierkorb").rglob("card.json")))

    def test_empty_trash_is_permanent_and_needs_text(self):
        self.c.post("/api/results/trash", json={"paths": ["p/2026-11-30/a_v01.png"]})
        info = self.c.get("/api/trash").json()
        self.assertEqual(info[0]["files"], 3)
        self.assertEqual(self.c.post("/api/trash/empty", json={"confirm_text": "ja"}).status_code, 400)
        self.assertTrue((self.data / "_papierkorb").is_dir())
        r = self.c.post("/api/trash/empty", json={"confirm_text": trash.CONFIRM_EMPTY}).json()
        self.assertEqual(r["deleted_files"], 3)
        self.assertFalse((self.data / "_papierkorb").exists())
        self.assertTrue((self.data / "p" / "2026-11-30" / "b_v01.png").is_file())  # Rest bleibt

    def test_purge_refuses_overlapping_dirs(self):
        s = Settings(comfy_url="http://x", data_dir=self.tmp, workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")  # data_dir enthaelt die Referenzordner
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st2.json")))
        r = c.post("/api/purge", json={"scopes": ["results"], "confirm_text": trash.CONFIRM_PURGE})
        self.assertEqual(r.status_code, 400)
        self.assertIn("ueberlappen", r.json()["detail"])


if __name__ == "__main__":
    unittest.main()
