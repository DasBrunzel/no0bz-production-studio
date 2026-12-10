import json
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import loras  # noqa: E402
from no0bz_production_studio.errors import WorkflowError  # noqa: E402


def lora_dir():
    cfg = ROOT / "config" / "local.toml"
    if not cfg.is_file():
        return None
    d = tomllib.loads(cfg.read_text(encoding="utf-8")).get("comfyui", {}).get("install_dir")
    p = Path(d).expanduser() / "models" / "loras" if d else None
    return p if p and p.is_dir() else None


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.cat = loras.LoraCatalog.load(ROOT / "workflows")

    def test_loads_and_is_consistent(self):
        self.assertGreaterEqual(len(self.cat.entries), 30)
        self.assertGreaterEqual(self.cat.version, 1)
        for e in self.cat.entries.values():
            self.assertIn(e.base, loras.BASES, e.file)
            s = e.strength
            self.assertLessEqual(s["min"], s["default"], e.file)
            self.assertLessEqual(s["default"], s["max"], e.file)
            self.assertTrue(e.license, e.file)
            if e.sha256:
                self.assertRegex(e.sha256, r"^[0-9a-f]{64}$", e.file)
            if e.test_status == "getestet":
                self.assertTrue(e.test_date, e.file)
            if e.selectable:  # frei waehlbar: neutral oder Erwachsenen-LoRA (nur mit Haken NSFW), nie Personen-LoRAs
                self.assertIn(e.content, ("neutral", "adult"), e.file)
            for need in e.needs:
                self.assertFalse(e.selectable, e.file)  # Voraussetzungen fehlen -> nie frei waehlbar

    def test_new_entries(self):
        c = self.cat.get("dx8152_flux2_klein9b_consistency_v2.safetensors")
        self.assertEqual((c.test_status, c.base, c.commercial), ("getestet", "flux2_klein_9b", False))
        p = self.cat.get("refcontrol_klein9b_pose_v2.safetensors")
        self.assertEqual(p.trigger, "apply pose from image 1 with reference from image 2")
        self.assertIn("pose_map", p.needs)
        self.assertEqual(p.test_status, "getestet")  # technischer Test 2026-12-06
        self.assertFalse(p.selectable)
        a = self.cat.get("qie2511_anylight.safetensors")
        self.assertEqual((a.base, a.selectable), ("qwen_image_edit_2511", False))
        self.assertIn("blender_rendering", a.needs)

    def test_every_workflow_lora_is_catalogued(self):
        manifest = json.loads((ROOT / "workflows" / "manifest.json").read_text(encoding="utf-8"))
        used = set()
        for w in manifest["workflows"]:
            text = (ROOT / "workflows" / w["file"]).read_text(encoding="utf-8")
            used |= set(re.findall(r'"lora_name"\s*:\s*"([^"{}]+)"', text))
            used |= set((w.get("defaults") or {}).get("LORA", "") and [w["defaults"]["LORA"]])
        self.assertEqual(self.cat.unknown(used), [], "Workflow-LoRAs ohne Katalogeintrag")

    def test_catalog_against_folder(self):
        d = lora_dir()
        if d is None:
            self.skipTest("kein ComfyUI-LoRA-Ordner konfiguriert")
        res = loras.problems(self.cat, d)
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["base_mismatch"], [])
        self.assertEqual(res["no_hash"], [])

    def test_unknown_is_not_released(self):
        self.assertEqual(self.cat.unknown(["neu/irgendwas.safetensors", "PULPKHOR.safetensors"]), ["neu/irgendwas.safetensors"])
        with self.assertRaises(WorkflowError) as cm:
            self.cat.validate_selection("flux2_klein_9b", [{"file": "neu.safetensors", "strength": 1}])
        self.assertIn("nicht freigegeben", str(cm.exception))

    def test_missing_catalog_is_empty(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(loras.LoraCatalog.load(Path(td)).entries, {})

    def test_broken_catalog_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "lora_catalog.json").write_text(json.dumps({"loras": [{"file": "a.safetensors", "base": "gibt_es_nicht"}]}))
            with self.assertRaises(WorkflowError):
                loras.LoraCatalog.load(Path(td))


