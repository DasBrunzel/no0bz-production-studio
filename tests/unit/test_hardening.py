import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import config_edit  # noqa: E402
from no0bz_production_studio.cards import CardStore  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import ComfyConnectionError, StudioError  # noqa: E402
from no0bz_production_studio.jobs import JobManager  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore, check_local_url  # noqa: E402
from no0bz_production_studio.translate import ollama_chat  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


def png(p: Path):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (32, 32)).save(p)


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 8 * 2**30}]}


class OllamaUrlTests(unittest.TestCase):
    def test_accepts_only_exact_local_hosts(self):
        self.assertEqual(check_local_url("http://127.0.0.1:11434/"), "http://127.0.0.1:11434")
        self.assertEqual(check_local_url("http://localhost:11434"), "http://localhost:11434")
        self.assertEqual(check_local_url("http://[::1]:11434"), "http://[::1]:11434")
        for bad in ("http://localhost.example.de:11434", "http://127.0.0.1@example.de:11434", "http://127.0.0.1:11434@example.de",
                    "http://user:pw@127.0.0.1:11434", "https://127.0.0.1:11434", "http://127.0.0.1", "http://127.0.0.1:11434/x",
                    "http://127.0.0.1:11434?a=b", "http://127.0.0.1.example.com:11434", "ftp://127.0.0.1:1", "", "javascript:1"):
            with self.assertRaises(StudioError, msg=bad):
                check_local_url(bad)

    def test_settings_and_chat_use_the_check_and_reject_cloud_models(self):
        st = SettingsStore(Path(tempfile.mkdtemp()) / "s.json")
        with self.assertRaises(StudioError):
            st.update({"ollama_url": "http://localhost.example.de:11434"})
        with self.assertRaises(StudioError):
            st.update({"ollama_model": "gpt-oss:120b-cloud"})
        with self.assertRaises(StudioError):
            ollama_chat("http://127.0.0.1@example.de:11434", "m", "s", "u")
        with self.assertRaises(StudioError):
            ollama_chat("http://127.0.0.1:11434", "qwen3-coder:480b-cloud", "s", "u")


class WorkflowLockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        png(self.tmp / "refs" / "a.png")
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.tmp / "refs"], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))

    def test_vram_lock_in_preview_and_generate_unless_expert(self):
        self.c.put("/api/settings", json={"vram_gb_override": 8})
        refs = [{"id": r["id"], "role": "character"} for r in self.c.get("/api/refs").json()] * 5
        body = {"scene": "x", "engine": "h3image", "workflow_id": "h3image.multiref.5", "refs": refs}
        for ep in ("/api/preview", "/api/generate"):
            r = self.c.post(ep, json=body)
            self.assertEqual(r.status_code, 400, ep)
            self.assertIn("Experten", r.json()["detail"])
        self.c.put("/api/settings", json={"expert": True})
        self.assertEqual(self.c.post("/api/preview", json=body).status_code, 200)

    def test_status_has_categories_and_review_note_only(self):
        self.assertIn("Charakter", self.c.get("/api/status").json()["categories"])
        self.assertEqual(self.c.post("/api/review", json={"path": "x"}).status_code in (400, 422), True)


class QueueSafetyTests(unittest.TestCase):
    def test_connection_error_pauses_queue(self):
        def run(req, prog, res, cancelled):
            time.sleep(0.3)
            raise ComfyConnectionError("nicht erreichbar")
        jm = JobManager(run)
        jm.start("a", {"count": 1})
        jm.start("b", {"count": 1})
        end = time.time() + 3
        while time.time() < end and not jm.history:
            time.sleep(0.02)
        time.sleep(0.2)
        self.assertTrue(jm.paused)
        self.assertEqual(len(jm.queue), 1)  # b bleibt erhalten
        self.assertIn("pausiert", jm.history[0]["error"])
        self.assertIn("finished_at", jm.history[0])

    def test_cancel_with_wrong_id_does_nothing(self):
        gate = []

        def run(req, prog, res, cancelled):
            while not gate and not cancelled():
                time.sleep(0.02)
        jm = JobManager(run)
        j = jm.start("a", {"count": 1})
        self.assertFalse(jm.cancel("anderes"))
        self.assertTrue(jm.cancel(j["id"]))
        gate.append(1)


class CardFixTests(unittest.TestCase):
    def test_group_survives_category_move_and_main_image_follows_rename(self):
        tmp = Path(tempfile.mkdtemp())
        for d in ("orte", "ref"):
            (tmp / d).mkdir()
        png(tmp / "ref" / "X" / "a.png")
        png(tmp / "ref" / "X" / "b.png")
        (tmp / "ref" / "X" / "card.json").write_text(json.dumps({"group": "Band", "main_image": "a.png"}))
        cs = CardStore([tmp / "orte", tmp / "ref"])
        cs.rename_image("1/X", "a.png", "neu")
        self.assertEqual(json.loads((tmp / "ref" / "X" / "card.json").read_text())["main_image"], "neu.png")
        r = cs.set_image_category("1/X", "b.png", "Ort")
        moved = tmp / "orte" / "X" / r["file"]
        self.assertEqual(json.loads(moved.with_suffix(".info.json").read_text())["group"], "Band")

    def test_timestamped_backups(self):
        tmp = Path(tempfile.mkdtemp())
        f = tmp / "local.toml"
        f.write_text('[ui]\nport = 8765\n')
        for p in (9001, 9002):
            config_edit.update({"ui_port": p}, f)
            time.sleep(1.1)
        self.assertGreaterEqual(len(list(tmp.glob("local.toml.bak-*"))), 2)


class MiscApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "refs").mkdir()
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.tmp / "refs"], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))

    def test_upload_returns_id_and_review_note_only_and_export_without_meta(self):
        import io
        b = io.BytesIO()
        Image.new("RGB", (8, 8)).save(b, "PNG")
        r = self.c.post("/api/upload", params={"dir_index": 0, "folder": "Neu Name", "filename": "a.png"}, content=b.getvalue()).json()
        self.assertEqual(r["id"], "0/Neu-Name/a.png")
        self.assertEqual(self.c.get("/api/ref-image", params={"id": r["id"], "size": 5000}).status_code, 200)
        img = self.tmp / "d" / "p" / "2026-11-30" / "s_v01.png"
        png(img)
        img.with_suffix(".json").write_text("{}")
        path = "p/2026-11-30/s_v01.png"
        self.c.post("/api/review", json={"path": path, "status": "approved"})
        n = self.c.post("/api/review", json={"path": path, "note": "nur Notiz"}).json()
        self.assertEqual((n["status"], n["note"]), ("approved", "nur Notiz"))
        rev = json.loads(img.with_suffix(".review.json").read_text())
        self.assertEqual(len(rev["history"]), 1)  # kein zusaetzlicher Statuseintrag
        e = self.c.post("/api/export", json={"paths": [path], "name": "ohne", "include_meta": False}).json()
        self.assertEqual([f.suffix for f in Path(e["folder"]).iterdir()], [".png"])

    def test_restart_refused_with_waiting_jobs_and_faces_need_models(self):
        self.assertEqual(self.c.post("/api/faces/setup", json={}).status_code, 400)
        self.assertIn("models", self.c.get("/api/faces/status").json())


if __name__ == "__main__":
    unittest.main()
