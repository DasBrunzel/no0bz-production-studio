"""Charakter-Editor Stufe 2: Entwurf, Runden, Waehlen, Fixieren (Karte erfundene Figur, Alter ab 18), Inhaltsregeln."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import character_draft as cd  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.results import ResultStore  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 8 * 2**30}]}


def png_bytes():
    b = io.BytesIO()
    Image.new("RGB", (32, 32), "grey").save(b, "PNG")
    return b.getvalue()


class DraftLogicTests(unittest.TestCase):
    def test_age_and_name(self):
        self.assertEqual(cd.check_age("18"), 18)
        for bad in (17, "9", "abc", 121, None):
            with self.assertRaises(StudioError, msg=str(bad)):
                cd.check_age(bad)
        with self.assertRaises(StudioError):
            cd.clean_name("")
        with self.assertRaises(StudioError):
            cd.clean_name("a/b")

    def test_texts_are_checked(self):
        for bad in ("a school girl", "naked", "in a bikini", "x {y}", "x" * 201, "a teenage boy", "sexy"):
            with self.assertRaises(StudioError, msg=bad):
                cd.clean_text(bad, "t")
        self.assertEqual(cd.clean_text("  short grey hair, ", "t"), "short grey hair")

    def test_prompt(self):
        d = cd.new_draft("Max Muster", 34, "man", {"hair": "short grey hair", "tattoos": "a tribal tattoo on the scalp"}, 1.5)
        self.assertIn("an adult man, about 34 years old, short grey hair, a tribal tattoo on the scalp", d["prompt"])
        self.assertIn("full-body", d["prompt"])
        self.assertEqual(d["strength"], 1.5)
        with self.assertRaises(StudioError):
            cd.new_draft("A", 30, "child", {}, 0)
        with self.assertRaises(StudioError):
            cd.new_draft("A", 30, "man", {}, 9)


class YouthLogicTests(unittest.TestCase):
    def test_age_range(self):
        self.assertEqual(cd.check_age("4", True), 4)
        self.assertEqual(cd.check_age(17, True), 17)
        for bad in (3, 18, 40, "x", None):
            with self.assertRaises(StudioError, msg=str(bad)):
                cd.check_age(bad, True)

    def test_texts_are_strict(self):
        for bad in ("in a bikini", "naked", "shirtless", "bare legs", "tight crop top", "photorealistic", "a real photo", "sexy", "lying in bed",
                    "pajamas", "x" * 101, "x {y}", "Badeanzug", "barfuss"):
            with self.assertRaises(StudioError, msg=bad):
                cd.clean_text(bad, "t", True)
        self.assertEqual(cd.clean_text("red raincoat, yellow boots", "t", True), "red raincoat, yellow boots")

    def test_prompt_is_illustration_and_dressed(self):
        d = cd.new_draft("Lena", 9, "girl", {"hair": "two brown braids", "outfit": "green dress, white sneakers"}, 3.0, "youth")
        self.assertIn("watercolor children's picture-book illustration", d["prompt"])
        self.assertIn("a girl, about 9 years old, two brown braids, green dress, white sneakers", d["prompt"])
        self.assertIn("fully dressed in everyday clothes", d["prompt"])
        self.assertEqual(d["strength"], 0.0)  # kein Koerper-Regler
        self.assertNotIn("makeup", d["fields"])
        for bad in (("Lena", 18, "girl"), ("Lena", 9, "woman"), ("Lena", 9, "man")):
            with self.assertRaises(StudioError):
                cd.new_draft(bad[0], bad[1], bad[2], {}, 0, "youth")
        with self.assertRaises(StudioError):
            cd.new_draft("Lena", 9, "girl", {"outfit": "swimsuit"}, 0, "youth")
        with self.assertRaises(StudioError):
            cd.new_draft("Max", 30, "man", {}, 0, "nix")

    def test_photo_style_keeps_all_limits(self):
        d = cd.new_draft("Ben", 8, "boy", {"hair": "short brown hair", "outfit": "blue jacket, jeans"}, 0, "youth", "photo")
        self.assertEqual((d["style"], d["mode"]), ("photo", "youth"))
        self.assertIn("wholesome documentary-style photograph of a boy, about 8 years old, short brown hair, blue jacket, jeans", d["prompt"])
        self.assertIn("fully dressed in everyday clothes", d["prompt"])
        for bad in ("photorealistic", "a real photo", "bare chest", "swimsuit", "tight"):  # Benutzertexte bleiben streng, auch im Foto-Stil
            with self.assertRaises(StudioError, msg=bad):
                cd.new_draft("Ben", 8, "boy", {"outfit": bad}, 0, "youth", "photo")
        with self.assertRaises(StudioError):
            cd.new_draft("Ben", 8, "boy", {}, 0, "youth", "nix")
        with self.assertRaises(StudioError):
            cd.new_draft("Ben", 20, "boy", {}, 0, "youth", "photo")

    def test_more_prompt_per_mode_and_style(self):
        self.assertEqual(cd.more_prompt({"mode": "adult"}), cd.MORE_PROMPT)
        self.assertIn("photograph of this same child", cd.more_prompt({"mode": "youth", "style": "photo"}))
        self.assertIn("fully dressed", cd.more_prompt({"mode": "youth", "style": "photo"}))
        self.assertIn("watercolor", cd.more_prompt({"mode": "youth", "style": "illustration"}))

    def test_adult_mode_unchanged(self):
        with self.assertRaises(StudioError):
            cd.new_draft("A", 12, "man", {}, 0)  # Erwachsenen-Modus bleibt ab 18
        self.assertEqual(cd.new_draft("A", 30, "man", {}, 0)["mode"], "adult")


class DraftApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ref = self.tmp / "ref"
        self.ref.mkdir()
        self.s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(self.s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        self.c.post("/api/queue/pause", json={"paused": True})

    def create(self, **kw):
        body = {"name": "Max Muster", "age": 34, "kind": "man", "fields": {"hair": "short grey hair"}, "strength": 0}
        body.update(kw)
        return self.c.post("/api/character/draft", json=body)

    def fake_round(self, d, n_images=4):
        """Ergebnisse einer Runde anlegen (wie nach dem Auftragsabschluss)."""
        paths = []
        dd = cd.load(self.s.data_dir, d["id"])
        for i in range(n_images):
            p = ResultStore(self.s.data_dir).save("charakter_entwurf_x", f"runde{dd['rounds'][-1]['n']}", png_bytes(), {"seed": i, "references": []})
            paths.append(p.relative_to(self.s.data_dir).as_posix())
        dd["rounds"][-1].update(status="review", results=paths)
        cd.save(self.s.data_dir, dd)
        return paths

    def test_more_of_this(self):
        d = self.create().json()
        self.c.post("/api/character/draft/round", params={"id": d["id"]})
        paths = self.fake_round(d)
        self.assertEqual(self.c.post("/api/character/draft/more", params={"id": d["id"], "path": "fremd/x.png"}).status_code, 400)
        r = self.c.post("/api/character/draft/more", params={"id": d["id"], "path": paths[1]})
        self.assertEqual(r.status_code, 200, r.text)
        rnd = r.json()["rounds"][-1]
        self.assertEqual((rnd["n"], rnd["source"], rnd["status"]), (2, paths[1], "running"))
        self.assertEqual(self.c.post("/api/character/draft/more", params={"id": d["id"], "path": paths[1]}).status_code, 400)  # laeuft schon

    def test_youth_draft_round_uses_youth_workflow_and_blocks_more(self):
        body = {"name": "Lena", "age": 9, "kind": "girl", "fields": {"hair": "two brown braids"}, "strength": 5, "mode": "youth"}
        r = self.c.post("/api/character/draft", json=body)
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual((d["mode"], d["types"], d["age_range"], d["strength"]), ("youth", ["boy", "girl", "child"], [4, 17], 0.0))
        self.assertEqual([f["id"] for f in d["fields_def"]], ["face", "hair", "skin", "outfit", "extra"])
        self.assertEqual(self.c.post("/api/character/draft", json={**body, "age": 18}).status_code, 400)
        self.assertEqual(self.c.post("/api/character/draft", json={**body, "fields": {"outfit": "bikini"}}).status_code, 400)
        r = self.c.post("/api/character/draft/round", params={"id": d["id"]})
        self.assertEqual(r.status_code, 200, r.text)
        paths = self.fake_round(d)
        r = self.c.post("/api/character/draft/more", params={"id": d["id"], "path": paths[0]})  # Jugend: erlaubt, mit kindgerechter Anweisung
        self.assertEqual(r.status_code, 200, r.text)
        rnd = r.json()["rounds"][-1]
        self.assertIn("same child", rnd["prompt"])
        self.assertIn("watercolor picture-book illustration style", rnd["prompt"])
        q = self.c.get("/api/queue").json()["queued"][-1]["summary"]
        self.assertEqual((q["module"], q["workflow"]), ("character_youth", "krea2.identity_edit.2"))
        dd = cd.load(self.s.data_dir, d["id"])
        dd["rounds"][-1].update(status="failed")
        cd.save(self.s.data_dir, dd)
        self.c.post("/api/character/draft/pick", json={"id": d["id"], "path": paths[0]})
        r = self.c.post("/api/character/draft/fix", params={"id": d["id"]})
        self.assertEqual(r.status_code, 200, r.text)
        card = json.loads((self.ref / "Lena" / "card.json").read_text("utf-8")) if (self.ref / "Lena").is_dir() else None
        self.assertIsNotNone(card)
        self.assertEqual((card["origin"], card["age"]), ("fictional", "9"))

    def test_create_validates(self):
        self.assertEqual(self.create().status_code, 200)
        self.assertEqual(self.create(age=17).status_code, 400)
        self.assertEqual(self.create(kind="child").status_code, 400)
        self.assertEqual(self.create(fields={"outfit": "bikini"}).status_code, 400)
        self.assertEqual(self.create(strength=8).status_code, 400)
        self.assertEqual(self.create(name="").status_code, 400)

    def test_round_start_and_block_second(self):
        d = self.create().json()
        r = self.c.post("/api/character/draft/round", params={"id": d["id"]})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["rounds"][0]["status"], "running")
        q = self.c.get("/api/queue").json()["queued"][0]["summary"]
        self.assertEqual((q["draft"], q["count"]), ({"id": d["id"], "round": 1}, 4))
        self.assertEqual(self.c.post("/api/character/draft/round", params={"id": d["id"]}).status_code, 400)

    def test_unknown_job_is_failed(self):
        d = self.create().json()
        self.c.post("/api/character/draft/round", params={"id": d["id"]})
        dd = cd.load(self.s.data_dir, d["id"])
        dd["rounds"][0]["job"] = "weg"
        cd.save(self.s.data_dir, dd)
        r = self.c.get("/api/character/draft", params={"id": d["id"]}).json()
        self.assertEqual(r["rounds"][0]["status"], "failed")

    def test_pick_fix_creates_card_and_blocks_edits(self):
        d = self.create().json()
        self.c.post("/api/character/draft/round", params={"id": d["id"]})
        paths = self.fake_round(d)
        self.assertEqual(self.c.post("/api/character/draft/fix", params={"id": d["id"]}).status_code, 400)  # nichts gewaehlt
        self.assertEqual(self.c.post("/api/character/draft/pick", json={"id": d["id"], "path": "fremd/bild.png"}).status_code, 400)
        r = self.c.post("/api/character/draft/pick", json={"id": d["id"], "path": paths[2]})
        self.assertEqual(r.json()["pick"]["round"], 1)
        r = self.c.post("/api/character/draft/fix", params={"id": d["id"]})
        self.assertEqual(r.status_code, 200, r.text)
        key = r.json()["card_key"]
        folder = self.ref / "Max-Muster"
        self.assertTrue((folder / "Max-Muster_ganzkoerper.png").is_file())
        card = json.loads((folder / "card.json").read_text())
        self.assertEqual((card["origin"], card["age"], card["display_name"]), ("fictional", "34", "Max Muster"))
        self.assertIn("short grey hair", card["appearance"])
        self.assertEqual(card["main_image"], "Max-Muster_ganzkoerper.png")
        self.assertEqual(self.c.get("/api/card", params={"key": key}).json()["fields"]["age_mode"], "adult")
        # Original bleibt, nichts mehr aenderbar, nicht doppelt fixierbar
        self.assertTrue((self.s.data_dir / paths[2]).is_file())
        self.assertEqual(self.c.post("/api/character/draft/fix", params={"id": d["id"]}).status_code, 400)
        self.assertEqual(self.c.put("/api/character/draft", params={"id": d["id"]}, json={"name": "X", "age": 30, "kind": "man", "fields": {}, "strength": 0}).status_code, 400)
        self.assertEqual(self.c.post("/api/character/draft/round", params={"id": d["id"]}).status_code, 400)
        self.assertEqual(self.c.post("/api/character/draft/discard", params={"id": d["id"]}).status_code, 400)

    def test_orphan_draft_after_card_deleted(self):
        """Karte in der Kartei geloescht: Entwurf ist als verwaist erkennbar und darf verworfen werden."""
        import shutil
        d = self.create().json()
        self.c.post("/api/character/draft/round", params={"id": d["id"]})
        paths = self.fake_round(d)
        self.c.post("/api/character/draft/pick", json={"id": d["id"], "path": paths[0]})
        self.assertEqual(self.c.post("/api/character/draft/fix", params={"id": d["id"]}).status_code, 200)
        self.assertFalse(self.c.get("/api/character/drafts").json()[0]["card_missing"])
        shutil.rmtree(self.ref / "Max-Muster")  # wie Kartei > Loeschen (Papierkorb)
        self.assertTrue(self.c.get("/api/character/drafts").json()[0]["card_missing"])
        self.assertTrue(self.c.get("/api/character/draft", params={"id": d["id"]}).json()["card_missing"])
        self.assertEqual(self.c.post("/api/character/draft/discard", params={"id": d["id"]}).status_code, 200)
        self.assertEqual(self.c.get("/api/character/drafts").json(), [])

    def test_name_collision_and_discard(self):
        (self.ref / "Max-Muster").mkdir()
        d = self.create().json()
        self.c.post("/api/character/draft/round", params={"id": d["id"]})
        paths = self.fake_round(d)
        self.c.post("/api/character/draft/pick", json={"id": d["id"], "path": paths[0]})
        r = self.c.post("/api/character/draft/fix", params={"id": d["id"]})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Namen", r.json()["detail"])
        self.assertEqual(len(self.c.get("/api/character/drafts").json()), 1)
        self.assertEqual(self.c.post("/api/character/draft/discard", params={"id": d["id"]}).status_code, 200)
        self.assertEqual(self.c.get("/api/character/drafts").json(), [])
        self.assertEqual(self.c.get("/api/character/draft", params={"id": "../../etc/passwd"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
