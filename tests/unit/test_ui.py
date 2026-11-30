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

from no0bz_studio.config import Settings  # noqa: E402
from no0bz_studio.errors import StudioError  # noqa: E402
from no0bz_studio.review import ReviewStore  # noqa: E402
from no0bz_studio.ui.app import create_app  # noqa: E402


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "0.46.0"}, "devices": [{"name": "GPU", "vram_free": 2**30}]}

    def available_nodes(self):
        return set()


def make_png(p: Path, color=(120, 80, 60)):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (64, 48), color).save(p)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.img = self.tmp / "proj" / "2026-11-30" / "scene_v01.png"
        make_png(self.img)
        self.side = self.img.with_suffix(".json")
        self.side.write_text(json.dumps({"engine": "qwen", "status": "unreviewed", "seed": 5, "workflow": {"id": "w"}}))
        self.rs = ReviewStore(self.tmp)

    def test_default_unreviewed_and_listing(self):
        items = self.rs.list()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["status"], "unreviewed")

    def test_approve_writes_only_review_file(self):
        before = (self.img.read_bytes(), self.side.read_text())
        self.rs.set_status("proj/2026-11-30/scene_v01.png", "approved", "gut")
        self.assertEqual(before, (self.img.read_bytes(), self.side.read_text()))
        rev = json.loads(self.img.with_suffix(".review.json").read_text())
        self.assertEqual((rev["status"], rev["note"]), ("approved", "gut"))
        self.assertEqual(self.rs.list()[0]["status"], "approved")

    def test_invalid_status_and_path_escape(self):
        with self.assertRaises(StudioError):
            self.rs.set_status("proj/2026-11-30/scene_v01.png", "auto")
        with self.assertRaises(StudioError):
            self.rs.resolve("../../etc/passwd")
        with self.assertRaises(StudioError):
            self.rs.resolve("proj/2026-11-30/scene_v01.json")


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.refs, self.kade = self.tmp / "refs", self.tmp / "kade"
        make_png(self.refs / "ort.png")
        make_png(self.kade / "kade_portrait.png")
        make_png(self.kade / "Kade_Ref1.png")
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "data", workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.refs], kade_dirs=[self.kade])
        self.c = TestClient(create_app(s, client=FakeClient()))

    def test_status_and_refs(self):
        self.assertTrue(self.c.get("/api/status").json()["comfy"]["ok"])
        refs = self.c.get("/api/refs").json()
        self.assertEqual(sorted(r["name"] for r in refs), ["Kade_Ref1", "kade_portrait", "ort"])
        self.assertEqual(self.c.get("/api/ref-image", params={"id": refs[0]["id"]}).status_code, 200)

    def test_ref_path_escape(self):
        self.assertEqual(self.c.get("/api/ref-image", params={"id": "0/../kade/kade_portrait.png"}).status_code, 404)
        self.assertEqual(self.c.get("/api/ref-image", params={"id": "9/x.png"}).status_code, 404)

    def test_preview(self):
        refs = {r["name"]: r["id"] for r in self.c.get("/api/refs").json()}
        r = self.c.post("/api/preview", json={"scene": "A dramatic scene", "engine": "qwen",
                        "refs": [{"id": refs["kade_portrait"], "role": "character"}]})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["workflow"], "qwen.multiref.1")
        self.assertTrue(any("dramatic" in w for w in d["warnings"]))

    def test_kade_mode_rules(self):
        refs = {r["name"]: r["id"] for r in self.c.get("/api/refs").json()}
        base = {"scene": "x", "engine": "qwen", "kade_mode": True}
        for name in ("ort", "Kade_Ref1"):
            r = self.c.post("/api/preview", json={**base, "refs": [{"id": refs[name], "role": "character"}]})
            self.assertEqual(r.status_code, 400, name)
        ok = self.c.post("/api/preview", json={**base, "refs": [{"id": refs["kade_portrait"], "role": "character"}]})
        self.assertEqual(ok.status_code, 200)

    def test_count_limit_and_format(self):
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "count": 5}).status_code, 422)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "fmt": "1:1"}).status_code, 400)

    def test_foreign_host_and_origin_rejected(self):
        self.assertEqual(self.c.get("/api/status", headers={"host": "evil.example"}).status_code, 403)
        r = self.c.post("/api/review", json={"path": "a", "status": "approved"}, headers={"origin": "http://evil.example"})
        self.assertEqual(r.status_code, 403)

    def test_review_flow_via_api(self):
        img = self.tmp / "data" / "p" / "2026-11-30" / "s_v01.png"
        make_png(img)
        img.with_suffix(".json").write_text(json.dumps({"engine": "qwen", "references": []}))
        path = "p/2026-11-30/s_v01.png"
        self.assertEqual(self.c.get("/api/results").json()[0]["status"], "unreviewed")
        self.assertEqual(self.c.post("/api/review", json={"path": path, "status": "rejected"}).json()["status"], "rejected")
        self.assertEqual(self.c.post("/api/review", json={"path": path, "status": "bogus"}).status_code, 400)
        self.assertEqual(self.c.get("/api/result-image", params={"path": path, "thumb_": 1}).status_code, 200)
        self.assertEqual(self.c.post("/api/qc", json={"path": path}).status_code, 400)  # keine Charakter-Referenz
        self.assertEqual(self.c.get("/api/result-image", params={"path": "../x.png"}).status_code, 400)