class TestSelection(unittest.TestCase):
    def setUp(self):
        self.cat = loras.LoraCatalog.load(ROOT / "workflows")
        self.K9 = "flux2_klein_9b"

    def v(self, picks, base=None, **kw):
        return self.cat.validate_selection(base or self.K9, picks, **kw)

    def test_ok_and_disabled_dropped(self):
        out, w = self.v([{"file": "PULPKHOR.safetensors", "strength": 0.8}, {"file": "dever_arcane_f2k_9b.safetensors", "strength": 1, "enabled": False}])
        self.assertEqual(out, [{"file": "PULPKHOR.safetensors", "strength": 0.8}])
        self.assertEqual(w, [])

    def test_wrong_base_and_range(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 1}])
        with self.assertRaises(WorkflowError):
            self.v([{"file": "PULPKHOR.safetensors", "strength": 2.5}])

    def test_fixed_workflow_lora_not_selectable_again(self):
        with self.assertRaises(WorkflowError) as cm:
            self.v([{"file": "CIV_RealSkin__RealSkin.safetensors", "strength": 0.5}], fixed=["CIV_RealSkin__RealSkin.safetensors"])
        self.assertIn("fest eingebaut", str(cm.exception))

    def test_max_three_and_duplicates(self):
        four = [{"file": f, "strength": 0.5} for f in ("PULPKHOR.safetensors", "dever_arcane_f2k_9b.safetensors",
                                                       "dever_devil_may_cry_f2k_9b.safetensors", "gmsspritesheet1.safetensors")]
        with self.assertRaises(WorkflowError):
            self.v(four)
        with self.assertRaises(WorkflowError):
            self.v(four[:1] * 2)

    def test_person_and_workflow_only_blocked(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "krea2/krea2_identity_edit_v2.safetensors", "strength": 1}], base="krea2")
        with self.assertRaises(WorkflowError) as cm:
            self.v([{"file": "refcontrol_klein9b_pose_v2.safetensors", "strength": 1}])
        self.assertIn("pose_map", str(cm.exception))
        with self.assertRaises(WorkflowError):
            self.v([{"file": "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", "strength": 1}], base="qwen_image_edit_2511")

    def test_commercial_flag(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "PULPKHOR.safetensors", "strength": 1}], commercial=True)
        out, _ = self.v([{"file": "limbicnation_pixel_art_klein4b.safetensors", "strength": 1}], base="flux2_klein_4b", commercial=True)
        self.assertEqual(len(out), 1)
        with self.assertRaises(WorkflowError):  # unbekannte Lizenz zaehlt als nicht kommerziell
            self.v([{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 1}], base="krea2", commercial=True)

    def test_available_files_checked(self):
        with self.assertRaises(WorkflowError):
            self.v([{"file": "PULPKHOR.safetensors", "strength": 1}], available={"andere.safetensors"})
        self.v([{"file": "PULPKHOR.safetensors", "strength": 1}], available={"PULPKHOR.safetensors"})

    def test_warnings_untested_conflict_sum(self):
        _, w = self.v([{"file": "gmsspritesheet1.safetensors", "strength": 1.0}])
        self.assertTrue(any("ungetestet" in x for x in w))
        _, w = self.v([{"file": "PULPKHOR.safetensors", "strength": 1.2}, {"file": "dever_arcane_f2k_9b.safetensors", "strength": 1.2}])
        self.assertTrue(any("Summe" in x for x in w))
        _, w = self.cat.validate_selection("h3_image", [], fixed=[])  # leere Auswahl: nichts
        self.assertEqual(w, [])

    def test_snapshot(self):
        row = self.cat.snapshot("PULPKHOR.safetensors", 0.8, 2, "user")
        self.assertEqual((row["order"], row["source"], row["base"]), (2, "user", "flux2_klein_9b"))
        self.assertEqual(len(row["sha256"]), 64)
        unk = self.cat.snapshot("neu.safetensors", 1.0, 1, "workflow")
        self.assertIsNone(unk["sha256"])
        self.assertIn("nicht freigegeben", unk["license"])


if __name__ == "__main__":
    unittest.main()


