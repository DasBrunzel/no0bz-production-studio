import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import config, modules  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


def png(p: Path):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (16, 16)).save(p)


class FakeClient:
    def status(self):
        return {"system": {"comfyui_version": "x"}, "devices": [{"name": "G", "vram_free": 2**30, "vram_total": 8 * 2**30}]}


class ModuleTests(unittest.TestCase):
    def test_discovery_and_flags(self):
        mods = {m["id"]: m for m in modules.discover()}
        self.assertEqual(set(mods), {"reference", "character", "system"})
        self.assertEqual((mods["reference"]["status"], mods["character"]["status"]), ("active", "coming"))
        self.assertTrue(all(m["enabled"] for m in mods.values()))
        off = {m["id"]: m for m in modules.discover(disabled=("reference",))}
        self.assertFalse(off["reference"]["enabled"])
        self.assertEqual([m["id"] for m in modules.discover()], ["reference", "character", "system"])  # nach order sortiert
        self.assertTrue(all("pages" in m for m in mods.values()))
        self.assertFalse(any(k.startswith("_") for m in modules.public(modules.discover()) for k in m))

    def test_only_active_enabled_modules_register(self):
        calls = []
        mods = [{"id": "a", "status": "active", "enabled": True, "_register": lambda app, ctx: calls.append("a")},
                {"id": "b", "status": "active", "enabled": False, "_register": lambda app, ctx: calls.append("b")},
                {"id": "c", "status": "coming", "enabled": True, "_register": lambda app, ctx: calls.append("c")}]
        modules.register_all(None, None, mods)
        self.assertEqual(calls, ["a"])

    def test_config_defaults_and_parse(self):
        self.assertFalse(Settings().nsfw_real_photos)
        f = Path(tempfile.mkdtemp()) / "l.toml"
        f.write_text('[content]\nnsfw_real_photos = true\n[modules]\ndisabled = ["character"]\n')
        s = config.load_settings(f)
        self.assertTrue(s.nsfw_real_photos)
        self.assertEqual(s.disabled_modules, ["character"])
        f.write_text("[ui]\nport = 9000\n")
        self.assertFalse(config.load_settings(f).nsfw_real_photos)  # Standard aus
        ex = (ROOT / "config" / "local.example.toml").read_text()
        self.assertIn("nsfw_real_photos = false", ex)


class ContentRulesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        ref = self.tmp / "ref"
        png(ref / "Real" / "r.png")
        png(ref / "Fiktiv" / "f.png")
        (ref / "Fiktiv" / "card.json").write_text(json.dumps({"origin": "fictional"}))
        png(ref / "Ort" / "o.png")
        self.s = Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                          reference_dirs=[ref], comfy_dir=self.tmp / "nix")
        self.c = self._client(self.s)

    def _client(self, s):
        return TestClient(create_app(s, client=FakeClient(), settings_store=SettingsStore(self.tmp / f"st{id(s)}.json"),
                                     cache_dir=self.tmp / "cache", config_file=self.tmp / "local.toml"))

    def ids(self, c=None):
        return {r["file"]: r["id"] for r in (c or self.c).get("/api/refs").json()}

    def body(self, ref, scene="Standing in a kitchen.", nsfw=False, role="character"):
        return {"scene": scene, "engine": "qwen", "nsfw": nsfw, "refs": [{"id": self.ids()[ref], "role": role}]}

    def test_status_and_modules_endpoint(self):
        self.assertEqual(self.c.get("/api/status").json()["content"], {"nsfw_real_photos": False})
        self.assertEqual([m["id"] for m in self.c.get("/api/modules").json()], ["reference", "character", "system"])

    def test_nsfw_blocked_with_real_photo_refs_by_default(self):
        r = self.c.post("/api/preview", json=self.body("r", nsfw=True))
        self.assertEqual(r.status_code, 400)
        self.assertIn("gesperrt", r.json()["detail"])
        self.assertIn("nsfw_real_photos", r.json()["detail"])
        self.assertEqual(self.c.post("/api/generate", json=self.body("r", nsfw=True)).status_code, 400)
        # Wortliste greift auch ohne Haken
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", scene="a nude person")).status_code, 400)
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", scene="Eine nackte Person")).status_code, 400)

    def test_allowed_cases(self):
        self.assertEqual(self.c.post("/api/preview", json=self.body("r")).status_code, 200)                 # ohne NSFW
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", nsfw=True)).status_code, 200)       # erfundene Figur
        self.assertEqual(self.c.post("/api/preview", json=self.body("o", nsfw=True, role="location")).status_code, 200)  # kein Personen-Referenz
        ok = self._client(Settings(**{**self.s.__dict__, "nsfw_real_photos": True}))
        b = self.body("r", nsfw=True)
        b["refs"][0]["id"] = self.ids(ok)["r"]
        self.assertEqual(ok.post("/api/preview", json=b).status_code, 200)                                  # Schalter bewusst an

    def test_origin_defaults_and_overrides(self):
        d = self.c.get("/api/card", params={"key": "0/Real"}).json()
        self.assertEqual((d["fields"]["origin"], d["fields"]["origin_effective"]), ("", "real_photo"))  # ohne Angabe vorsichtig
        self.c.put("/api/card", json={"key": "0/Real", "fields": {"origin": "fictional"}})
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", nsfw=True)).status_code, 200)
        self.c.put("/api/card-image-info", json={"key": "0/Real", "filename": "r.png", "fields": {"origin": "real_photo"}})
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", nsfw=True)).status_code, 400)  # Bildangabe schlaegt Karte
        self.assertEqual(self.c.put("/api/card", json={"key": "0/Real", "fields": {"origin": "egal"}}).status_code, 400)
        cards = {c["key"]: c for c in self.c.get("/api/cards").json()}
        self.assertEqual(cards["0/Fiktiv"]["origin"], "fictional")

    def test_minimum_age_18(self):
        for bad in ("17", "16 Jahre", "Kind", "Teenager", "jugendlich", "child", "12-15"):
            self.assertEqual(self.c.put("/api/card", json={"key": "0/Real", "fields": {"age": bad}}).status_code, 400, bad)
        for ok in ("18", "ca. 30", "Mitte 20", "45 Jahre", "", "18-25"):
            self.assertEqual(self.c.put("/api/card", json={"key": "0/Real", "fields": {"age": ok}}).status_code, 200, ok)
        self.assertEqual(self.c.post("/api/card-create", json={"name": "Neu", "category": "Charakter", "fields": {"age": "16"}}).status_code, 400)
        self.assertFalse((self.tmp / "ref" / "Neu").exists())  # nichts angelegt

    def test_promote_inherits_origin(self):
        res = self.tmp / "d" / "p" / "2026-11-30"
        png(res / "a_v01.png")
        (res / "a_v01.json").write_text(json.dumps({"engine": "qwen", "references": [
            {"role": "character", "file": str(self.tmp / "ref" / "Real" / "r.png")}]}))
        png(res / "b_v01.png")
        (res / "b_v01.json").write_text(json.dumps({"engine": "qwen", "references": []}))
        (self.tmp / "ref2").mkdir(exist_ok=True)
        for name, want in (("a_v01", "real_photo"), ("b_v01", "fictional")):
            r = self.c.post("/api/promote", json={"path": f"p/2026-11-30/{name}.png", "name": "Test", "category": "Charakter"}).json()
            info = json.loads(Path(r["saved"]).with_suffix(".info.json").read_text())
            self.assertEqual(info["origin"], want, name)

    def test_nsfw_flag_is_recorded_for_allowed_requests(self):
        from no0bz_production_studio.engine import GenerationRequest
        self.assertTrue(hasattr(GenerationRequest("x", []), "nsfw"))


if __name__ == "__main__":
    unittest.main()
