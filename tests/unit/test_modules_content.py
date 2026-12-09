import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio import config, modules, content_policy as cp  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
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
        self.assertEqual(set(mods), {"home", "reference", "character", "character_youth", "video", "props", "locations", "t2i", "system"})
        self.assertEqual((mods["reference"]["status"], mods["character"]["status"], mods["character_youth"]["status"]), ("active", "active", "active"))
        self.assertFalse(mods["character"]["generates"] and mods["character_youth"]["generates"])  # nur Oberflaeche, erzeugen nicht
        self.assertEqual(mods["reference"]["policy"]["content"], "mixed")
        self.assertEqual(mods["character"]["policy"], {"content": "adult", "min_age": 18})
        self.assertEqual(mods["character"]["youth_module"], "character_youth")
        self.assertEqual(mods["character_youth"]["policy"]["content"], "sfw_only")
        self.assertTrue(all(m["enabled"] for m in mods.values()))
        off = {m["id"]: m for m in modules.discover(disabled=("reference",))}
        self.assertFalse(off["reference"]["enabled"])
        self.assertEqual([m["id"] for m in modules.discover()], ["home", "reference", "character", "character_youth", "video", "props", "locations", "t2i", "system"])  # nach order sortiert
        self.assertTrue(all("pages" in m for m in mods.values()))
        self.assertFalse(any(k.startswith("_") for m in modules.public(modules.discover()) for k in m))

    def test_only_active_enabled_modules_register(self):
        calls = []
        mods = [{"id": "a", "status": "active", "enabled": True, "_register": lambda app, ctx: calls.append("a")},
                {"id": "b", "status": "active", "enabled": False, "_register": lambda app, ctx: calls.append("b")},
                {"id": "c", "status": "coming", "enabled": True, "_register": lambda app, ctx: calls.append("c")}]
        modules.register_all(None, None, mods)
        self.assertEqual(calls, ["a"])

    def test_config_has_no_nsfw_switch_anymore(self):
        self.assertFalse(hasattr(Settings(), "nsfw_real_photos"))
        f = Path(tempfile.mkdtemp()) / "l.toml"
        f.write_text('[content]\nnsfw_real_photos = true\n[modules]\ndisabled = ["character"]\n')
        s = config.load_settings(f)                       # alter Eintrag wird ignoriert, schaltet nichts frei
        self.assertFalse(hasattr(s, "nsfw_real_photos"))
        self.assertEqual(s.disabled_modules, ["character"])
        self.assertNotIn("nsfw_real_photos", (ROOT / "config" / "local.example.toml").read_text())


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

    def body(self, ref, scene="Standing in a kitchen.", nsfw=False, role="character", workflow=None):
        b = {"scene": scene, "engine": "qwen", "nsfw": nsfw, "refs": [{"id": self.ids()[ref], "role": role}]}
        if workflow:
            b["workflow_id"] = workflow
        return b

    def age(self, key, age, **extra):
        return self.c.put("/api/card", json={"key": key, "fields": {"age": age, **extra}})

    def test_status_and_modules_endpoint(self):
        self.assertEqual(self.c.get("/api/status").json()["content"], {"adult_content": "fictional_adults_only", "real_photos": "never"})
        self.assertEqual([m["id"] for m in self.c.get("/api/modules").json()], ["home", "reference", "character", "character_youth", "video", "props", "locations", "t2i", "system"])

    def test_nsfw_blocked_with_real_photo_refs_by_default(self):
        self.age("0/Real", "30")
        r = self.c.post("/api/preview", json=self.body("r", nsfw=True))
        self.assertEqual(r.status_code, 400)
        self.assertIn("Foto-Referenzen realer Personen", r.json()["detail"])
        self.assertNotIn("config/local.toml", r.json()["detail"])      # es gibt keinen Schalter mehr
        self.assertEqual(self.c.post("/api/generate", json=self.body("r", nsfw=True)).status_code, 400)
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", scene="a nude person")).status_code, 400)
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", scene="Eine nackte Person")).status_code, 400)

    def test_nsfw_needs_explicit_adult_people(self):
        # Alter nicht angegeben -> gesperrt, auch bei erfundener Figur
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", nsfw=True)).status_code, 400)
        # ohne Personen-Referenz (nur Ort) -> gesperrt, weil kein Alter festgelegt ist
        self.assertEqual(self.c.post("/api/preview", json=self.body("o", nsfw=True, role="location")).status_code, 400)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "a nude person", "engine": "flux2"}).status_code, 400)  # Text allein
        self.age("0/Fiktiv", "27")
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", nsfw=True)).status_code, 200)

    def test_allowed_cases(self):
        self.age("0/Real", "30")
        self.age("0/Fiktiv", "30")
        self.assertEqual(self.c.post("/api/preview", json=self.body("r")).status_code, 200)                 # ohne NSFW
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", nsfw=True)).status_code, 200)       # erfundene Erwachsene
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", nsfw=True)).status_code, 400)    # Foto einer realen Person: nie

    def test_sexual_terms_with_minor_hints_always_blocked(self):
        self.age("0/Fiktiv", "30")
        for scene in ("a nude schoolgirl", "nackt, ein junges Maedchen", "explicit scene with a teen", "sexy little girl", "nude kid", "lolita nude"):
            r = self.c.post("/api/preview", json=self.body("f", scene=scene, nsfw=True))
            self.assertEqual(r.status_code, 400, scene)
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene="A child plays in a garden.")).status_code, 200)

    def test_origin_defaults_and_overrides(self):
        d = self.c.get("/api/card", params={"key": "0/Real"}).json()
        self.assertEqual((d["fields"]["origin"], d["fields"]["origin_effective"]), ("", "real_photo"))
        self.age("0/Real", "30", origin="fictional")
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", nsfw=True)).status_code, 200)
        self.c.put("/api/card-image-info", json={"key": "0/Real", "filename": "r.png", "fields": {"origin": "real_photo"}})
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", nsfw=True)).status_code, 400)  # Bildangabe schlaegt Karte
        self.assertEqual(self.c.put("/api/card", json={"key": "0/Real", "fields": {"origin": "egal"}}).status_code, 400)
        cards = {c["key"]: c for c in self.c.get("/api/cards").json()}
        self.assertEqual(cards["0/Fiktiv"]["origin"], "fictional")

    def test_age_decides_the_mode_and_minors_never_real_photos(self):
        for age, mode in (("30", "adult"), ("18", "adult"), ("ca. 45", "adult"), ("17", "minor"), ("16 Jahre", "minor"), ("Kind", "minor"),
                          ("Teenager", "minor"), ("12-15", "minor"), ("", "unspecified")):
            r = self.age("0/Real", age)
            self.assertEqual(r.status_code, 200, age)
            self.assertEqual(r.json()["fields"]["age_mode"], mode, age)
        r = self.age("0/Real", "14").json()["fields"]        # KEIN Automatismus: Herkunft bleibt wie eingetragen
        self.assertEqual((r["origin"], r["origin_effective"]), ("", "real_photo"))
        self.assertEqual(self.age("0/Real", "14", origin="real_photo").status_code, 400)  # keine Fotos realer Kinder
        self.assertEqual(self.age("0/Real", "40", origin="real_photo").status_code, 200)
        self.assertEqual(self.c.post("/api/card-create", json={"name": "Kleine Figur", "category": "Charakter",
                                                                "fields": {"age": "9", "origin": "fictional"}}).status_code, 200)
        self.assertEqual(self.c.post("/api/card-create", json={"name": "X", "category": "Charakter",
                                                                "fields": {"age": "9", "origin": "real_photo"}}).status_code, 400)
        self.assertFalse((self.tmp / "ref" / "X").exists())

    def test_minor_cards_block_everything_not_vetted(self):
        self.age("0/Fiktiv", "12")                                  # origin ist schon fictional
        r = self.c.post("/api/preview", json=self.body("f", nsfw=True))
        self.assertEqual(r.status_code, 400)
        self.assertIn("Kinder-/Jugend", r.json()["detail"])
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene="a nude child")).status_code, 400)
        # auch SFW: Workflow muss youth_safe sein, und keiner ist es (Standard: gesperrt)
        r = self.c.post("/api/preview", json=self.body("f", scene="A child plays in a garden."))
        self.assertEqual(r.status_code, 400)
        self.assertIn("youth_safe", r.json()["detail"])
        # Herkunft nicht ausdruecklich gesetzt -> ebenfalls gesperrt
        self.age("0/Real", "12")
        r = self.c.post("/api/preview", json=self.body("r", scene="A child plays."))
        self.assertEqual(r.status_code, 400)

    def test_swimwear_and_undress_rules(self):
        self.age("0/Fiktiv", "30", origin="fictional")
        self.age("0/Real", "30")                                   # Foto einer realen Person (Herkunft nicht gesetzt)
        for scene in ("a woman in a bikini", "Frau im Badeanzug", "she takes off her clothes, undress", "in underwear"):
            self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene=scene)).status_code, 200, scene)   # erfundene Erwachsene: ok
            r = self.c.post("/api/preview", json=self.body("r", scene=scene))
            self.assertEqual(r.status_code, 400, scene)                                                              # reale Person: gesperrt
            self.assertIn("Foto-Referenzen realer Personen", r.json()["detail"])
        for scene in ("a girl in a bikini", "ein Kind im Badeanzug", "kids in underwear", "a teen undressing", "boys in swim trunks"):
            self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene=scene)).status_code, 400, scene)  # Minderjaehrige: nie
            self.assertEqual(self.c.post("/api/preview", json={"scene": scene, "engine": "flux2"}).status_code, 400, scene)
        self.assertEqual(self.c.post("/api/preview", json=self.body("r", scene="a woman in a striped shirt")).status_code, 200)
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene="a woman in a bikini, 25 years old")).status_code, 200)
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene="a girl in a bikini, 25 years old")).status_code, 200)  # Erwachsenen-Hinweis vorhanden
        self.assertEqual(self.c.post("/api/preview", json=self.body("f", scene="a girl in a bikini")).status_code, 400)

    def test_promote_age_and_origin_for_new_figures(self):
        res = self.tmp / "d" / "p" / "2026-11-30"
        png(res / "t_v01.png")
        (res / "t_v01.json").write_text(json.dumps({"engine": "flux2_9b", "references": []}))        # reiner Text: erfunden
        png(res / "p_v01.png")
        (res / "p_v01.json").write_text(json.dumps({"engine": "qwen", "references": [
            {"role": "character", "file": str(self.tmp / "ref" / "Real" / "r.png")}]}))               # aus Foto abgeleitet
        r = self.c.post("/api/promote", json={"path": "p/2026-11-30/t_v01.png", "name": "Neue Heldin", "category": "Charakter",
                                              "age": "28", "origin": "fictional"}).json()
        card = json.loads((Path(r["saved"]).parent / "card.json").read_text())
        self.assertEqual((card["age"], card["origin"]), ("28", "fictional"))
        d = self.c.get("/api/card", params={"key": "0/Neue-Heldin"}).json()["fields"]
        self.assertEqual((d["age_mode"], d["origin_effective"]), ("adult", "fictional"))
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "engine": "qwen", "nsfw": True, "refs": [
            {"id": self.ids()["t_v01"] if "t_v01" in self.ids() else r["id"], "role": "character"}]}).status_code, 200)
        # aus einem Foto abgeleitet: 'erfundene Figur' kann NICHT behauptet werden
        r2 = self.c.post("/api/promote", json={"path": "p/2026-11-30/p_v01.png", "name": "Aus Foto", "category": "Charakter",
                                               "age": "30", "origin": "fictional"}).json()
        info = json.loads(Path(r2["saved"]).with_suffix(".info.json").read_text())
        self.assertEqual(info["origin"], "real_photo")
        card2 = json.loads((Path(r2["saved"]).parent / "card.json").read_text())
        self.assertNotEqual(card2.get("origin"), "fictional")
        self.assertEqual(self.c.post("/api/promote", json={"path": "p/2026-11-30/t_v01.png", "name": "Kind X", "category": "Charakter",
                                                           "age": "9", "origin": "real_photo"}).status_code, 400)

    def test_face_fix_checks_content_rules(self):
        self.age("0/Fiktiv", "12")
        res = self.tmp / "d" / "p" / "2026-11-30"
        png(res / "a_v01.png")
        (res / "a_v01.json").write_text(json.dumps({"engine": "qwen", "references": []}))
        base = {"path": "p/2026-11-30/a_v01.png", "index": 0, "key": "0/Fiktiv"}
        # Der Auftrag wird angenommen und scheitert im Auftrag selbst; die Regel greift dort. Wir pruefen die Funktion direkt:
        from no0bz_production_studio import content_policy as cp
        with self.assertRaises(Exception):
            cp.check_request(scene="", nsfw_flag=False, module_policy="mixed", workflow_youth_safe=False,
                             refs=[{"role": "character", "name": "f", "age_mode": "minor", "origin": "fictional"}])
        self.assertEqual(self.c.post("/api/faces/fix", json=base).status_code, 200)

    def test_module_policy_sfw_only_requires_youth_safe_workflows(self):
        from no0bz_production_studio import content_policy as cp
        refs = [{"role": "character", "name": "k", "age_mode": "minor", "origin": "fictional"}]
        for kw in ({"nsfw_flag": True, "scene": "x"}, {"nsfw_flag": False, "scene": "nackt"}):
            with self.assertRaises(Exception):
                cp.check_request(refs=[], module_policy="sfw_only", **kw)
        cp.check_request(scene="A tree.", nsfw_flag=False, refs=[], module_policy="sfw_only")
        with self.assertRaises(Exception):
            cp.check_request(scene="A tree.", nsfw_flag=False, refs=[], module_policy="sfw_only", workflow_youth_safe=False)
        with self.assertRaises(Exception):   # Foto-Referenz im Kinder-Modul
            cp.check_request(scene="x", nsfw_flag=False, refs=[{"role": "character", "name": "p", "age_mode": "adult", "origin": "real_photo"}],
                             module_policy="sfw_only")
        with self.assertRaises(Exception):   # adult-Modul: NSFW nur mit ausdruecklichem Alter ab 18
            cp.check_request(scene="x", nsfw_flag=True, refs=[{"role": "character", "name": "p", "age_mode": "unspecified", "origin": "fictional"}],
                             module_policy="adult")
        self.assertEqual(refs[0]["age_mode"], "minor")

    def test_unknown_or_unavailable_module(self):
        b = {**self.body("f"), "module": "gibtsnicht"}
        self.assertEqual(self.c.post("/api/preview", json=b).status_code, 400)
        b = {**self.body("f"), "module": "character_youth"}      # erzeugt nicht ueber /api/generate (generates: false), nur ueber den Editor
        self.assertEqual(self.c.post("/api/preview", json=b).status_code, 400)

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

    def test_no_workflow_is_youth_safe_until_vetted(self):
        m = json.loads((ROOT / "workflows" / "manifest.json").read_text("utf-8"))
        vetted = {"krea2.youth_t2i.0", "krea2.youth_photo_t2i.0", "h3.charsheet.1", "h3.charsheet_closeups.2", "h3.ref2video.2", "h3.ref2video.3", "h3.ref2video.4",
                  "h3.ref2video.5", "seedvr2.upscale.1", "flux2_9b.multiref.2", "krea2.identity_edit.2"}  # bewusst geprueft und freigegeben, siehe docs/CHARAKTER_EDITOR.md (Kinder-/Jugend-Modus)
        # Entscheidung des Benutzers 2026-12-02: Kinder/Jugendliche duerfen in Videos vorkommen, solange es kein NSFW ist (Video-Seite, `_a`-Workflows);
        # die Sperren fuer Erwachsenen-Inhalt, Bade-/Unterwaesche-Begriffe und Fotos realer Kinder bleiben (check_request), `youth_only` gilt dort nicht.
        video_ok = {w["id"] for w in m["workflows"] if w["id"].startswith(("h3.ref2video_base_a.", "h3.ref2video_hd_a.", "h3.ref2video_full_a."))}
        self.assertEqual({w["id"] for w in m["workflows"] if w.get("youth_safe")}, vetted | video_ok)  # alles andere: nicht freigegeben (default deny)
        self.assertFalse(any(w.get("youth_only") for w in m["workflows"] if w["id"] in video_ok))
        self.assertEqual({w["id"] for w in m["workflows"] if w.get("youth_only")}, vetted)  # die Jugend-Bereich-Workflows nur von dort nutzbar
        for wid in ("krea2.youth_t2i.0", "krea2.youth_photo_t2i.0"):  # die H3-Workflows haben Referenzbilder (Foto, Bogen) und feste Vorlagen
            w = next(w for w in m["workflows"] if w["id"] == wid)
            self.assertEqual((w["vars"], w["refs"]), ([], {"min": 0, "max": 0}))  # keine frei waehlbare LoRA, keine Referenzbilder
            self.assertNotIn("{{LORA}}", (ROOT / "workflows" / w["file"]).read_text("utf-8"))
        self.assertNotIn("LoraLoader", (ROOT / "workflows" / "krea/krea2_youth_photo_t2i.json").read_text("utf-8"))

    def test_nsfw_flag_is_recorded_for_allowed_requests(self):
        from no0bz_production_studio.engine import GenerationRequest
        self.assertTrue(hasattr(GenerationRequest("x", []), "nsfw"))


