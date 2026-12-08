import io
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from no0bz_production_studio import hf_token, model_catalog as mc, model_copy as cp  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402

TOKEN = "hf_abcdefghijklmnop1234"


def comfy(base: Path, files: dict[str, bytes]) -> Path:
    (base / "models").mkdir(parents=True)
    (base / "main.py").write_text("")
    for rel, data in files.items():
        p = base / "models" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return base


def wait(m, t=10):
    end = time.time() + t
    while time.time() < end and m.busy():
        time.sleep(0.02)


class TokenTests(unittest.TestCase):
    def setUp(self):
        self.f = Path(tempfile.mkdtemp()) / "t.json"
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        for n in hf_token.ENV_NAMES:
            os.environ.pop(n, None)

    def tearDown(self):
        self.env.stop()

    def test_roundtrip_and_no_secret_in_status(self):
        self.assertFalse(hf_token.status(self.f)["set"])
        hf_token.save(f"  {TOKEN} ", self.f)
        self.assertEqual(hf_token.get(self.f), TOKEN)
        st = hf_token.status(self.f)
        self.assertTrue(st["set"])
        self.assertNotIn(TOKEN, json.dumps(st))
        self.assertTrue(st["hint"].endswith("1234"))
        hf_token.clear(self.f)
        self.assertIsNone(hf_token.get(self.f))

    def test_rejects_bad_tokens(self):
        for bad in ("", "abc", "hf_", "hf_ with space 123456", "xx_abcdefghijkl", "hf_abc\ndef12345"):
            with self.assertRaises(StudioError):
                hf_token.save(bad, self.f)
        self.assertFalse(self.f.exists())

    def test_env_fallback(self):
        os.environ["HF_TOKEN"] = TOKEN
        self.assertEqual(hf_token.get(self.f), TOKEN)
        self.assertEqual(hf_token.status(self.f)["source"], "env")


class CustomEntryTests(unittest.TestCase):
    def test_accepts_hf_file_links_and_normalises_blob(self):
        e = mc.custom_entry("https://huggingface.co/a/b/blob/main/sub/y.safetensors?download=true", "loras")
        self.assertEqual((e["file"], e["folder"]), ("y.safetensors", "loras"))
        self.assertEqual(e["url"], "https://huggingface.co/a/b/resolve/main/sub/y.safetensors")
        self.assertEqual(e["sha256"], "")

    def test_rejects_foreign_hosts_pickles_and_odd_input(self):
        ok = "https://huggingface.co/a/b/resolve/main/y.safetensors"
        for url in ("http://huggingface.co/a/b/resolve/main/y.safetensors", "https://evil.com/a/b/resolve/main/y.safetensors",
                    "https://huggingface.co.evil.com/a/b/resolve/main/y.safetensors", "https://u:p@huggingface.co/a/b/resolve/main/y.safetensors",
                    "https://huggingface.co/a/b/tree/main", "https://huggingface.co/a/b/resolve/main/y.ckpt", "https://huggingface.co/a/b/resolve/main/y.pt"):
            with self.assertRaises(StudioError, msg=url):
                mc.custom_entry(url, "loras")
        with self.assertRaises(StudioError):
            mc.custom_entry(ok, "../../etc")
        with self.assertRaises(StudioError):
            mc.custom_entry(ok, "loras", file="..\\x.safetensors")
        with self.assertRaises(StudioError):
            mc.custom_entry(ok, "loras", file="../x.safetensors")