class TestEngineLoras(unittest.TestCase):
    """LORAS-Slot und Protokoll mit simuliertem ComfyUI (FakeHttp aus test_studio)."""

    def setUp(self):
        import tempfile
        from no0bz_production_studio.comfy_client import ComfyClient
        from no0bz_production_studio.engine import Engine
        from no0bz_production_studio.results import ResultStore
        from no0bz_production_studio.workflows import WorkflowRegistry
        sys.path.insert(0, str(ROOT / "tests" / "unit"))
        from test_studio import FakeHttp
        self.tmp = tempfile.TemporaryDirectory()
        self.reg = WorkflowRegistry(ROOT / "workflows")
        self.http = FakeHttp({n for s in self.reg.specs for n in s.nodes})
        self.client = ComfyClient("http://x:8188", http=self.http, sleep=lambda s: None)
        self.engine = Engine(self.client, self.reg, ResultStore(Path(self.tmp.name) / "data"))

    def tearDown(self):
        self.tmp.cleanup()

    def run_wf(self, wid, loras=None, vars=None, **kw):
        from no0bz_production_studio.engine import GenerationRequest
        out = self.engine.generate(GenerationRequest(scene="a cat", refs=[], fmt="16:9", seed=3, project="p", name="n",
                                                     workflow_id=wid, loras=loras or [], vars=vars, raw_prompt=True, **kw))
        return self.http.queued[-1], json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())

    def test_meta_lists_slot_lora(self):
        wf, meta = self.run_wf("flux2_9b.lora_t2i.0", [{"file": "PULPKHOR.safetensors", "strength": 0.8}])
        self.assertEqual([r["file"] for r in meta["loras"]], ["PULPKHOR.safetensors"])  # HighDetail 0,0 zaehlt nicht
        r = meta["loras"][0]
        self.assertEqual((r["source"], r["order"], r["strength"], r["base"]), ("user", 1, 0.8, "flux2_klein_9b"))
        self.assertEqual(len(r["sha256"]), 64)
        self.assertGreaterEqual(meta["lora_catalog_version"], 1)
        self.assertEqual(self.run_wf("flux2_9b.lora_t2i.0")[1]["loras"], [])  # ohne Auswahl keine LoRA, kein Absturz

    def test_migrated_workflows_have_no_lora_vars(self):
        for wid in ("flux2.lora_t2i.0", "flux2_9b.lora_t2i.0", "krea2.lora_t2i.0", "qwen21.edit_lora.1", "qwen21.edit_lora.2"):
            s = self.reg.get(wid)
            self.assertFalse({"LORA", "STRENGTH"} & set(s.vars), wid)
            self.assertTrue(s.data["lora_slot"]["default"], wid)
        self.assertTrue(self.reg.get("qwen21.edit_lora.1").data["lora_slot"]["required"])

    def test_required_slot_and_qwen21_chain(self):
        from no0bz_production_studio.engine import GenerationRequest
        from no0bz_production_studio.errors import WorkflowError as WE
        from no0bz_production_studio.roles import Reference
        ref = Path(self.tmp.name) / "r.png"
        ref.write_bytes(b"x")
        mk = lambda loras: GenerationRequest(scene="x", refs=[Reference(str(ref), "character", "")], fmt="16:9", seed=1, project="p", name="n",
                                             workflow_id="qwen21.edit_lora.1", loras=loras, raw_prompt=True)
        with self.assertRaises(WE) as cm:
            self.engine.generate(mk([]))
        self.assertIn("mindestens eine LoRA", str(cm.exception))
        out = self.engine.generate(mk([{"file": "qwen-image-2.1-consistency.safetensors", "strength": 1.0}]))
        wf = self.http.queued[-1]
        self.assertEqual(wf["lora_slot_1"]["inputs"]["model"], ["1", 0])
        self.assertEqual(wf["5"]["inputs"]["model"], ["lora_slot_1", 0])  # Cache haengt am Kettenende
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertEqual(meta["loras"][0]["base"], "qwen_image_2")

    def test_meta_fixed_workflow_loras_marked_workflow(self):
        _, meta = self.run_fixed()
        self.assertTrue(meta["loras"])
        self.assertTrue(all(r["source"] == "workflow" for r in meta["loras"]))
        self.assertEqual([r["order"] for r in meta["loras"]], list(range(1, len(meta["loras"]) + 1)))

    def run_fixed(self):
        from no0bz_production_studio.engine import GenerationRequest
        from no0bz_production_studio.roles import Reference
        ref = Path(self.tmp.name) / "r.png"
        ref.write_bytes(b"x")
        out = self.engine.generate(GenerationRequest(scene="x", refs=[Reference(str(ref), "character", "")], fmt="16:9", seed=1, project="p", name="n",
                                                     workflow_id="flux2_9b.multiref.1"))
        return self.http.queued[-1], json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())

    def test_slot_chain_flux(self):
        picks = [{"file": "PULPKHOR.safetensors", "strength": 1.0}, {"file": "dever_arcane_f2k_9b.safetensors", "strength": 0.8},
                 {"file": "gmsspritesheet1.safetensors", "strength": 0.5},
                 {"file": "dever_devil_may_cry_f2k_9b.safetensors", "strength": 0.4, "enabled": False}]
        wf, meta = self.run_wf("flux2_9b.lora_t2i.0", picks)
        self.assertEqual(wf["lora_slot_1"]["inputs"]["model"], ["301", 0])  # hinter den festen LoRAs (HighDetail 0,0)
        self.assertEqual(wf["lora_slot_2"]["inputs"]["model"], ["lora_slot_1", 0])
        self.assertEqual(wf["24"]["inputs"]["model"], ["lora_slot_3", 0])  # Sampler haengt am Kettenende
        self.assertNotIn("lora_slot_4", wf)  # ausgeschaltete LoRA nicht eingebaut
        self.assertEqual([(r["file"], r["source"], r["order"]) for r in meta["loras"]],
                         [("PULPKHOR.safetensors", "user", 1), ("dever_arcane_f2k_9b.safetensors", "user", 2), ("gmsspritesheet1.safetensors", "user", 3)])
        self.assertTrue(any("ungetestet" in w for w in meta["warnings"]))

    def test_slot_chain_krea(self):
        wf, meta = self.run_wf("krea2.lora_t2i.0", [{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 0.7}])
        self.assertEqual(wf["lora_slot_1"]["inputs"]["model"], ["1", 0])
        self.assertEqual(wf["8"]["inputs"]["model"], ["lora_slot_1", 0])
        self.assertEqual(len(meta["loras"]), 1)

    def test_slot_chain_krea_raw(self):
        wf, meta = self.run_wf("krea2_raw.text_to_image", [{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 1.0}])
        self.assertEqual(wf["1"]["inputs"]["unet_name"], "krea2_raw_fp8_scaled.safetensors")
        self.assertEqual(wf["8"]["inputs"]["model"], ["lora_slot_1", 0])
        self.assertEqual((wf["8"]["inputs"]["steps"], wf["8"]["inputs"]["cfg"]), (52, 3.5))
        self.assertEqual(wf["6"]["class_type"], "CLIPTextEncode")  # echter (leerer) Negativ-Prompt fuer CFG 3,5
        self.assertEqual(len(meta["loras"]), 1)

    def test_strength_zero_not_logged(self):
        _, meta = self.run_wf("krea2.lora_t2i.0", [{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 0}])
        self.assertEqual(meta["loras"], [])

    def test_preflight_rejections(self):
        from no0bz_production_studio.errors import WorkflowError as WE
        bad = [("flux2_9b.lora_t2i.0", [{"file": "unbekannt.safetensors", "strength": 1}]),
               ("flux2_9b.lora_t2i.0", [{"file": "krea2_style_acid_horror_manga.safetensors", "strength": 1}]),
               ("flux2_9b.lora_t2i.0", [{"file": "refcontrol_klein9b_pose_v2.safetensors", "strength": 1}]),
               ("flux2_9b.text_to_image", [{"file": "PULPKHOR.safetensors", "strength": 1}])]  # Workflow ohne Slot
        for wid, picks in bad:
            with self.assertRaises(WE, msg=wid + str(picks)):
                self.run_wf(wid, picks)
        self.assertEqual(self.http.queued, [])  # nichts an ComfyUI gesendet

    def test_commercial_flag(self):
        from no0bz_production_studio.errors import WorkflowError as WE
        with self.assertRaises(WE):
            self.run_wf("flux2_9b.lora_t2i.0", [{"file": "PULPKHOR.safetensors", "strength": 1}], commercial=True)

    def test_missing_file_in_comfyui(self):
        from no0bz_production_studio.errors import WorkflowError as WE
        orig = self.http.__call__

        def with_loras(method, url, data=None, headers=None, timeout=60):
            if url.endswith("/object_info"):
                info = {n: {} for n in self.http.nodes}
                info["LoraLoaderModelOnly"] = {"input": {"required": {"lora_name": [["dever_arcane_f2k_9b.safetensors"], {}]}}}
                return 200, json.dumps(info).encode()
            return orig(method, url, data, headers, timeout)
        from no0bz_production_studio.comfy_client import ComfyClient
        self.engine.client = ComfyClient("http://x:8188", http=with_loras, sleep=lambda s: None)
        self.run_wf("flux2_9b.lora_t2i.0", [{"file": "dever_arcane_f2k_9b.safetensors", "strength": 1}])  # vorhanden: ok
        with self.assertRaises(WE) as cm:
            self.run_wf("flux2_9b.lora_t2i.0", [{"file": "gmsspritesheet1.safetensors", "strength": 1}])
        self.assertIn("fehlt in ComfyUI", str(cm.exception))


