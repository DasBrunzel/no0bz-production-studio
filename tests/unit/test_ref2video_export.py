"""Ref2Video-Export: Auswahl, Zerlegen der Reihen, Grenzen, neuer Ordner statt Ueberschreiben."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import character_editor as ce, ref2video_export as r2v  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 8 * 2**30}]}


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ref = self.tmp / "ref"
        self.f = self.ref / "Anna-Test"
        self.f.mkdir(parents=True)
        Image.new("RGB", (768, 1024), "grey").save(self.f / "foto.png")
        Image.new("RGB", (3072, 1536), "white").save(self.f / "bogen.png")
        row = Image.new("RGB", (3072, 768), "white")
        row.paste((255, 0, 0), (0, 0, 768, 768))
        row.save(self.f / "closeups.png")
        (self.f / "card.json").write_text(json.dumps({"display_name": "Anna Test", "origin": "fictional", "age": "30"}))
        self.state = {"photo": "foto.png", "steps": {"sheet": {"status": "approved", "approved": "bogen.png"},
                                                    "closeups": {"status": "approved", "approved": "closeups.png"},
                                                    "expressions": {"status": "review", "approved": None}}}

    def test_candidates_only_approved(self):
        ids = [c["id"] for c in r2v.candidates(self.state)]
        self.assertEqual(ids, ["photo", "sheet", "closeups:0", "closeups:1", "closeups:2", "closeups:3"])

    def test_export_splits_rows_and_keeps_originals(self):
        out = r2v.export(self.f, self.state, ["photo", "sheet", "closeups:0", "closeups:3"], "Anna Test")
        self.assertEqual(out["folder"], "Export_Ref2Video")
        self.assertEqual([r["n"] for r in out["files"]], [1, 2, 3, 4])
        self.assertEqual((out["files"][2]["w"], out["files"][2]["h"]), (768, 768))
        d = self.f / "Export_Ref2Video"
        self.assertTrue((d / "liste.md").is_file())
        self.assertEqual(Image.open(d / out["files"][2]["file"]).getpixel((10, 10)), (255, 0, 0))
        self.assertEqual(Image.open(self.f / "closeups.png").size, (3072, 768))
        out2 = r2v.export(self.f, self.state, ["sheet"], "Anna Test")
        self.assertEqual(out2["folder"], "Export_Ref2Video_2")

    def test_limits(self):
        with self.assertRaises(StudioError):
            r2v.export(self.f, self.state, [], "x")
        with self.assertRaises(StudioError):
            r2v.export(self.f, self.state, ["expressions:0"], "x")  # nicht freigegeben
        self.state["steps"]["extra"] = {}
        too_many = ["photo", "sheet"] + [f"closeups:{i}" for i in range(4)] * 3
        self.assertEqual(len(set(too_many)), 6)  # Duplikate zaehlen nicht doppelt
        with self.assertRaises(StudioError):
            r2v.check_size(Image.new("RGB", (3072, 768)), "Reihe")  # 4:1 ausserhalb
        with self.assertRaises(StudioError):
            r2v.check_size(Image.new("RGB", (200, 200)), "klein")
        with self.assertRaises(StudioError):
            r2v.export(self.f, self.state, [f"x{i}" for i in range(10)], "x")

    def test_api(self):
        ce.save(self.f, {**ce.load(self.f), **self.state})
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        info = c.get("/api/character/export", params={"key": "0/Anna-Test"}).json()
        self.assertEqual(len(info["candidates"]), 6)
        r = c.post("/api/character/export", json={"key": "0/Anna-Test", "ids": ["photo", "closeups:1"]})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(len(r.json()["files"]), 2)
        self.assertEqual(c.post("/api/character/export", json={"key": "0/Anna-Test", "ids": []}).status_code, 400)

    def test_video_prompt(self):
        self.assertIn("<Picture 1> and <Picture 2>", r2v.video_prompt(2, "waves"))
        self.assertIn("watercolor picture-book animation", r2v.video_prompt(2, "waves", "illustration"))
        self.assertIn("fully dressed in everyday clothes", r2v.video_prompt(3, "waves", "photo"))
        self.assertNotIn("The person shown", r2v.video_prompt(3, "waves", "photo"))
        self.assertIn("<Picture 1> to <Picture 5>", r2v.video_prompt(5, "waves"))

    def test_video_api_validation_and_start(self):
        ce.save(self.f, {**ce.load(self.f), **self.state})
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        c.post("/api/queue/pause", json={"paused": True})
        k = "0/Anna-Test"
        post = lambda **kw: c.post("/api/character/video", json={"key": k, "ids": ["photo", "sheet"], **kw})  # noqa: E731
        self.assertEqual(post(ids=["photo"]).status_code, 400)
        self.assertEqual(post(size="riesig").status_code, 400)
        self.assertEqual(post(frames=23).status_code, 400)
        self.assertEqual(post(action="naked dance").status_code, 400)
        self.assertEqual(post(action="x {y}").status_code, 400)
        r = post(action="waves at the camera")
        self.assertEqual(r.status_code, 200, r.text)
        v = r.json()["videos"][0]
        self.assertEqual((v["status"], v["action"], v["size"], v["frames"]), ("running", "waves at the camera", "klein", 22))
        self.assertEqual(post().status_code, 400)  # laeuft schon
        self.assertTrue(list((s.data_dir / "_charakter" / "video_refs").glob("*.png")))

    def test_upscale_sources_and_export_candidate(self):
        ids = [c["id"] for c in r2v.upscale_sources(self.state)]
        self.assertEqual(ids, ["photo", "closeups:0", "closeups:1", "closeups:2", "closeups:3"])  # ohne den ganzen Bogen
        Image.new("RGB", (1536, 1536), "red").save(self.f / "up.png")
        self.state["upscales"] = {"closeups:0": {"status": "approved", "approved": "up.png"}, "closeups:1": {"status": "review", "approved": None}}
        cands = {c["id"]: c for c in r2v.candidates(self.state)}
        self.assertIn("up:closeups:0", cands)
        self.assertNotIn("up:closeups:1", cands)  # nur freigegebene
        self.assertIn("2x hochskaliert", cands["up:closeups:0"]["label"])
        out = r2v.export(self.f, self.state, ["up:closeups:0"], "x")
        self.assertEqual((out["files"][0]["w"], out["files"][0]["h"]), (1536, 1536))

    def test_upscale_api(self):
        ce.save(self.f, {**ce.load(self.f), **self.state})
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        c.post("/api/queue/pause", json={"paused": True})
        k = "0/Anna-Test"
        self.assertEqual(c.post("/api/character/upscale", json={"key": k, "id": "sheet"}).status_code, 400)
        self.assertEqual(c.post("/api/character/upscale", json={"key": k, "id": "expressions:0"}).status_code, 400)
        r = c.post("/api/character/upscale", json={"key": k, "id": "closeups:0"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual({u["id"]: u["status"] for u in r.json()["upscale_sources"]}["closeups:0"], "running")
        self.assertEqual(c.post("/api/character/upscale", json={"key": k, "id": "closeups:0"}).status_code, 400)
        self.assertEqual(c.post("/api/character/upscale/decide", json={"key": k, "id": "closeups:0", "decision": "approve"}).status_code, 400)  # nichts zu entscheiden

    def test_clip_face_fix_validation(self):
        import shutil as _sh
        ce.save(self.f, {**ce.load(self.f), **self.state})
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        c.post("/api/queue/pause", json={"paused": True})
        res = s.data_dir / "p" / "2026-12-01"
        res.mkdir(parents=True)
        Image.new("RGB", (64, 64)).save(res / "clip_v01.png")
        body = {"path": "p/2026-12-01/clip_v01.png", "key": "0/Anna-Test", "ref_id": "closeups:0"}
        self.assertEqual(c.post("/api/clips/face-fix", json=body).status_code, 400)  # kein Clip neben dem Bild
        (res / "clip_v01.mp4").write_bytes(b"x")
        if _sh.which("ffmpeg"):
            r = c.post("/api/clips/face-fix", json=body)
            self.assertEqual(r.status_code, 200, r.text)
            q = c.get("/api/queue").json()["queued"][-1]
            self.assertEqual(q["summary"]["workflow"], "face_fix.clip")
            self.assertEqual(c.post("/api/clips/face-fix", json={**body, "ref_id": "expressions:0"}).status_code, 400)  # nicht freigegeben
        # Kinder-/Jugend-Karte gesperrt
        (self.ref / "Kind-Clip").mkdir()
        Image.new("RGB", (16, 16)).save(self.ref / "Kind-Clip" / "a.png")
        (self.ref / "Kind-Clip" / "card.json").write_text(json.dumps({"display_name": "Kind Clip", "age": "9", "origin": "fictional"}))
        self.assertEqual(c.post("/api/clips/face-fix", json={**body, "key": "0/Kind-Clip", "ref_id": "karte:a.png"}).status_code, 400)

    def youth_client(self):
        kid = self.ref / "Kind-Paket"
        kid.mkdir()
        Image.new("RGB", (768, 1024), "grey").save(kid / "foto.png")
        Image.new("RGB", (3072, 1536), "white").save(kid / "bogen.png")
        Image.new("RGB", (3072, 768), "white").save(kid / "closeups.png")
        (kid / "card.json").write_text(json.dumps({"display_name": "Kind Paket", "age": "9", "origin": "fictional"}))
        ce.save(kid, {"version": 1, "photo": "foto.png", "style": "photo", "videos": [], "upscales": {}, "steps": self.state["steps"]})
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", reference_dirs=[self.ref], comfy_dir=self.tmp / "nix")
        c = TestClient(create_app(s, client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))
        c.post("/api/queue/pause", json={"paused": True})
        return c, s

    def test_youth_clip_and_upscale_run_only_in_youth_module(self):
        c, s = self.youth_client()
        k = "0/Kind-Paket"
        body = {"key": k, "ids": ["photo", "sheet"], "action": "waves at the camera"}
        self.assertEqual(c.post("/api/character/video", json={**body, "action": "in a swimsuit"}).status_code, 400)  # strenge Textpruefung
        self.assertEqual(c.post("/api/character/video", json={**body, "action": "a real photo of"}).status_code, 400)
        r = c.post("/api/character/video", json=body)
        self.assertEqual(r.status_code, 200, r.text)
        q = c.get("/api/queue").json()["queued"][-1]["summary"]
        self.assertEqual((q["module"], q["workflow"]), ("character_youth", "h3.ref2video.2"))
        r = c.post("/api/character/upscale", json={"key": k, "id": "closeups:0"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(c.get("/api/queue").json()["queued"][-1]["summary"]["module"], "character_youth")

    def test_youth_workflows_blocked_outside_youth_module(self):
        c, s = self.youth_client()
        kid = "Kind-Paket"
        for wf, n in (("seedvr2.upscale.1", 1), ("h3.ref2video.2", 2)):
            body = {"scene": "x", "refs": [{"role": "character", "id": f"0/{kid}/foto.png"}] * n, "fmt": "16:9", "workflow_id": wf, "module": "reference"}
            r = c.post("/api/preview", json=body)
            self.assertEqual(r.status_code, 400, wf + r.text)
            self.assertIn("youth_only", r.json()["detail"], wf)

    def test_youth_face_fix_gate(self):
        c, s = self.youth_client()
        res = s.data_dir / "p" / "2026-12-01"
        res.mkdir(parents=True)
        for name, module in (("a_v01", "reference"), ("b_v01", "character_youth")):
            Image.new("RGB", (64, 64)).save(res / f"{name}.png")
            (res / f"{name}.json").write_text(json.dumps({"module": module}))
        k = "0/Kind-Paket"
        r = c.post("/api/faces/fix", json={"path": "p/2026-12-01/a_v01.png", "index": 0, "key": k})
        self.assertEqual(r.status_code, 200)  # Auftrag wird angelegt; die Pruefung laeuft im Auftrag
        c.post("/api/queue/pause", json={"paused": False})
        import time
        for _ in range(50):
            h = c.get("/api/queue").json()["history"]
            if h:
                break
            time.sleep(0.2)
        self.assertEqual(h[0]["state"], "error")
        self.assertIn("nur fuer Ergebnisse aus Charakter", h[0]["error"])


if __name__ == "__main__":
    unittest.main()
