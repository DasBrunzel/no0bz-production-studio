"""Charakter-Editor Stufe 1: Prompts, Schritt-Reihenfolge, Freigabe nur per Entscheidung, Inhaltsregeln."""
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

from no0bz_production_studio import character_editor as ce  # noqa: E402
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


class PromptTests(unittest.TestCase):
    def test_sheet_prompt_defaults_and_details(self):
        p, params = ce.build_prompt("sheet")
        self.assertIn(ce.DEFAULT_BACKGROUND, p)
        self.assertNotIn("details", p)
        self.assertEqual(params["details"], "")
        p2, params2 = ce.build_prompt("sheet", "a grey wall", "a scar over the left eyebrow.")
        self.assertIn("on a grey wall.", p2)
        self.assertEqual(p2.count("a scar over the left eyebrow"), 2)
        self.assertEqual(params2["background"], "a grey wall")

    def test_closeups_and_expressions(self):
        p, _ = ce.build_prompt("closeups")
        self.assertIn("<Picture 2>", p)
        e, params = ce.build_prompt("expressions", expressions=["a", "b", "c", "d"])
        self.assertIn("1. On the far left: a.", e)
        self.assertIn("4. On the far right: d.", e)
        self.assertEqual(params["expressions"], ["a", "b", "c", "d"])
        with self.assertRaises(StudioError):
            ce.build_prompt("expressions", expressions=["a", "b"])
        with self.assertRaises(StudioError):
            ce.build_prompt("expressions", expressions=["a", "", "c", "d"])

    def test_input_is_sanitized(self):
        for bad in ("evil {x} text", "<Picture 9> swap", "list [1]", "x" * 201):
            with self.assertRaises(StudioError, msg=bad):
                ce.build_prompt("sheet", bad)
        with self.assertRaises(StudioError):
            ce.build_prompt("nix")


class YouthPromptTests(unittest.TestCase):
    def test_illustration_vs_photo_templates(self):
        p, _ = ce.build_prompt("sheet", youth=True, illustration=True)
        self.assertNotIn("photograph", p.lower())
        self.assertIn("watercolor", p)
        p2, _ = ce.build_prompt("closeups", youth=True, illustration=False)
        self.assertIn("photograph", p2.lower())  # Foto-Stil bleibt Foto-Stil
        for bad in ("a bikini", "bare legs", "naked"):
            with self.assertRaises(StudioError, msg=bad):
                ce.build_prompt("sheet", details=bad, youth=True, illustration=False)
        with self.assertRaises(StudioError):
            ce.build_prompt("expressions", expressions=["calm", "smile", "sexy look", "sad"], youth=True)


class EditorApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        ref = self.tmp / "ref"
        for name, card in (("Anna-Test", {"origin": "fictional", "age": "30"}), ("Kind-Test", {"origin": "fictional", "age": "9"}), ("Foto-Test", {})):
            (ref / name).mkdir(parents=True)
            Image.new("RGB", (16, 16)).save(ref / name / "a.png")
            (ref / name / "card.json").write_text(json.dumps({"display_name": name.replace("-", " "), **card}))
        self.ref = ref
        self.s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[ref], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(self.s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        self.c.post("/api/queue/pause", json={"paused": True})  # Auftraege bleiben in der Liste, nichts laeuft
        self.key = "0/Anna-Test"

    def state(self, key=None):
        return self.c.get("/api/character/editor", params={"key": key or self.key}).json()

    def fake_result(self, step="sheet"):
        """Ein fertiges Ergebnis anlegen und den Schritt auf 'review' setzen (so wie es der Auftragsabschluss tut)."""
        path = ResultStore(self.s.data_dir).save("charakter_Anna-Test", step, png_bytes(), {"seed": 5, "references": []})
        folder = self.ref / "Anna-Test"
        st = ce.load(folder)
        st["steps"][step] = {"status": "review", "job": "j1", "seed": 5, "params": {}, "result": path.relative_to(self.s.data_dir).as_posix(), "approved": None, "error": ""}
        st["photo"] = "a.png"
        ce.save(folder, st)
        return path

    def test_state_and_availability(self):
        s = self.state()
        self.assertTrue(s["allowed"])
        by = {x["id"]: x for x in s["steps"]}
        self.assertTrue(by["sheet"]["available"])
        self.assertFalse(by["closeups"]["available"])
        self.assertEqual(s["images"], ["a.png"])
        kid = self.state("0/Kind-Test")  # Kinder-/Jugend-Karte, erfunden: erlaubt (H3-Workflows sind youth_safe), mit Jugend-Kennzeichen
        self.assertTrue(kid["allowed"] and kid["youth"])
        self.assertFalse(self.state()["youth"])
        self.assertEqual(self.c.get("/api/character/editor", params={"key": "0/gibtsnicht"}).status_code, 400)

    def test_order_minor_and_double_start(self):
        r = self.c.post("/api/character/editor/start", json={"key": self.key, "step": "closeups", "photo": "a.png"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Zuerst", r.json()["detail"])
        r = self.c.post("/api/character/editor/start", json={"key": "0/Kind-Test", "step": "sheet", "photo": "a.png", "details": "wearing a swimsuit"})
        self.assertEqual(r.status_code, 400)  # strenge Textpruefung im Jugend-Modus
        r = self.c.post("/api/character/editor/start", json={"key": "0/Kind-Test", "step": "sheet", "photo": "a.png"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.c.get("/api/queue").json()["queued"][-1]["summary"]["module"], "character_youth")
        # Kinder-Karte mit Herkunft Foto: gesperrt
        (self.ref / "Kind-Foto").mkdir()
        Image.new("RGB", (16, 16)).save(self.ref / "Kind-Foto" / "a.png")
        (self.ref / "Kind-Foto" / "card.json").write_text(json.dumps({"display_name": "Kind Foto", "age": "9", "origin": "real_photo"}))
        r = self.c.post("/api/character/editor/start", json={"key": "0/Kind-Foto", "step": "sheet", "photo": "a.png"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("erfundene", r.json()["detail"])
        r = self.c.post("/api/character/editor/start", json={"key": self.key, "step": "sheet"})
        self.assertEqual(r.status_code, 400)  # kein Foto gewaehlt
        r = self.c.post("/api/character/editor/start", json={"key": self.key, "step": "sheet", "photo": "a.png", "background": "a grey wall"})
        self.assertEqual(r.status_code, 200, r.text)
        sh = [x for x in r.json()["steps"] if x["id"] == "sheet"][0]
        self.assertEqual((sh["status"], sh["params"]["background"]), ("running", "a grey wall"))
        q = self.c.get("/api/queue").json()
        self.assertEqual(q["queued"][-1]["summary"]["editor"], {"key": self.key, "step": "sheet"})
        self.assertEqual(self.c.post("/api/character/editor/start", json={"key": self.key, "step": "sheet", "photo": "a.png"}).status_code, 400)

    def test_unknown_job_after_restart_is_failed(self):
        folder = self.ref / "Anna-Test"
        st = ce.load(folder)
        st["steps"]["sheet"] = {"status": "running", "job": "weg", "seed": 1, "params": {}, "result": None, "approved": None, "error": ""}
        ce.save(folder, st)
        sh = [x for x in self.state()["steps"] if x["id"] == "sheet"][0]
        self.assertEqual(sh["status"], "failed")
        self.assertIn("nicht mehr bekannt", sh["error"])

    def test_approve_copies_into_card_and_unlocks_next_step(self):
        path = self.fake_result()
        before = path.read_bytes()
        r = self.c.post("/api/character/editor/decide", json={"key": self.key, "step": "sheet", "decision": "approve"})
        self.assertEqual(r.status_code, 200, r.text)
        sh = [x for x in r.json()["steps"] if x["id"] == "sheet"][0]
        self.assertEqual(sh["status"], "approved")
        dest = self.ref / "Anna-Test" / sh["approved"]
        self.assertTrue(dest.is_file())
        self.assertEqual(dest.read_bytes(), before)
        self.assertEqual(path.read_bytes(), before)  # Original bleibt
        self.assertTrue(dest.with_suffix(".json").is_file())
        info = json.loads(dest.with_suffix(".info.json").read_text())
        self.assertEqual((info["group"], info["origin"]), ("Referenzpaket", "fictional"))
        self.assertTrue(path.with_suffix(".review.json").is_file())
        self.assertEqual(json.loads(path.with_suffix(".review.json").read_text())["status"], "approved")
        by = {x["id"]: x for x in r.json()["steps"]}
        self.assertTrue(by["closeups"]["available"])
        r2 = self.c.post("/api/character/editor/start", json={"key": self.key, "step": "closeups"})
        self.assertEqual(r2.status_code, 200, r2.text)
        # zweite Freigabe ueberschreibt nichts
        self.fake_result()
        r3 = self.c.post("/api/character/editor/decide", json={"key": self.key, "step": "sheet", "decision": "approve"})
        names = {x["approved"] for x in r3.json()["steps"] if x["id"] == "sheet"}
        self.assertNotIn(sh["approved"], names)
        self.assertTrue(dest.is_file())

    def test_reject_and_wrong_state(self):
        r = self.c.post("/api/character/editor/decide", json={"key": self.key, "step": "sheet", "decision": "approve"})
        self.assertEqual(r.status_code, 400)  # nichts zu entscheiden
        self.fake_result()
        r = self.c.post("/api/character/editor/decide", json={"key": self.key, "step": "sheet", "decision": "reject"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x for x in r.json()["steps"] if x["id"] == "sheet"][0]["status"], "rejected")
        self.assertEqual(self.c.post("/api/character/editor/decide", json={"key": self.key, "step": "sheet", "decision": "x"}).status_code, 400)
        self.assertEqual(self.c.post("/api/character/editor/start", json={"key": self.key, "step": "sheet", "photo": "a.png"}).status_code, 200)

    def test_content_rules_apply(self):
        # Foto einer realen Person (Standard-Herkunft) + sexuelle/Entkleidungs-Woerter im Freitext: gesperrt
        for bad in ("nude", "bikini"):
            r = self.c.post("/api/character/editor/start", json={"key": "0/Foto-Test", "step": "sheet", "photo": "a.png", "details": f"wearing {bad}"})
            self.assertEqual(r.status_code, 400, bad)
        r = self.c.post("/api/character/editor/start", json={"key": "0/Foto-Test", "step": "sheet", "photo": "a.png"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.c.post("/api/character/editor/start", json={"key": self.key, "step": "sheet", "photo": "a.png", "details": "a {x}"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