class Resp(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Spy:
    def __init__(self, data=b"x" * 100):
        self.data, self.reqs = data, []

    def open(self, req, timeout=0):
        self.reqs.append(req)
        return Resp(self.data)


class TokenDownloadTests(unittest.TestCase):
    def run_dl(self, url, token):
        tmp = Path(tempfile.mkdtemp())
        spy = Spy()
        dm = mc.DownloadManager(token_fn=lambda: token)
        dm.start({"file": "m.safetensors", "url": url, "size": 100, "kind": "x"}, tmp, opener=spy)
        wait(dm)
        self.assertEqual(dm.state["state"], "done", dm.state)
        return spy.reqs[0], dm

    def test_token_only_to_huggingface(self):
        req, dm = self.run_dl("https://huggingface.co/a/b/resolve/main/m.safetensors", TOKEN)
        self.assertEqual(req.get_header("Authorization"), f"Bearer {TOKEN}")
        self.assertTrue(dm.state["with_token"])
        self.assertNotIn(TOKEN, json.dumps(dm.state))

    def test_no_token_for_github_or_without_token(self):
        req, _ = self.run_dl("https://github.com/a/b/releases/download/v1/m.safetensors", TOKEN)
        self.assertIsNone(req.get_header("Authorization"))
        req, _ = self.run_dl("https://huggingface.co/a/b/resolve/main/m.safetensors", None)
        self.assertIsNone(req.get_header("Authorization"))

    def test_redirect_to_cdn_drops_authorization(self):
        h = mc._SafeRedirect()
        old = urllib.request.Request("https://huggingface.co/a/b/resolve/main/m.safetensors", headers={"Authorization": f"Bearer {TOKEN}"})
        new = h.redirect_request(old, None, 302, "Found", {}, "https://cdn-lfs.hf.co/x/y?sig=1")
        self.assertIsNone(new.get_header("Authorization"))
        self.assertNotIn("Authorization", {k.title() for k in new.unredirected_hdrs})
        same = h.redirect_request(old, None, 302, "Found", {}, "https://huggingface.co/other")
        self.assertEqual(same.get_header("Authorization"), f"Bearer {TOKEN}")
        with self.assertRaises(StudioError):
            h.redirect_request(old, None, 302, "Found", {}, "https://evil.example/x")


class CopyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = comfy(self.tmp / "srcComfy", {"loras/a.safetensors": b"A" * 50, "loras/sub/b.safetensors": b"B" * 70,
                                                 "vae/v.safetensors": b"V" * 30, "vae/v2.safetensors": b"2" * 31,
                                                 "loras/readme.txt": b"nein", "configs/c.safetensors": b"c"})
        self.dst = comfy(self.tmp / "dstComfy", {"vae/v.safetensors": b"V" * 30, "vae/v2.safetensors": b"x" * 5})

    def test_scan_statuses_and_ignored_files(self):
        plan = cp.scan(self.src, self.dst)
        st = {(i["folder"], i["rel"]): i["status"] for i in plan["items"]}
        self.assertEqual(st, {("loras", "a.safetensors"): "new", ("loras", "sub/b.safetensors"): "new",
                              ("vae", "v.safetensors"): "exists", ("vae", "v2.safetensors"): "differs"})
        self.assertEqual(plan["new_count"], 2)
        self.assertEqual(plan["new_bytes"], 120)

    def test_scan_accepts_models_folder_and_rejects_bad_sources(self):
        self.assertEqual(cp.scan(self.src / "models", self.dst)["new_count"], 2)
        with self.assertRaises(StudioError):
            cp.scan(self.tmp / "gibtsnicht", self.dst)
        with self.assertRaises(StudioError):
            cp.scan(self.tmp, self.dst)  # kein models-Ordner
        with self.assertRaises(StudioError):
            cp.scan(self.dst, self.dst)  # Quelle = Ziel
        with self.assertRaises(StudioError):
            cp.scan(self.src, None)

    def test_extra_model_paths_in_target_count_as_existing(self):
        shared = self.tmp / "shared" / "loras"
        shared.mkdir(parents=True)
        (shared / "a.safetensors").write_bytes(b"A" * 50)
        (self.dst / "extra_model_paths.yaml").write_text(f"x:\n    base_path: {(self.tmp / 'shared').as_posix()}\n    loras: loras\n")
        plan = cp.scan(self.src, self.dst)
        by = {i["rel"]: i["status"] for i in plan["items"] if i["folder"] == "loras"}
        self.assertEqual(by["a.safetensors"], "exists")

    def test_copy_is_real_verified_and_never_overwrites(self):
        plan = cp.scan(self.src, self.dst)
        m = cp.CopyManager()
        sel = [{"folder": i["folder"], "rel": i["rel"]} for i in plan["items"]]  # auch vorhandene gewaehlt: werden ignoriert
        m.start(plan, sel)
        wait(m)
        self.assertEqual(m.state["state"], "done", m.state)
        self.assertEqual(len(m.state["copied"]), 2)
        out = self.dst / "models" / "loras"
        self.assertEqual((out / "a.safetensors").read_bytes(), b"A" * 50)
        self.assertEqual((out / "sub" / "b.safetensors").read_bytes(), b"B" * 70)
        self.assertFalse((out / "a.safetensors").is_symlink())
        self.assertFalse(os.path.samefile(out / "a.safetensors", self.src / "models" / "loras" / "a.safetensors"))  # keine Hardlink-Verknuepfung
        self.assertEqual((self.dst / "models" / "vae" / "v2.safetensors").read_bytes(), b"x" * 5)  # Abweichende bleibt unberuehrt
        self.assertEqual(list(self.dst.rglob("*.part")), [])
        self.assertEqual((self.src / "models" / "loras" / "a.safetensors").read_bytes(), b"A" * 50)  # Quelle unveraendert

    def test_only_scanned_entries_can_be_selected(self):
        plan = cp.scan(self.src, self.dst)
        m = cp.CopyManager()
        with self.assertRaises(StudioError):
            m.start(plan, [{"folder": "loras", "rel": "../../../etc/passwd"}])
        with self.assertRaises(StudioError):
            m.start(plan, [{"folder": "vae", "rel": "v.safetensors"}])  # existiert schon

    def test_not_enough_space_is_refused(self):
        plan = cp.scan(self.src, self.dst)
        with mock.patch.object(cp, "free_bytes", return_value=10):
            with self.assertRaises(StudioError):
                cp.CopyManager().start(plan, [{"folder": "loras", "rel": "a.safetensors"}])

    def test_cancel_removes_partial_file_and_keeps_finished_ones(self):
        big = self.src / "models" / "loras" / "z_big.safetensors"
        big.write_bytes(b"Z" * (40 << 20))
        plan = cp.scan(self.src, self.dst)
        m = cp.CopyManager()
        real = cp.CHUNK
        with mock.patch.object(cp, "CHUNK", 1 << 20):
            m.start(plan, [{"folder": i["folder"], "rel": i["rel"]} for i in plan["items"] if i["status"] == "new"])
            while m.busy() and m.state["done"] < 10 << 20:
                time.sleep(0.001)
            m.cancel()
            wait(m)
        self.assertEqual(real, 8 << 20)
        self.assertIn(m.state["state"], ("cancelled", "done"))
        self.assertEqual(list(self.dst.rglob("*.part")), [])
        if m.state["state"] == "cancelled":
            self.assertFalse((self.dst / "models" / "loras" / "z_big.safetensors").exists())

    def test_detects_corrupted_copy(self):
        plan = cp.scan(self.src, self.dst)
        m = cp.CopyManager()
        real = cp._sha256
        with mock.patch.object(cp, "_sha256", lambda *a, **k: "0" * 64):
            m.start(plan, [{"folder": "loras", "rel": "a.safetensors"}])
            wait(m)
        self.assertEqual(m.state["state"], "error")
        self.assertFalse((self.dst / "models" / "loras" / "a.safetensors").exists())
        self.assertEqual(list(self.dst.rglob("*.part")), [])
        self.assertTrue(callable(real))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.dst = comfy(self.tmp / "dst", {})
        self.src = comfy(self.tmp / "src", {"loras/a.safetensors": b"A" * 50})
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", comfy_dir=self.dst)
        self.tokfile = self.tmp / "tok.json"
        self.patch = mock.patch.object(hf_token, "FILE", self.tokfile)
        self.patch.start()
        self.c = TestClient(create_app(s, client=type("C", (), {"status": lambda self: (_ for _ in ()).throw(StudioError("aus"))})(),
                                       settings_store=SettingsStore(self.tmp / "st.json"), cache_dir=self.tmp / "cache",
                                       config_file=self.tmp / "local.toml"))

    def tearDown(self):
        self.patch.stop()

    def test_token_endpoints_never_return_the_token(self):
        self.assertFalse(self.c.get("/api/models/hf-token").json()["set"])
        self.assertEqual(self.c.put("/api/models/hf-token", json={"token": "kaputt"}).status_code, 400)
        r = self.c.put("/api/models/hf-token", json={"token": TOKEN})
        self.assertTrue(r.json()["set"])
        self.assertNotIn(TOKEN, r.text)
        self.assertNotIn(TOKEN, self.c.get("/api/models/hf-token").text)
        self.assertNotIn(TOKEN, self.c.get("/api/settings").text)
        self.assertFalse(self.c.delete("/api/models/hf-token").json()["set"])
        self.assertFalse(self.tokfile.exists())

    def test_custom_download_guards(self):
        post = lambda **b: self.c.post("/api/models/download", json={"confirm": True, **b}).status_code  # noqa: E731
        self.assertEqual(post(url="https://evil.com/a/b/resolve/main/x.safetensors", folder="loras"), 400)
        self.assertEqual(post(url="https://huggingface.co/a/b/resolve/main/x.ckpt", folder="loras"), 400)
        self.assertEqual(post(url="https://huggingface.co/a/b/resolve/main/x.safetensors", folder="..\\.."), 400)
        self.assertEqual(self.c.post("/api/models/download", json={"url": "https://huggingface.co/a/b/resolve/main/x.safetensors", "folder": "loras"}).status_code, 400)
        self.assertEqual(self.c.get("/api/models/download").json()["state"], "idle")

    def test_copy_flow(self):
        r = self.c.post("/api/models/copy/scan", json={"source": str(self.src)})
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual(d["new_count"], 1)
        self.assertNotIn("path", d["items"][0])  # keine absoluten Quellpfade zurueck
        sel = [{"folder": "loras", "rel": "a.safetensors"}]
        self.assertEqual(self.c.post("/api/models/copy", json={"source": str(self.src), "items": sel}).status_code, 400)  # ohne confirm
        self.assertEqual(self.c.post("/api/models/copy/cancel").status_code, 400)
        self.assertEqual(self.c.post("/api/models/copy", json={"source": str(self.src), "items": [], "confirm": True}).status_code, 400)
        r = self.c.post("/api/models/copy", json={"source": str(self.src), "items": sel, "confirm": True})
        self.assertEqual(r.status_code, 200, r.text)
        end = time.time() + 10
        while time.time() < end and self.c.get("/api/models/copy").json()["state"] == "running":
            time.sleep(0.02)
        st = self.c.get("/api/models/copy").json()
        self.assertEqual(st["state"], "done", st)
        self.assertEqual((self.dst / "models" / "loras" / "a.safetensors").read_bytes(), b"A" * 50)
        self.assertEqual(self.c.post("/api/models/copy/scan", json={"source": str(self.src)}).json()["new_count"], 0)


if __name__ == "__main__":
    unittest.main()