class TestPoseWorkflow(unittest.TestCase):
    def setUp(self):
        import tempfile
        from no0bz_production_studio.workflows import WorkflowRegistry
        self.tmp = tempfile.TemporaryDirectory()
        self.reg = WorkflowRegistry(ROOT / "workflows")

    def tearDown(self):
        self.tmp.cleanup()

    def test_registered_experimental_and_not_auto_selected(self):
        s = self.reg.get("flux2_9b.pose_ref.2")
        self.assertTrue(s.data["experimental"])
        self.assertEqual(s.data["tested"], "2026-12-06")
        self.assertEqual((s.engine, s.n_refs, s.mode), ("flux2_9b", 2, "pose"))
        self.assertEqual(self.reg.select("flux2_9b", "generate", 2).id, "flux2_9b.multiref.2")
        self.assertIn("refcontrol_klein9b_pose_v2.safetensors", s.models)

    def test_trigger_in_prompt_and_wiring(self):
        s = self.reg.get("flux2_9b.pose_ref.2")
        wf = s.render({"PROMPT": "a woman dancing", "SEED": 1, "WIDTH": 768, "HEIGHT": 1024, "REF1": "pose.png", "REF2": "ref.png", **s.defaults})
        self.assertEqual(wf["4"]["inputs"]["text"], "apply pose from image 1 with reference from image 2. a woman dancing")
        self.assertEqual(wf["10"]["inputs"]["image"], "pose.png")   # Bild 1 = Pose-Map
        self.assertEqual(wf["120"]["inputs"]["image"], "ref.png")   # Bild 2 = Referenz
        self.assertEqual(wf["24"]["inputs"]["model"], ["300", 0])
        self.assertEqual(wf["300"]["inputs"]["lora_name"], "refcontrol_klein9b_pose_v2.safetensors")
        cat = LoraCatalogHelper.cat()
        self.assertEqual(cat.unknown([wf["300"]["inputs"]["lora_name"]]), [])

    def test_engine_run_forces_raw_prompt_and_warns(self):
        from no0bz_production_studio.comfy_client import ComfyClient
        from no0bz_production_studio.engine import Engine, GenerationRequest
        from no0bz_production_studio.results import ResultStore
        from no0bz_production_studio.roles import Reference
        from PIL import Image
        sys.path.insert(0, str(ROOT / "tests" / "unit"))
        from test_studio import FakeHttp
        http = FakeHttp({n for s in self.reg.specs for n in s.nodes})
        eng = Engine(ComfyClient("http://x:8188", http=http, sleep=lambda s: None), self.reg, ResultStore(Path(self.tmp.name) / "d"))
        pose, ref = Path(self.tmp.name) / "pose.png", Path(self.tmp.name) / "ref.png"
        from PIL import ImageDraw
        Image.new("RGB", (64, 64), (0, 0, 0)).save(pose)
        Image.new("RGB", (64, 64), (200, 200, 200)).save(ref)
        mk = lambda a: GenerationRequest(scene="a woman dancing", refs=[Reference(str(a), "object", ""), Reference(str(ref), "character", "")],
                                         fmt="3:4", seed=1, project="p", name="n", workflow_id="flux2_9b.pose_ref.2")
        from no0bz_production_studio.errors import WorkflowError
        with self.assertRaises(WorkflowError):   # leere Pose-Map wird abgelehnt
            eng.generate(mk(pose))
        im = Image.new("RGB", (64, 64), (0, 0, 0))
        ImageDraw.Draw(im).line((5, 5, 60, 60), fill=(255, 0, 0), width=2)
        im.save(pose)
        out = eng.generate(mk(pose))
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertEqual(meta["prompt"], "a woman dancing")  # kein Rollen-Prefix: Trigger steht in der Vorlage
        self.assertTrue(any("Pose-Map" in w for w in meta["warnings"]))
        self.assertEqual([r["file"] for r in meta["loras"]], ["refcontrol_klein9b_pose_v2.safetensors"])
        self.assertEqual(meta["loras"][0]["source"], "workflow")
        self.assertFalse(any("hell" in w for w in meta["warnings"]))
        out = eng.generate(mk(ref))  # helles Bild als "Pose-Map": Zusatzwarnung
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertTrue(any("hell" in w for w in meta["warnings"]))


