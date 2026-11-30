import hashlib
import io
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from no0bz_production_studio import model_catalog as mc  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


class FakeResp(io.BytesIO):
    def __init__(self, data, delay=0.0):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}
        self._delay = delay

    def read(self, n=-1):
        if self._delay:
            time.sleep(self._delay)
        return super().read(n)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeOpener:
    def __init__(self, data, delay=0.0):
        self.data, self.delay = data, delay

    def open(self, req, timeout=0):
        return FakeResp(self.data, self.delay)


def wait(dm, t=5):
    end = time.time() + t
    while time.time() < end and dm.busy():
        time.sleep(0.02)


class CatalogFileTests(unittest.TestCase):
    def test_catalog_covers_all_workflow_models_with_sources(self):
        import json
        cat = {e["file"]: e for e in mc.load_catalog()}
        manifest = json.loads((ROOT / "workflows" / "manifest.json").read_text("utf-8"))
        used = {m for w in manifest["workflows"] for m in w["models"]}
        self.assertEqual(used - set(cat), set())
        for e in cat.values():
            if e["kind"] != "manual":
                self.assertTrue(mc.allowed_url(e["url"], start=True), e["file"])
                self.assertEqual(len(e["sha256"]), 64, e["file"])
                self.assertGreater(e["size"], 1000)

    def test_url_rules(self):
        self.assertTrue(mc.allowed_url("https://huggingface.co/a/b/resolve/main/x", start=True))
        self.assertTrue(mc.allowed_url("https://cdn-lfs.hf.co/x"))
        self.assertTrue(mc.allowed_url("https://objects.githubusercontent.com/x"))
        for bad in ("http://huggingface.co/x", "https://civitai.com/x", "https://huggingface.co.evil.de/x",
                    "https://user@huggingface.co/x", "https://evilhuggingface.co/x"):
            self.assertFalse(mc.allowed_url(bad, start=True) or mc.allowed_url(bad), bad)

    def test_extra_paths_parser(self):
        y = Path(tempfile.mkdtemp()) / "extra.yaml"
        y.write_text("a:\n    base_path: /data/models/\n    vae: vae\n    unet: |\n        unet\n        diffusion_models\n")
        p = mc.parse_extra_paths(y)
        self.assertEqual(p["vae"], [Path("/data/models/vae")])
        self.assertEqual(p["unet"], [Path("/data/models/unet"), Path("/data/models/diffusion_models")])


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = b"abc" * 1000
        self.entry = {"file": "m.safetensors", "kind": "hf", "folder": "vae", "url": "https://huggingface.co/x/y/resolve/main/m.safetensors",
                      "size": len(self.data), "sha256": hashlib.sha256(self.data).hexdigest()}

    def test_download_verifies_and_never_overwrites(self):
        dm = mc.DownloadManager()
        dm.start(self.entry, self.tmp / "vae", opener=FakeOpener(self.data))
        wait(dm)
        self.assertEqual(dm.state["state"], "done")
        self.assertEqual((self.tmp / "vae" / "m.safetensors").read_bytes(), self.data)
        self.assertFalse(list((self.tmp / "vae").glob("*.part")))
        with self.assertRaises(StudioError):
            dm.start(self.entry, self.tmp / "vae", opener=FakeOpener(self.data))  # existiert schon

    def test_wrong_checksum_discards_file(self):
        dm = mc.DownloadManager()
        dm.start({**self.entry, "sha256": "0" * 64}, self.tmp / "vae", opener=FakeOpener(self.data))
        wait(dm)
        self.assertEqual(dm.state["state"], "error")
        self.assertIn("Pruefsumme", dm.state["error"])
        self.assertEqual(list((self.tmp / "vae").iterdir()), [])

    def test_cancel_and_single_download(self):
        dm = mc.DownloadManager()
        big = {**self.entry, "size": 5 * 2**20, "sha256": ""}
        dm.start(big, self.tmp / "vae", opener=FakeOpener(b"x" * (5 * 2**20), delay=0.2))
        with self.assertRaises(StudioError):
            dm.start({**big, "file": "n.safetensors"}, self.tmp / "vae", opener=FakeOpener(b""))
        self.assertTrue(dm.cancel())
        wait(dm)
        self.assertEqual(dm.state["state"], "cancelled")
        self.assertEqual(list((self.tmp / "vae").iterdir()), [])

    def test_manual_and_foreign_sources_refused(self):
        dm = mc.DownloadManager()
        with self.assertRaises(StudioError):
            dm.start({"file": "c.safetensors", "kind": "manual", "folder": "loras"}, self.tmp)
        with self.assertRaises(StudioError):
            dm.start({**self.entry, "url": "https://civitai.com/api/download/models/1"}, self.tmp)

    def test_insufficient_disk_space(self):
        dm = mc.DownloadManager()
        with self.assertRaises(StudioError):
            dm.start({**self.entry, "size": 10**18}, self.tmp / "vae")


class CatalogApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        comfy = self.tmp / "ComfyUI"
        (comfy / "models" / "vae").mkdir(parents=True)
        (comfy / "main.py").write_text("")
        (comfy / "models" / "vae" / "flux2-vae.safetensors").write_bytes(b"x" * 10)
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows", comfy_dir=comfy)
        self.c = TestClient(create_app(s, client=type("C", (), {"status": lambda self: (_ for _ in ()).throw(StudioError("aus"))})(),
                                       settings_store=SettingsStore(self.tmp / "st.json"), cache_dir=self.tmp / "cache",
                                       config_file=self.tmp / "local.toml"))

    def test_catalog_status_and_download_guards(self):
        d = self.c.get("/api/models/catalog").json()
        by = {m["file"]: m for m in d["models"]}
        self.assertTrue(by["flux2-vae.safetensors"]["installed"])
        self.assertFalse(by["flux2-vae.safetensors"]["size_matches"])  # absichtlich falsche Groesse
        self.assertFalse(by["qwen_3_4b.safetensors"]["installed"])
        self.assertTrue(by["CIV_RealSkin__RealSkin.safetensors"]["manual"])
        self.assertGreater(d["missing_gb"], 50)
        self.assertEqual(self.c.post("/api/models/download", json={"file": "qwen_3_4b.safetensors"}).status_code, 400)  # ohne confirm
        self.assertEqual(self.c.post("/api/models/download", json={"file": "gibtsnicht", "confirm": True}).status_code, 400)
        self.assertEqual(self.c.post("/api/models/download", json={"file": "CIV_RealSkin__RealSkin.safetensors", "confirm": True}).status_code, 400)
        self.assertEqual(self.c.post("/api/models/download", json={"file": "flux2-vae.safetensors", "confirm": True}).status_code, 400)  # existiert
        self.assertEqual(self.c.get("/api/models/download").json()["state"], "idle")
        self.assertEqual(self.c.post("/api/models/download/cancel").status_code, 400)


if __name__ == "__main__":
    unittest.main()