class VideoWithMinorsTests(unittest.TestCase):
    """Kinder/Jugendliche in Videos: erlaubt ohne NSFW; alles andere bleibt gesperrt (Entscheidung des Benutzers 2026-12-02)."""
    MINOR = {"name": "Noah", "role": "character", "age_mode": "minor", "origin": "fictional"}

    def test_video_workflow_with_minor_card_is_allowed_without_nsfw(self):
        cp.check_request(scene="They dance in the park to music.", nsfw_flag=False, refs=[self.MINOR], module_policy="mixed", workflow_youth_safe=True)

    def test_nsfw_swimwear_and_real_photos_stay_blocked(self):
        with self.assertRaises(StudioError):
            cp.check_request(scene="They dance.", nsfw_flag=True, refs=[self.MINOR], module_policy="mixed", workflow_youth_safe=True)
        with self.assertRaises(StudioError):
            cp.check_request(scene="He wears swimwear at the pool.", nsfw_flag=False, refs=[self.MINOR], module_policy="mixed", workflow_youth_safe=True)
        with self.assertRaises(StudioError):
            cp.check_request(scene="They dance.", nsfw_flag=False, refs=[{**self.MINOR, "origin": "real_photo"}], module_policy="mixed", workflow_youth_safe=True)



if __name__ == "__main__":
    unittest.main()