class LoraCatalogHelper:
    @staticmethod
    def cat():
        return loras.LoraCatalog.load(ROOT / "workflows")


class FixedLorasTest(unittest.TestCase):
    """fixed_loras: nur wirksame feste LoRAs zaehlen (Staerke 0 bleibt waehlbar)."""

    def test_strength_zero_not_fixed(self):
        from no0bz_production_studio.engine import fixed_loras
        wf = {"1": {"class_type": "LoraLoaderModelOnly", "inputs": {"lora_name": "a.safetensors", "strength_model": 0.7}},
              "2": {"class_type": "LoraLoaderModelOnly", "inputs": {"lora_name": "b.safetensors", "strength_model": 0.0}},
              "3": {"class_type": "LoraLoaderModelOnly", "inputs": {"lora_name": "{{LORA}}", "strength_model": 1.0}}}
        self.assertEqual(fixed_loras(json.dumps(wf)), ["a.safetensors"])

    def test_klein9b_lora_t2i_highdetail_selectable(self):
        from no0bz_production_studio.engine import fixed_loras
        root = Path(__file__).resolve().parents[2]
        text = (root / "workflows/flux2/9b_lora_t2i.json").read_text(encoding="utf-8")
        self.assertNotIn("CIV_HighDetail__HighDetail.safetensors", fixed_loras(text))
        text2 = (root / "workflows/flux2/9b_text_to_image.json").read_text(encoding="utf-8")
        self.assertIn("CIV_HighDetail__HighDetail.safetensors", fixed_loras(text2))


