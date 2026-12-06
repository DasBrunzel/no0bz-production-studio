import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from no0bz_production_studio import config_edit  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


class ConfigEditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.f = self.tmp / "local.toml"
        self.f.write_text('[comfyui]\ninstall_dir = ""\nhost = "127.0.0.1"\nport = 8188\n[paths]\ndata_dir = ""\nreference_dirs = []\n'
                          '[ui]\nport = 8765\n[python]\ninterpreter = ""\n')

    def test_update_roundtrip_backup_and_unknown_keys_kept(self):
        refs = self.tmp / "refs"
        refs.mkdir()
        out = config_edit.update({"ui_port": 9000, "reference_dirs": [str(refs)], "comfy_port": "8199"}, self.f)
        self.assertEqual((out["ui_port"], out["comfy_port"], out["reference_dirs"]), (9000, 8199, [refs.as_posix()]))  # gespeichert wird immer mit /
        data = tomllib.loads(self.f.read_text())
        self.assertEqual(data["python"]["interpreter"], "")  # unbekannte Abschnitte bleiben
        self.assertTrue((self.tmp / "local.toml.bak").is_file())

    def test_validation(self):
        for bad in ({"ui_port": 80}, {"ui_port": "abc"}, {"comfy_host": "evil.example"}, {"comfy_dir": str(self.tmp)},
                    {"comfy_dir": "relativ/pfad"}, {"reference_dirs": "nope"}, {"reference_dirs": [str(self.tmp / "gibtsnicht")]}):
            with self.assertRaises(StudioError, msg=str(bad)):
                config_edit.update(dict(bad), self.f) if not any(k == "reference_dirs" and isinstance(v, list) for k, v in bad.items()) \
                    else config_edit.update(dict(bad), self.f, create_dirs=False)
        # mit create_dirs wird ein fehlender Referenzordner angelegt
        new = self.tmp / "neu"
        config_edit.update({"reference_dirs": [str(new)]}, self.f, create_dirs=True)
        self.assertTrue(new.is_dir())


class ConfigApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.f = self.tmp / "local.toml"

        class C:
            def status(self):
                return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 2**33}]}

            def object_info(self):
                return {"UNETLoader": {"input": {"required": {"unet_name": [["a.safetensors", "b.gguf"], {}]}}},
                        "UpscaleModelLoader": {"input": {"required": {"model_name": ["COMBO", {"options": ["RealESRGAN_x2plus.pth"]}]}}}}
        self.c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows"),
                                       client=C(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "s.json"), config_file=self.f))

    def test_config_get_put_and_restart_guard(self):
        self.assertEqual(self.c.get("/api/config").json()["ui_port"], 8765)
        r = self.c.put("/api/config", json={"ui_port": 9100}).json()
        self.assertEqual((r["ui_port"], r["restart_needed"]), (9100, True))
        self.assertEqual(self.c.put("/api/config", json={"ui_port": 1}).status_code, 400)
        self.assertEqual(self.c.post("/api/restart", json={}).status_code, 400)  # ohne Bestaetigung nie neu starten

    def test_restart_refused_during_model_download(self):
        from unittest import mock
        from no0bz_production_studio.model_catalog import DownloadManager
        with mock.patch.object(DownloadManager, "busy", return_value=True), mock.patch("os.execv") as ex:
            r = self.c.post("/api/restart", json={"confirm": True})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Download", r.json()["detail"] if "detail" in r.json() else str(r.json()))
        ex.assert_not_called()

    def test_models_check(self):
        r = self.c.get("/api/models/check").json()
        self.assertEqual(r["known_files"], 3)
        self.assertNotIn("RealESRGAN_x2plus.pth", r["missing"])  # neues COMBO-Format wird erkannt
        self.assertIn("qwen.multiref.1", [w["id"] for w in r["workflows"]])
        self.assertTrue(r["missing"])  # nur a.safetensors/b.gguf bekannt


if __name__ == "__main__":
    unittest.main()
