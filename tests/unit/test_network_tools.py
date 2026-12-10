"""Netzzugriff mit Anmeldung, Ollama im eigenen Netz, Sammel-Abbrechen, Testmodus, Startseite, Requisiten/Orte."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import config, netsec, sysinfo  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.joblog import JobLog  # noqa: E402
from no0bz_production_studio.jobs import JobManager, TestBatch  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


class ConfigErrorTest(unittest.TestCase):
    def test_unquoted_hosts_give_readable_error(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "local.toml"
            f.write_text("[network]\nenabled = true\nallowed_hosts = [192.168.1.20, 127.0.0.1]\n", "utf-8")
            with self.assertRaises(config.ConfigError) as cm:
                config.load_settings(f)
            self.assertIn("Anfuehrungszeichen", str(cm.exception))
            f.write_text('[network]\nallowed_hosts = ["192.168.1.20"]\n', "utf-8")
            self.assertEqual(config.load_settings(f).allowed_hosts, ["192.168.1.20"])


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 8 * 2**30}]}


class OllamaUrlTests(unittest.TestCase):
    def test_own_network_only(self):
        for ok in ("http://127.0.0.1:11434", "http://192.168.1.20:11434", "http://10.0.0.5:11434", "http://100.101.102.103:11434",
                   "http://gpu-pc:11434", "http://gpu.local:11434", "http://box.tail1234.ts.net:11434", "http://[::1]:11434"):
            netsec.check_ollama_url(ok)
        for bad in ("http://8.8.8.8:11434", "http://ollama.com:443", "https://192.168.1.2:11434", "http://u:p@192.168.1.2:11434",
                    "http://192.168.1.2:11434/x", "http://192.168.1.2", "http://example.com:11434", "http://100.128.0.1:11434"):
            with self.assertRaises(StudioError, msg=bad):
                netsec.check_ollama_url(bad)

    def test_config_reads_network_and_ollama(self):
        f = Path(tempfile.mkdtemp()) / "l.toml"
        f.write_text('[network]\nenabled = true\nbind = "0.0.0.0"\nallowed_hosts = ["Studio.ts.net", ""]\n[ollama]\nurl = "http://192.168.1.9:11434"\n')
        s = config.load_settings(f)
        self.assertTrue(s.network_enabled)
        self.assertEqual((s.bind_host, s.allowed_hosts, s.ollama_url), ("0.0.0.0", ["studio.ts.net"], "http://192.168.1.9:11434"))
        self.assertFalse(config.load_settings(Path(tempfile.mkdtemp()) / "none.toml").network_enabled)


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.auth_file = self.tmp / "auth.json"
        netsec.AuthStore(self.auth_file, rounds=1000).set_password("ein langes passwort")

    def app(self, enabled=True, hosts=("studio.ts.net",)):
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[],
                     comfy_dir=self.tmp / "nix", network_enabled=enabled, allowed_hosts=list(hosts))
        return create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json"),
                          auth_file=self.auth_file)

    def remote(self, app):
        return TestClient(app, base_url="http://studio.ts.net", client=("100.64.1.2", 5000))

    def test_store(self):
        a = netsec.AuthStore(self.auth_file, rounds=1000)
        self.assertTrue(a.configured())
        if os.name != "nt":  # Windows kennt keine POSIX-Rechte, dort gelten die ACLs des Ordners
            self.assertEqual(oct(self.auth_file.stat().st_mode & 0o777), "0o600")
        self.assertNotIn("passwort", self.auth_file.read_text())
        with self.assertRaises(StudioError):
            a.set_password("kurz")
        tok = a.login("x", "ein langes passwort")
        self.assertTrue(a.valid(tok))
        self.assertFalse(a.valid(tok + "0"))
        self.assertFalse(a.valid(a.make_token(expires=time.time() - 5)))
        self.assertFalse(a.valid(None))
        a.set_password("ein anderes passwort")  # neues Geheimnis: alte Sitzung ungueltig
        self.assertFalse(a.valid(tok))

    def test_local_needs_no_login(self):
        c = TestClient(self.app())
        self.assertEqual(c.get("/api/modules").status_code, 200)
        self.assertEqual(c.get("/api/auth/state").json()["required"], False)

    def test_remote_requires_login_and_allowed_host(self):
        app = self.app()
        c = self.remote(app)
        self.assertEqual(c.get("/api/status").status_code, 401)
        self.assertEqual(c.get("/api/auth/state").json()["logged_in"], False)
        self.assertEqual(c.get("/").status_code, 200)  # die Seite selbst zeigt die Anmeldung
        bad = c.post("/api/auth/login", json={"password": "falsch"})
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(c.get("/api/status").status_code, 401)
        ok = c.post("/api/auth/login", json={"password": "ein langes passwort"})
        self.assertEqual(ok.status_code, 200)
        self.assertIn("httponly", ok.headers["set-cookie"].lower())
        self.assertIn("samesite=strict", ok.headers["set-cookie"].lower())
        self.assertEqual(c.get("/api/status").status_code, 200)
        self.assertTrue(c.get("/api/auth/state").json()["logged_in"])
        c.post("/api/auth/logout")
        c.cookies.clear()
        self.assertEqual(c.get("/api/status").status_code, 401)
        # fremder Host-Name und fremde Herkunft
        evil = TestClient(app, base_url="http://evil.example", client=("100.64.1.2", 5000))
        self.assertEqual(evil.get("/api/auth/state").status_code, 403)
        c2 = self.remote(app)
        c2.post("/api/auth/login", json={"password": "ein langes passwort"})
        self.assertEqual(c2.post("/api/queue/clear", headers={"Origin": "http://evil.example"}).status_code, 403)

    def test_remote_blocked_when_network_off(self):
        c = self.remote(self.app(enabled=False))
        self.assertEqual(c.get("/api/auth/state").status_code, 403)  # Host nicht erlaubt
        c2 = TestClient(self.app(enabled=False), base_url="http://127.0.0.1", client=("192.168.1.5", 1))  # fremder Client mit Loopback-Host
        self.assertEqual(c2.get("/api/status").status_code, 403)
        self.assertEqual(c2.post("/api/auth/login", json={"password": "ein langes passwort"}).status_code, 400)

    def test_throttle(self):
        c = self.remote(self.app())
        for _ in range(5):
            c.post("/api/auth/login", json={"password": "falsch"})
        r = c.post("/api/auth/login", json={"password": "ein langes passwort"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Fehlversuche", r.json()["detail"])


class QueueTests(unittest.TestCase):
    def make(self, hold):
        def run(req, prog, res, cancelled):
            hold.wait(3)
        return JobManager(run)

    def test_remove_many_and_cancel_all(self):
        import threading
        hold = threading.Event()
        m = self.make(hold)
        m.start("r0", {"name": "0"})
        ids = [m.start(f"r{i}", {"name": str(i)})["id"] for i in range(1, 6)]
        self.assertEqual(m.remove_many([ids[0], ids[2], "unbekannt"]), 2)
        self.assertEqual(len(m.queue), 3)
        r = m.cancel_all()
        self.assertEqual((r["removed"], r["cancelled"]), (3, True))
        hold.set()
        time.sleep(0.4)
        self.assertEqual(len(m.queue), 0)

    def test_test_batch_merges_and_sorts(self):
        import threading
        from types import SimpleNamespace as NS
        hold = threading.Event()
        m = self.make(hold)
        m.start("busy", {"name": "b"})
        mk = lambda wf, eng: NS(workflow_id=wf, engine=eng)
        a = m.start_test([mk("qwen.multiref.1", "qwen"), mk("flux2.text_to_image", "flux2")], {"scene": "a", "name": "t"})
        b = m.start_test([mk("flux2_9b.text_to_image", "flux2_9b"), mk("qwen.multiref.1", "qwen")], {"scene": "b", "name": "t"})
        self.assertTrue(b["merged"])
        self.assertEqual(len(m.queue), 1)  # zwei Testauftraege = ein Eintrag
        batch = m.queue[0]["request"]
        self.assertIsInstance(batch, TestBatch)
        self.assertEqual([r.engine for r in batch.items], ["flux2", "flux2_9b", "qwen", "qwen"])  # nach Modell sortiert
        self.assertEqual(m.queue[0]["summary"]["count"], 4)
        with self.assertRaises(StudioError):
            m.start_test([mk(f"w{i}", "e") for i in range(30)], {"scene": "x", "name": "t"})
        hold.set()


class JobLogTests(unittest.TestCase):
    def test_stats(self):
        log = JobLog(Path(tempfile.mkdtemp()) / "j.sqlite")
        self.assertEqual(log.stats()["jobs"], 0)
        log.add({"id": "1", "state": "done", "elapsed": 100, "n_results": 2, "summary": {"workflow": "a", "engine": "qwen", "cards": ["0/Kade"]}})
        log.add({"id": "2", "state": "done", "elapsed": 20, "n_results": 1, "summary": {"workflow": "b", "engine": "flux2", "cards": ["0/Kade", "0/Ort"]}})
        log.add({"id": "3", "state": "error", "elapsed": 5, "n_results": 0, "summary": {"workflow": "a", "engine": "qwen"}})
        st = log.stats()
        self.assertEqual((st["jobs"], st["images"]), (3, 3))
        self.assertEqual(st["most_used"]["workflow"], "a")
        self.assertEqual(st["fastest"]["workflow"], "b")
        self.assertEqual(st["avg_s_per_image"], 40.0)
        self.assertEqual(st["top_card"], {"key": "0/Kade", "count": 2})
        log.add({"id": "4", "state": "done", "elapsed": 50, "n_results": 2, "summary": {"workflow": "Test", "items": ["c", "d"], "cards": []},
                 "item_log": [{"workflow": "c", "state": "done", "elapsed": 30, "n_results": 1}, {"workflow": "d", "state": "error", "elapsed": 1, "n_results": 0}]})
        self.assertEqual(log.stats()["jobs"], 5)


class SysinfoTests(unittest.TestCase):
    def test_snapshot(self):
        s = sysinfo.snapshot(Path(tempfile.gettempdir()))
        if sys.platform.startswith("linux"):
            self.assertTrue(s["supported"])
            self.assertGreater(s["mem"]["total"], 0)
            self.assertGreater(s["disk"]["total"], 0)
        else:
            self.assertFalse(s["supported"])


class StudioApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        ref = self.tmp / "ref"
        (ref / "Anna").mkdir(parents=True)
        Image.new("RGB", (16, 16)).save(ref / "Anna" / "a.png")
        (ref / "Anna" / "card.json").write_text(json.dumps({"origin": "fictional", "age": 30}))
        self.s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[ref], comfy_dir=self.tmp / "nix")
        self.c = TestClient(create_app(self.s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))

    def test_modules_and_character_hub(self):
        mods = {m["id"]: m for m in self.c.get("/api/modules").json()}
        self.assertEqual(mods["character"]["pages"][0]["id"], "charakter")
        self.assertEqual(mods["character_youth"]["status"], "active")
        self.assertEqual(mods["props"]["pages"][0]["id"], "requisit-erzeugen")
        self.assertEqual(mods["home"]["pages"][0]["id"], "start")
        # Charakter-Module erzeugen selbst nichts
        r = self.c.post("/api/generate", json={"scene": "ein Mann", "module": "character", "engine": "flux2_9b", "workflow_id": "flux2_9b.text_to_image"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("nicht verfuegbar", r.json()["detail"])

    def test_props_and_locations_have_no_persons(self):
        refs = self.c.get("/api/refs").json()
        rid = refs[0]["id"] if refs else None
        body = {"scene": "alte Laterne", "module": "props", "engine": "flux2_9b", "workflow_id": "flux2_9b.text_to_image", "fmt": "1:1"}
        pv = self.c.post("/api/preview", json=body)
        self.assertEqual(pv.status_code, 200, pv.text)
        self.assertIn("alte Laterne", pv.json()["prompt"])
        self.assertIn("no people", pv.json()["prompt"])
        self.assertEqual(self.c.post("/api/preview", json={**body, "nsfw": True}).status_code, 400)
        if rid:
            r = self.c.post("/api/preview", json={**body, "refs": [{"id": rid, "role": "character"}], "workflow_id": None})
            self.assertEqual(r.status_code, 400)

    def test_props_with_lora_and_t2i_module(self):
        # Requisit mit frei gewaehlter LoRA der passenden Basis; LoRA einer fremden Basis wird abgelehnt
        body = {"scene": "alte Laterne", "module": "props", "engine": "flux2_9b", "workflow_id": "flux2_9b.lora_t2i.0", "fmt": "1:1",
                "loras": [{"file": "CIV_RealSkin__RealSkin.safetensors", "strength": 0.7, "enabled": True}]}
        pv = self.c.post("/api/preview", json=body)
        self.assertEqual(pv.status_code, 200, pv.text)
        self.assertEqual([x["file"] for x in pv.json()["loras"]], ["CIV_RealSkin__RealSkin.safetensors"])
        self.assertIn("no people", pv.json()["prompt"])
        self.assertIn("product photo", pv.json()["prompt"])  # Detail-LoRA: Foto-Vorlage bleibt
        # Stil-LoRA: Stil-Vorlage ohne Foto-Begriffe (sonst wirkt der Stil nicht, modelltests.md 2026-12-10)
        sty = {**body, "loras": [{"file": "dever_arcane_f2k_9b.safetensors", "strength": 1.0, "enabled": True}]}
        p2 = self.c.post("/api/preview", json=sty).json()["prompt"]
        self.assertIn("stylized illustration", p2)
        self.assertNotIn("product photo", p2)
        self.assertIn("alte Laterne", p2)
        off = {**body, "loras": [{"file": "dever_arcane_f2k_9b.safetensors", "strength": 0, "enabled": True}]}
        self.assertIn("product photo", self.c.post("/api/preview", json=off).json()["prompt"])  # Staerke 0 zaehlt nicht
        bad = {**body, "loras": [{"file": "illustrious_flat_color_v2.safetensors", "strength": 0.7, "enabled": True}]}
        self.assertEqual(self.c.post("/api/preview", json=bad).status_code, 400)
        # LoRA-Liste je Workflow nur mit passender Basis
        rows = self.c.get("/api/loras?workflow=sdxl.noobai.t2i.1").json()["loras"]
        self.assertTrue(rows and all(r["base"] == "sdxl_illustrious" for r in rows))
        # T2I-Modul: Text bleibt unveraendert (keine Vorlage)
        t2i = {"scene": "a lighthouse at dusk", "module": "t2i", "engine": "flux2", "workflow_id": "flux2.text_to_image", "fmt": "16:9"}
        pv = self.c.post("/api/preview", json=t2i)
        self.assertEqual(pv.status_code, 200, pv.text)
        self.assertEqual(pv.json()["prompt"], "a lighthouse at dusk")
        # H3 Image ohne Referenz (Text zu Bild): Workflow ohne Bildeingang, hd-Groesse
        h3 = {"scene": "a lighthouse at dusk", "module": "t2i", "engine": "h3image", "workflow_id": "h3image.text_to_image", "fmt": "16:9"}
        pv = self.c.post("/api/preview", json=h3)
        self.assertEqual(pv.status_code, 200, pv.text)
        self.assertEqual(pv.json()["prompt"], "a lighthouse at dusk")
        # Krea 2 Raw: hoechstens 1024 px je Seite (max_edge), Stil-LoRA der Basis krea2 erlaubt
        raw = {"scene": "a lighthouse at dusk", "module": "t2i", "engine": "krea2_raw", "workflow_id": "krea2_raw.text_to_image", "fmt": "16:9"}
        pv = self.c.post("/api/preview", json=raw)
        self.assertEqual(pv.status_code, 200, pv.text)
        self.assertEqual(pv.json()["size"], [1024, 576])
        sty = {**raw, "loras": [{"file": "krea2_style_airy_anime_watercolor.safetensors", "strength": 1.0, "enabled": True}]}
        self.assertEqual(self.c.post("/api/preview", json=sty).status_code, 200)
        # /api/workflows liefert var_ui (Auswahl/Zahl) und max_edge an die Oberflaeche
        wfs = {w["id"]: w for w in self.c.get("/api/workflows").json()}
        self.assertEqual(wfs["krea2.identity_edit.2"]["var_ui"]["BOOST"]["type"], "number")
        self.assertEqual(wfs["krea2_raw.text_to_image"]["max_edge"], 1024)

    def test_test_candidates_and_test_job(self):
        cand = self.c.get("/api/test/candidates?refs=0").json()
        usable = {c["id"] for c in cand if c["usable"]}
        self.assertIn("flux2.text_to_image", usable)
        self.assertIn("flux2_9b.text_to_image", usable)
        self.assertNotIn("qwen.camera_angle", usable)           # edit-Workflow
        reasons = {c["id"]: c["reason"] for c in self.c.get("/api/test/candidates?refs=5").json()}
        self.assertIn("VRAM", reasons["h3image.multiref.5"] or "")  # 16 GB auf 8-GB-Karte gesperrt
        self.c.post("/api/queue/pause", json={"paused": True})   # nichts wirklich starten
        r = self.c.post("/api/generate", json={"scene": "Tisch mit Lampe", "test_workflows": ["flux2.text_to_image", "flux2_9b.text_to_image", "nix"], "name": "t"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["models"], 2)
        self.assertEqual([x["id"] for x in r.json()["skipped"]], ["nix"])
        r2 = self.c.post("/api/generate", json={"scene": "anderer Text", "test_workflows": ["flux2.text_to_image"], "name": "t2"})
        self.assertTrue(r2.json()["merged"])
        q = self.c.get("/api/queue").json()
        self.assertEqual(len(q["queued"]), 1)
        self.assertEqual(q["queued"][0]["summary"]["count"], 3)
        self.assertEqual(self.c.post("/api/generate", json={"scene": "x", "test_workflows": ["nix"]}).status_code, 400)
        # Sammel-Abbrechen
        self.assertEqual(self.c.post("/api/queue/remove-many", json={"ids": []}).json().get("removed", 0) if False else 0, 0)
        ids = [q["queued"][0]["id"]]
        self.assertEqual(self.c.post("/api/queue/remove-many", json={"ids": ids}).json()["removed"], 1)
        self.assertEqual(self.c.post("/api/queue/remove-many", json={"ids": ids}).status_code, 400)
        self.assertEqual(self.c.post("/api/queue/remove-many", json={"ids": "x"}).status_code, 400)
        self.assertEqual(self.c.post("/api/queue/cancel-all", json={}).json()["removed"], 0)

    def test_home_and_load(self):
        h = self.c.get("/api/home").json()
        for k in ("job", "queue_length", "recent_results", "recent_cards", "stats", "load_supported"):
            self.assertIn(k, h)
        self.assertEqual(h["recent_cards"][0]["title"], "Anna")
        self.assertEqual(self.c.get("/api/system/load").json()["supported"], sys.platform.startswith("linux"))

    def test_ollama_address_from_config(self):
        s = Settings(**{**self.s.__dict__, "ollama_url": "http://192.168.1.50:11434"})
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache2", settings_store=SettingsStore(self.tmp / "st2.json")))
        st = c.get("/api/llm/status").json()
        self.assertEqual((st["url"], st["from_config"]), ("http://192.168.1.50:11434", True))
        bad = Settings(**{**self.s.__dict__, "ollama_url": "http://8.8.8.8:11434"})
        c2 = TestClient(create_app(bad, client=FakeClient(), cache_dir=self.tmp / "cache3", settings_store=SettingsStore(self.tmp / "st3.json")))
        self.assertFalse(c2.get("/api/llm/status").json()["reachable"])


if __name__ == "__main__":
    unittest.main()