class TestNewLoras20261210(unittest.TestCase):
    """LoRA-Paket vom 2026-12-10: Erwachsenen-Sperre, H3-Slot, Identity-LoRA-Workflows."""

    ADULT = "krea2/Krea2_HMNSFW_AIO.safetensors"
    STYLE = "krea2/sumi_neon_graffiti_krea2_v1.safetensors"

    def setUp(self):
        self.cat = loras.LoraCatalog.load(ROOT / "workflows")

    def test_adult_only_with_nsfw(self):
        with self.assertRaises(WorkflowError) as cm:
            self.cat.validate_selection("krea2", [{"file": self.ADULT, "strength": 1.0}])
        self.assertIn("Erwachsenen-LoRA", str(cm.exception))
        out, _ = self.cat.validate_selection("krea2", [{"file": self.ADULT, "strength": 1.0}], nsfw=True)
        self.assertEqual(out[0]["file"], self.ADULT)
        # Personen-LoRAs bleiben auch mit NSFW gesperrt
        with self.assertRaises(WorkflowError):
            self.cat.validate_selection("krea2", [{"file": "krea2/krea2_identity_edit_v2.safetensors", "strength": 1}], nsfw=True)

    def test_adult_listed_only_with_nsfw(self):
        plain = {e.file for e in self.cat.selectable_for("krea2")}
        adult = {e.file for e in self.cat.selectable_for("krea2", nsfw=True)}
        self.assertIn(self.STYLE, plain)
        self.assertNotIn(self.ADULT, plain)
        self.assertIn(self.ADULT, adult)
        self.assertTrue(all(self.cat.get(f).content == "neutral" for f in plain))

    def test_removed_by_user_not_selectable(self):
        # 2026-12-10: auf Wunsch des Benutzers aus der Auswahl genommen (im Identity-Workflow ohne Wirkung bzw. Gesicht verfremdet)
        for f in ("krea2/MysticXXX_KREA2_v4.safetensors", "krea2/Linestyle - Krea 2 v1.safetensors", "krea2/krea2_nud3.safetensors"):
            self.assertFalse(self.cat.get(f).selectable, f)
            self.assertNotIn(f, {e.file for e in self.cat.selectable_for("krea2", nsfw=True)})

    def test_new_entries_complete(self):
        new = [e for e in self.cat.entries.values() if e.file.startswith(("krea2/", "minimax_h3/")) and e.test_status != "ungetestet"
               and e.file not in ("krea2/krea2_identity_edit_v2.safetensors", "krea2/krea2_general_edit_v2.safetensors",
                                  "minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors")]
        self.assertGreaterEqual(len(new), 29)
        for e in new:
            self.assertEqual(len(e.sha256 or ""), 64, e.file)
            self.assertFalse(e.commercial, e.file)
            self.assertLessEqual(e.strength["min"], e.strength["default"], e.file)
            self.assertLessEqual(e.strength["default"], e.strength["max"], e.file)
        self.assertEqual({e.file for e in new if e.content == "adult"},
                         {self.ADULT, "krea2/krea2_nud3.safetensors", "krea2/MysticXXX_KREA2_v4.safetensors",
                          "krea2/nsfw_helper_slider_loraholic.safetensors",
                          # im Test 2026-12-10 ungefragt nackt bzw. stark sexualisiert
                          "krea2/digitalIllustrationIn_Khyle_v1.safetensors", "krea2/Linestyle - Krea 2 v1.safetensors",
                          "krea2/digitalIllustration_snegovski_v1.safetensors"})

    def test_invalid_content_rejected(self):
        with self.assertRaises(WorkflowError):
            loras._entry({"file": "x.safetensors", "base": "krea2", "content": "irgendwas"})