class UploadTests(unittest.TestCase):
    def setUp(self):
        import io
        self.io = io
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "ref").mkdir()
        self.c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                                                reference_dirs=[self.tmp / "ref"]), client=FakeClient()))

    def png(self):
        b = self.io.BytesIO()
        Image.new("RGB", (8, 8)).save(b, "PNG")
        return b.getvalue()

    def up(self, folder="Jessy Fraser", filename="a.png", data=None, idx=0):
        return self.c.post("/api/upload", params={"dir_index": idx, "folder": folder, "filename": filename},
                           content=self.png() if data is None else data)

    def test_folder_hyphen_and_no_overwrite(self):
        r1, r2 = self.up(), self.up()
        self.assertEqual(r1.json()["folder"], "Jessy-Fraser")
        self.assertNotEqual(r1.json()["file"], r2.json()["file"])
        self.assertEqual(len(list((self.tmp / "ref" / "Jessy-Fraser").glob("*.png"))), 2)
        self.assertEqual([r["folder"] for r in self.c.get("/api/refs").json()], ["ref/Jessy-Fraser"] * 2)

    def test_rejects_bad_input(self):
        self.assertEqual(self.up(data=b"nope").status_code, 400)
        self.assertEqual(self.up(filename="a.exe").status_code, 400)
        self.assertEqual(self.up(folder="../..").status_code, 400)
        self.assertEqual(self.up(idx=5).status_code, 400)
        self.assertFalse((self.tmp.parent / "x").exists())

    def test_path_traversal_in_names(self):
        r = self.up(folder="../../evil x", filename="../../p.png")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Path(r.json()["saved"]).resolve().is_relative_to((self.tmp / "ref").resolve()))


class PromoteTests(unittest.TestCase):
    def test_promote_copies_without_overwrite_or_approval(self):
        tmp = Path(tempfile.mkdtemp())
        refs = tmp / "orte"
        refs.mkdir()
        img = tmp / "data" / "p" / "2026-11-30" / "s_v01.png"
        make_png(img)
        img.with_suffix(".json").write_text(json.dumps({"engine": "flux2_9b", "references": []}))
        c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=tmp / "data", workflows_dir=ROOT / "workflows",
                                           reference_dirs=[refs]), client=FakeClient()))
        r1 = c.post("/api/promote", json={"path": "p/2026-11-30/s_v01.png"}).json()
        r2 = c.post("/api/promote", json={"path": "p/2026-11-30/s_v01.png"}).json()
        self.assertNotEqual(r1["saved"], r2["saved"])
        self.assertTrue((refs / "flux2_klein_9b").is_dir())
        self.assertEqual(len(list((refs / "flux2_klein_9b").glob("*.png"))), 2)
        self.assertEqual(c.get("/api/results").json()[0]["status"], "unreviewed")
        self.assertEqual(c.post("/api/promote", json={"path": "p/2026-11-30/s_v01.png", "dir_index": 3}).status_code, 400)


class JobTests(unittest.TestCase):
    def test_single_job_at_a_time(self):
        from no0bz_studio.jobs import JobManager
        done = []

        def run(req, prog, res):
            time.sleep(0.3)
            res({"path": "x"})
            done.append(req)
        jm = JobManager(run)
        jm.start("a", {})
        with self.assertRaises(StudioError):
            jm.start("b", {})
        time.sleep(0.6)
        self.assertEqual(jm.current["state"], "done")
        jm.start("c", {})
        time.sleep(0.5)
        self.assertEqual(done, ["a", "c"])


if __name__ == "__main__":
    unittest.main()