class TestNewSlots20261210(TestEngineLoras):
    def test_h3_text_to_image_slot(self):
        wf, meta = self.run_wf("h3image.text_to_image", [{"file": "minimax_h3/cinevivid_h3_v1.safetensors", "strength": 0.75}])
        self.assertEqual(wf["lora_slot_1"]["inputs"]["model"], ["1", 0])
        self.assertEqual(meta["loras"][0]["base"], "h3_image")

    def test_identity_lora_workflows_not_youth(self):
        for wid in ("krea2.identity_lora.2", "krea2_raw.identity_lora.2"):
            d = self.reg.get(wid).data
            self.assertFalse(d.get("youth_safe", False), wid)
            self.assertEqual(d["lora_slot"]["after_node"], "4")
        # die jugendfreigegebenen Identity-Workflows bleiben ohne Slot
        self.assertNotIn("lora_slot", self.reg.get("krea2.identity_edit.2").data)

    def test_adult_lora_needs_nsfw_in_engine(self):
        from no0bz_production_studio.errors import WorkflowError as WE
        with self.assertRaises(WE):
            self.run_wf("krea2_raw.text_to_image", [{"file": TestNewLoras20261210.ADULT, "strength": 1.0}])
        wf, meta = self.run_wf("krea2_raw.text_to_image", [{"file": TestNewLoras20261210.ADULT, "strength": 1.0}], nsfw=True)
        self.assertEqual(meta["loras"][0]["file"], TestNewLoras20261210.ADULT)

    def test_no_youth_safe_workflow_has_lora_slot(self):
        # frei waehlbare LoRAs (auch Erwachsenen-LoRAs) duerfen nie in jugendfreigegebene Workflows
        bad = [s.id for s in self.reg.specs if s.data.get("youth_safe") and s.data.get("lora_slot")]
        self.assertEqual(bad, [])

    def test_krea2_anime_workflow(self):
        wf, meta = self.run_wf("krea2_anime.text_to_image", [{"file": "krea2/sumi_neon_graffiti_krea2_v1.safetensors", "strength": 0.9}])
        self.assertEqual(wf["1"]["inputs"]["unet_name"], "Krea_2_Bartablo_Voltage_Anime_v0_1_fp8_scaled.safetensors")
        self.assertEqual((wf["8"]["inputs"]["steps"], wf["8"]["inputs"]["cfg"], wf["8"]["inputs"]["sampler_name"]), (10, 1.0, "er_sde"))
        self.assertEqual(wf["8"]["inputs"]["model"], ["lora_slot_1", 0])
        self.assertEqual(meta["loras"][0]["base"], "krea2")
        self.assertFalse(self.reg.get("krea2_anime.text_to_image").data.get("youth_safe", False))
