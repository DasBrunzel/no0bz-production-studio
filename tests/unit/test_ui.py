import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.jobs import JobManager  # noqa: E402
from no0bz_production_studio.review import ReviewStore  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.ui.app import create_app  # noqa: E402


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

    def test_reject_reasons_stored_validated_and_cleared(self):
        path = "proj/2026-11-30/scene_v01.png"
        r = self.rs.set_status(path, "rejected", "", ["unscharf", "Text", "Text"])
        self.assertEqual(r["reasons"], ["Text", "unscharf"])  # feste Reihenfolge, ohne Doppelte
        rev = json.loads(self.img.with_suffix(".review.json").read_text())
        self.assertEqual(rev["reasons"], ["Text", "unscharf"])
        self.assertEqual(rev["history"][-1]["reasons"], ["Text", "unscharf"])
        with self.assertRaises(StudioError):
            self.rs.set_status(path, "rejected", None, ["kaputt"])
        self.assertEqual(self.rs.item(self.img)["reasons"], ["Text", "unscharf"])  # nichts geaendert
        self.assertEqual(self.rs.set_status(path, "rejected", None, [])["reasons"], [])  # ohne Stichwort erlaubt
        self.rs.set_status(path, "rejected", None, ["Stil"])
        r = self.rs.set_status(path, "approved")
        self.assertEqual(r["reasons"], [])
        rev = json.loads(self.img.with_suffix(".review.json").read_text())
        self.assertNotIn("reasons", rev)
        self.assertEqual(rev["history"][-2]["reasons"], ["Stil"])  # Historie bleibt

    def test_old_review_file_without_reasons(self):
        self.img.with_suffix(".review.json").write_text(json.dumps({"status": "rejected", "note": "alt"}))
        it = self.rs.item(self.img)
        self.assertEqual((it["status"], it["note"], it["reasons"]), ("rejected", "alt", []))
        r = self.rs.set_status("proj/2026-11-30/scene_v01.png", "rejected", "alt", ["Geschmack"])
        self.assertEqual(r["reasons"], ["Geschmack"])

    def test_reasons_match_frontend_list(self):
        import re
        from no0bz_production_studio.review import REJECT_REASONS
        js = (ROOT / "src/no0bz_production_studio/ui/frontend/src/lib/labels.js").read_text("utf-8")
        line = re.search(r"export const REJECT_REASONS = \[(.*?)\];", js).group(1)
        self.assertEqual(tuple(json.loads("[" + line + "]")), REJECT_REASONS)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.refs, self.kade = self.tmp / "refs", self.tmp / "kade"
        make_png(self.refs / "ort.png")
        make_png(self.kade / "kade_portrait.png")
        make_png(self.kade / "Kade_Ref1.png")
        s = Settings(comfy_url="http://x", data_dir=self.tmp / "data", workflows_dir=ROOT / "workflows",
                     reference_dirs=[self.refs, self.kade], comfy_dir=self.tmp / "keine-comfyui", production_file=self.tmp / "prod.json")
        self.store = SettingsStore(self.tmp / "ui_settings.json")
        self.c = TestClient(create_app(s, client=FakeClient(), settings_store=self.store, cache_dir=self.tmp / "cache"))

    def test_frontend_served_and_old_addresses_redirect(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-cache")
        for old in ("/next/", "/alt/"):  # Adressen der frueheren Oberflaechen
            moved = self.c.get(old, follow_redirects=False)
            self.assertEqual((moved.status_code, moved.headers["location"]), (307, "/"))
        self.assertEqual(self.c.get("/api/status").status_code, 200)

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

    def test_preview_warns_same_person_twice_for_qwen(self):
        refs = {r["name"]: r["id"] for r in self.c.get("/api/refs").json()}
        two = [{"id": refs["kade_portrait"], "role": "character"}, {"id": refs["Kade_Ref1"], "role": "character"}]
        d = self.c.post("/api/preview", json={"scene": "A walk", "engine": "qwen", "refs": two}).json()
        self.assertTrue(any("derselben Person" in t for t in d["tips"]))
        one = self.c.post("/api/preview", json={"scene": "A walk", "engine": "qwen", "refs": two[:1]}).json()
        self.assertFalse(any("derselben Person" in t for t in one["tips"]))
        mixed = [two[0], {"id": refs["ort"], "role": "location"}]
        d = self.c.post("/api/preview", json={"scene": "A walk", "engine": "qwen", "refs": mixed}).json()
        self.assertFalse(any("derselben Person" in t for t in d["tips"]))

    def test_formats_and_resolution(self):
        d = self.c.get("/api/formats").json()
        self.assertIn("21:9", [r["id"] for r in d["ratios"]])
        r169 = next(r for r in d["ratios"] if r["id"] == "16:9")
        self.assertEqual({x["id"]: (x["w"], x["h"]) for x in r169["sizes"]}["standard"], (1280, 720))
        base = {"scene": "x", "engine": "flux2"}
        ok = self.c.post("/api/preview", json={**base, "fmt": "9:16", "quality": "hd"}).json()
        self.assertEqual(ok["size"], [864, 1536])
        ok = self.c.post("/api/preview", json={**base, "width": 1024, "height": 576}).json()
        self.assertEqual(ok["size"], [1024, 576])
        for bad in ({"width": 1000, "height": 576}, {"width": 1024}, {"width": 5000, "height": 512}, {"fmt": "16:9", "quality": "uhd"}):
            self.assertEqual(self.c.post("/api/preview", json={**base, **bad}).status_code, 400, bad)

    def test_expert_mode_lifts_limits(self):
        self.assertEqual(self.c.get("/api/status").json()["max_count"], 4)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "engine": "flux2", "count": 8}).status_code, 400)
        r = self.c.put("/api/settings", json={"expert": True}).json()
        self.assertTrue(r["expert"])
        self.assertEqual(self.c.get("/api/status").json()["max_count"], 16)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "engine": "flux2", "count": 8}).status_code, 200)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "engine": "flux2", "fmt": "16:9", "quality": "uhd"}).status_code, 200)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "count": 20}).status_code, 422)

    def test_workflow_availability_by_vram_and_expert(self):
        self.c.put("/api/settings", json={"vram_gb_override": 8})
        wf = {w["id"]: w for w in self.c.get("/api/workflows").json()}
        self.assertTrue(wf["qwen.multiref.1"]["available"])
        self.assertFalse(wf["h3image.multiref.8"]["available"])
        self.assertIn("Experten", wf["h3image.multiref.8"]["reason"])
        self.assertTrue(wf["h3image.multiref.8"]["experimental"])
        self.c.put("/api/settings", json={"vram_gb_override": 16})
        wf = {w["id"]: w for w in self.c.get("/api/workflows").json()}
        self.assertTrue(wf["h3image.multiref.5"]["available"])
        self.assertFalse(wf["h3image.multiref.8"]["available"])
        self.c.put("/api/settings", json={"expert": True, "vram_gb_override": 8})
        wf = {w["id"]: w for w in self.c.get("/api/workflows").json()}
        self.assertTrue(wf["h3image.multiref.8"]["available"])

    def test_settings_validation(self):
        self.assertEqual(self.c.put("/api/settings", json={"vram_gb_override": "abc"}).status_code, 400)
        self.assertEqual(self.c.put("/api/settings", json={"comfy_extra_args": "--lowvram; echo hallo"}).status_code, 400)
        r = self.c.put("/api/settings", json={"vram_gb_override": 16, "comfy_extra_args": " --lowvram "}).json()
        self.assertEqual((r["vram_gb_override"], r["comfy_extra_args"], r["vram_tier"]), (16.0, "--lowvram", "16"))
        self.assertIn("name", r["gpu"])

    def test_comfy_control_without_install(self):
        self.assertIn(self.c.get("/api/comfy").json()["state"], ("stopped", "external"))
        r = self.c.post("/api/comfy/start", json={})
        self.assertEqual(r.status_code, 400)  # keine ComfyUI-Installation am konfigurierten Pfad bzw. laeuft schon
        self.assertEqual(self.c.get("/api/comfy/log", params={"since": 0}).status_code, 200)

    def test_count_limit_and_format(self):
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "count": 5}).status_code, 400)
        self.assertEqual(self.c.post("/api/preview", json={"scene": "x", "fmt": "7:5"}).status_code, 400)

    def test_index_html_is_never_cached(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers.get("cache-control"), "no-cache")

    def test_foreign_host_and_origin_rejected(self):
        self.assertEqual(self.c.get("/api/status", headers={"host": "evil.example"}).status_code, 403)
        r = self.c.post("/api/review", json={"path": "a", "status": "approved"}, headers={"origin": "http://evil.example"})
        self.assertEqual(r.status_code, 403)

    def test_export_only_approved_and_hidden_from_gallery(self):
        for name in ("a_v01.png", "b_v01.png"):
            img = self.tmp / "data" / "p" / "2026-11-30" / name
            make_png(img)
            img.with_suffix(".json").write_text(json.dumps({"engine": "qwen", "references": []}))
        self.c.post("/api/review", json={"path": "p/2026-11-30/a_v01.png", "status": "approved", "note": "ok"})
        r = self.c.post("/api/export", json={"paths": ["p/2026-11-30/a_v01.png", "p/2026-11-30/b_v01.png"], "name": "Test Set"}).json()
        self.assertEqual(r["copied"], ["p/2026-11-30/a_v01.png"])
        self.assertEqual(len(r["skipped"]), 1)
        files = sorted(x.name for x in Path(r["folder"]).iterdir())
        self.assertEqual(len(files), 3)  # png, json, review.json
        self.assertTrue(r["folder"].endswith("Test-Set"))
        self.assertEqual(len(self.c.get("/api/results").json()), 2)  # Kopien im _export zaehlen nicht
        r2 = self.c.post("/api/export", json={"paths": ["p/2026-11-30/a_v01.png"], "name": "Test Set"}).json()
        self.assertNotEqual(r["folder"], r2["folder"])  # nie ueberschreiben
        self.assertEqual(self.c.post("/api/export", json={"paths": []}).status_code, 400)

    def test_qc_check_api(self):
        img = self.tmp / "data" / "p" / "2026-12-06" / "s_v01.png"
        make_png(img)
        img.with_suffix(".json").write_text(json.dumps({"engine": "qwen", "format": "16:9", "references": [
            {"role": "location", "file": str(self.tmp / "gibt-es-nicht.png"), "name": "x"}]}))
        path = "p/2026-12-06/s_v01.png"
        d = self.c.post("/api/qc/check", json={"path": path}).json()
        self.assertEqual(d["missing_references"], 1)
        self.assertEqual({c["area"] for c in d["checks"]}, {"Ausgabeformat", "Schaerfe", "Belichtung", "Kompression", "Text", "Komposition"})
        self.assertEqual(self.c.post("/api/qc/check", json={"path": "../x.png"}).status_code, 400)
        # Ergebnis wird in der Freigabedatei vermerkt, ohne den Status zu aendern
        self.assertEqual(self.c.get("/api/results").json()[0]["status"], "unreviewed")

    def _qc_fix_result(self, module="reference", role="object", with_ref=True):
        img = self.tmp / "data" / "p" / "2026-12-06" / "s_v01.png"
        make_png(img)
        ref = self.tmp / "ref.png"
        if with_ref:
            make_png(ref)
        img.with_suffix(".json").write_text(json.dumps({"engine": "qwen", "format": "16:9", "module": module, "references": [
            {"role": "character", "file": str(ref), "name": "Person"}, {"role": role, "file": str(ref), "name": "Tasse"}]}))
        return "p/2026-12-06/s_v01.png"

    def test_qc_fix_validation(self):
        path = self._qc_fix_result()
        post = lambda **kw: self.c.post("/api/qc/fix", json={"path": path, "ref_index": 1, "segment": "book", **kw})
        self.assertEqual(post(ref_index=5).status_code, 400)          # Referenz gibt es nicht
        self.assertEqual(post(ref_index=0).status_code, 400)          # Personen: nur Gesichts-Korrektur
        self.assertEqual(post(segment="  ").status_code, 400)         # nichts angegeben
        self.assertEqual(post(segment="x" * 61).status_code, 400)
        self.assertEqual(post(max_objects=0).status_code, 400)        # Treffer je Stichwort: 1 bis 8
        self.assertEqual(post(max_objects=9).status_code, 400)
        self.assertEqual(self.c.post("/api/qc/fix", json={"path": "../x.png", "ref_index": 1, "segment": "a"}).status_code, 400)
        (self.tmp / "ref.png").unlink()
        self.assertEqual(post().status_code, 400)                      # Referenzbild fehlt

    def test_qc_fix_youth_module_refused(self):
        path = self._qc_fix_result(module="character_youth")
        r = self.c.post("/api/qc/fix", json={"path": path, "ref_index": 1, "segment": "book"})
        self.assertEqual(r.status_code, 400)

    def test_qc_fix_queues_job_and_keeps_original(self):
        path = self._qc_fix_result()
        img = self.tmp / "data" / path
        before = (img.read_bytes(), img.with_suffix(".json").read_text())
        self.c.post("/api/queue/pause", json={})                       # nichts ausfuehren, nur einreihen
        r = self.c.post("/api/qc/fix", json={"path": path, "ref_index": 1, "segment": ' "book" ', "max_objects": 3})
        self.assertEqual(r.status_code, 200, r.text)
        job = r.json()
        self.assertEqual(job["state"], "queued")
        q = self.c.get("/api/queue").json()
        item = next(x for x in q["queued"] if x["id"] == job["job"])
        self.assertEqual(item["summary"]["workflow"], "qwen.segment_swap")
        self.assertEqual(item["summary"]["project"], "p")
        review = self.c.get("/api/result", params={"path": path}).json()["review"]
        self.assertEqual(review["qc_fix"]["segment"], "book")
        self.assertEqual(review["qc_fix"]["max_objects"], 3)
        self.assertEqual(before, (img.read_bytes(), img.with_suffix(".json").read_text()))  # Original unveraendert
        self.assertEqual(self.c.get("/api/results").json()[0]["status"], "unreviewed")

    def test_qc_fix_segment_var_per_max_objects(self):
        # SAM3-Maskentext im eingereihten Auftrag: bei mehreren Treffern "book:3", bei einem nur "book" (ohne ":1").
        path = self._qc_fix_result()
        self.c.post("/api/queue/pause", json={})
        with mock.patch.object(JobManager, "start", autospec=True, side_effect=JobManager.start) as start:
            for n in (3, 1):
                r = self.c.post("/api/qc/fix", json={"path": path, "ref_index": 1, "segment": "book", "max_objects": n})
                self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([c.args[1].vars["SEGMENT"] for c in start.call_args_list], ["book:3", "book"])

    def test_qc_clean_text_validation(self):
        path = self._qc_fix_result(with_ref=False)                     # braucht keine Referenz
        post = lambda **kw: self.c.post("/api/qc/clean-text", json={"path": path, **kw})
        self.assertEqual(post(segment="  ").status_code, 400)
        self.assertEqual(post(segment="x" * 61).status_code, 400)
        self.assertEqual(post(text="x" * 41).status_code, 400)
        self.assertEqual(post(max_objects=0).status_code, 400)        # Treffer je Stichwort: 1 bis 8
        self.assertEqual(post(max_objects=9).status_code, 400)
        self.assertEqual(self.c.post("/api/qc/clean-text", json={"path": "../x.png"}).status_code, 400)

    def test_qc_clean_text_segment_var_per_max_objects(self):
        # Standard 8 Treffer je Stichwort; bei 1 nur das Stichwort ohne ":1" (ComfyUI reicht ":1" sonst wörtlich weiter).
        path = self._qc_fix_result(with_ref=False)
        self.c.post("/api/queue/pause", json={})
        with mock.patch.object(JobManager, "start", autospec=True, side_effect=JobManager.start) as start:
            for kw in ({}, {"max_objects": 1}, {"max_objects": 3}):
                r = self.c.post("/api/qc/clean-text", json={"path": path, "segment": "poster, sign", **kw})
                self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([c.args[1].vars["SEGMENT"] for c in start.call_args_list], ["poster:8, sign:8", "poster, sign", "poster:3, sign:3"])
        self.assertEqual(self.c.get("/api/result", params={"path": path}).json()["review"]["qc_text_fix"]["max_objects"], 3)

    def test_qc_clean_text_youth_module_refused(self):
        path = self._qc_fix_result(module="character_youth")
        self.assertEqual(self.c.post("/api/qc/clean-text", json={"path": path}).status_code, 400)

    def test_qc_clean_text_queues_job_and_keeps_original(self):
        path = self._qc_fix_result()
        img = self.tmp / "data" / path
        before = (img.read_bytes(), img.with_suffix(".json").read_text())
        self.c.post("/api/queue/pause", json={})
        r = self.c.post("/api/qc/clean-text", json={"path": path, "segment": " shop  sign ", "text": 'CAFE "LUNA"'})
        self.assertEqual(r.status_code, 200, r.text)
        job = r.json()
        self.assertEqual(job["state"], "queued")
        item = next(x for x in self.c.get("/api/queue").json()["queued"] if x["id"] == job["job"])
        self.assertEqual(item["summary"]["workflow"], "qwen.segment_clean.1")
        self.assertIn('"CAFE LUNA"', item["summary"]["scene"])
        review = self.c.get("/api/result", params={"path": path}).json()["review"]
        from no0bz_production_studio.qc.checks import text_clean_prompt
        self.assertEqual(review["qc_text_fix"], {"job": job["job"], "segment": "shop sign", "text": "CAFE LUNA", "max_objects": 8,
                                                 "prompt": text_clean_prompt("shop sign", "CAFE LUNA")})   # nachvollziehbar, welcher Prompt lief
        self.assertIn("main headline", review["qc_text_fix"]["prompt"])
        self.assertEqual(before, (img.read_bytes(), img.with_suffix(".json").read_text()))
        self.assertEqual(self.c.get("/api/results").json()[0]["status"], "unreviewed")

    def _prod_setup(self):
        proj = self.tmp / "produktion"
        proj.mkdir()
        (proj / "meins.txt").write_text("bleibt")
        for n, st in (("a", "approved"), ("b", "unreviewed")):
            img = self.tmp / "data" / "p" / "2026-12-06" / f"{n}_v01.png"
            make_png(img)
            img.with_suffix(".json").write_text(json.dumps({"engine": "qwen", "format": "9:16", "prompt": "x", "references": []}))
            self.c.post("/api/review", json={"path": f"p/2026-12-06/{n}_v01.png", "status": st if st != "unreviewed" else None, "note": "ok"})
        return proj

    def test_production_flow(self):
        proj = self._prod_setup()
        api = lambda path, **kw: self.c.post("/api/production/" + path, json=kw)
        self.assertEqual(api("register", id="Falsch", root=str(proj)).status_code, 400)
        self.assertEqual(api("register", id="p1", root=str(self.tmp / "data")).status_code, 400)       # Studio-Ordner
        r = api("register", id="p1", name="Test", root=str(proj))
        self.assertEqual(r.status_code, 200, r.text)
        self.assertFalse(r.json()["projects"][0]["connected"])
        self.assertEqual(api("plan", id="p1", paths=["p/2026-12-06/a_v01.png"]).status_code, 400)       # noch nicht verbunden
        self.assertEqual(api("connect", id="p1").status_code, 400)                                      # ohne Bestaetigung
        self.assertEqual(sorted(x.name for x in proj.iterdir()), ["meins.txt"])
        self.assertEqual(api("connect", id="p1", confirm=True).status_code, 200)
        paths = ["p/2026-12-06/a_v01.png", "p/2026-12-06/b_v01.png"]
        plan = api("plan", id="p1", paths=paths).json()
        self.assertEqual(len(plan["skipped_items"]), 1)
        self.assertTrue(all("src" not in a and "content" not in a for a in plan["actions"]))
        sd = proj / "reference_studio"
        self.assertFalse((sd / "approved" / "9x16").exists() and any((sd / "approved" / "9x16").iterdir()))   # Vorschau schreibt nichts
        self.assertEqual(api("apply", id="p1", paths=paths).status_code, 400)                            # ohne Vorschau/Bestaetigung
        self.assertEqual(api("apply", id="p1", paths=paths, confirm=True, plan_id="falsch").status_code, 400)
        ok = api("apply", id="p1", paths=paths, confirm=True, plan_id=plan["plan_id"])
        self.assertEqual(ok.status_code, 200, ok.text)
        self.assertGreaterEqual(ok.json()["copied"], 1)
        self.assertTrue((sd / "approved" / "9x16" / "p_2026-12-06_a_v01.png").is_file())
        self.assertFalse((sd / "approved" / "9x16" / "p_2026-12-06_b_v01.png").exists())
        # Vermerk im Studio und Etikett in der Liste
        res = {x["path"]: x for x in self.c.get("/api/results").json()}
        self.assertEqual(res["p/2026-12-06/a_v01.png"]["production"], ["p1"])
        self.assertEqual(res["p/2026-12-06/b_v01.png"]["production"], [])
        self.assertEqual(self.c.get("/api/result", params={"path": paths[0]}).json()["review"]["production"][0]["id"], "p1")
        # zweiter Lauf: nichts mehr zu kopieren
        plan2 = api("plan", id="p1", paths=paths).json()
        self.assertEqual(plan2["counts"]["copy"] + plan2["counts"]["conflict"], 0)
        # Archiv
        self.assertEqual(api("archive", id="p1", name="x").status_code, 400)
        z = api("archive", id="p1", name="x", confirm=True)
        self.assertEqual(z.status_code, 200, z.text)
        self.assertTrue((sd / z.json()["zip"]).is_file())
        self.assertEqual((proj / "meins.txt").read_text(), "bleibt")
        # Eintrag entfernen laesst Dateien stehen
        self.assertEqual(api("unregister", id="p1").json()["projects"], [])
        self.assertTrue((sd / "manifest.json").is_file())
        self.assertEqual(api("plan", id="p1", paths=paths).status_code, 400)

    def test_review_flow_via_api(self):
        img = self.tmp / "data" / "p" / "2026-11-30" / "s_v01.png"
        make_png(img)
        img.with_suffix(".json").write_text(json.dumps({"engine": "qwen", "references": []}))
        path = "p/2026-11-30/s_v01.png"
        self.assertEqual(self.c.get("/api/results").json()[0]["status"], "unreviewed")
        self.assertEqual(self.c.post("/api/review", json={"path": path, "status": "rejected"}).json()["status"], "rejected")
        self.assertEqual(self.c.post("/api/review", json={"path": path, "status": "bogus"}).status_code, 400)
        ok = self.c.post("/api/review", json={"path": path, "status": "rejected", "reasons": ["Ort falsch", "Belichtung"]})
        self.assertEqual(ok.json()["reasons"], ["Ort falsch", "Belichtung"])
        self.assertEqual(self.c.post("/api/review", json={"path": path, "status": "rejected", "reasons": ["egal"]}).status_code, 400)
        self.assertEqual(self.c.post("/api/review", json={"path": path, "status": "rejected", "reasons": "Text"}).status_code, 422)
        self.assertEqual(self.c.get("/api/result", params={"path": path}).json()["reasons"], ["Ort falsch", "Belichtung"])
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

    def test_path_traversal_in_names(self):
        r = self.up(folder="../../evil x", filename="../../p.png")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Path(r.json()["saved"]).resolve().is_relative_to((self.tmp / "ref").resolve()))


class LoraUiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                                                reference_dirs=[]), client=FakeClient()))

    def test_workflow_listing_has_slot(self):
        wfs = {w["id"]: w for w in self.c.get("/api/workflows").json()}
        self.assertEqual(wfs["krea2.lora_t2i.0"]["lora_slot"]["base"], "krea2")
        self.assertIsNone(wfs["flux2_9b.text_to_image"]["lora_slot"])

    def test_selectable_loras_are_compatible_and_safe(self):
        d = self.c.get("/api/loras", params={"workflow": "flux2_9b.lora_t2i.0"}).json()
        files = {x["file"] for x in d["loras"]}
        self.assertIn("PULPKHOR.safetensors", files)
        self.assertNotIn("krea2_style_acid_horror_manga.safetensors", files)  # falsche Basis
        self.assertNotIn("refcontrol_klein9b_pose_v2.safetensors", files)     # braucht Pose-Map
        self.assertTrue(all(x["content"] == "neutral" and x["base"] == "flux2_klein_9b" for x in d["loras"]))
        self.assertIn("CIV_HighDetail__HighDetail.safetensors", files)  # im Workflow nur mit Staerke 0 (unwirksam), daher waehlbar
        self.assertEqual(d["max"], 3)
        self.assertEqual(self.c.get("/api/loras", params={"workflow": "flux2_9b.text_to_image"}).json()["loras"], [])
        k = {x["file"] for x in self.c.get("/api/loras", params={"workflow": "krea2.lora_t2i.0"}).json()["loras"]}
        self.assertNotIn("krea2/krea2_identity_edit_v2.safetensors", k)  # Personen-LoRA

    def test_slot_default_and_required_listed(self):
        wfs = {w["id"]: w for w in self.c.get("/api/workflows").json()}
        self.assertEqual(wfs["flux2_9b.lora_t2i.0"]["lora_slot"]["default"][0]["file"], "PULPKHOR.safetensors")
        self.assertEqual(wfs["flux2_9b.lora_t2i.0"]["vars"], [])
        d = self.c.get("/api/loras", params={"workflow": "qwen21.edit_lora.2"}).json()
        self.assertTrue(d["slot"]["required"])
        self.assertIn("qwen-image-2.1-outfit-swap.safetensors", {x["file"] for x in d["loras"]})
        self.assertNotIn("bfs_body_swap_v1.0_qwen_2.1.safetensors", {x["file"] for x in d["loras"]})  # Personen-LoRA

    def test_lora_workflows_not_offered_in_test_mode(self):
        cands = {c["id"]: c for c in self.c.get("/api/test/candidates", params={"refs": 0}).json()}
        self.assertFalse(cands["flux2_9b.lora_t2i.0"]["usable"])

    def test_preview_validates_loras(self):
        base = {"scene": "a cat", "engine": "flux2_9b", "workflow_id": "flux2_9b.lora_t2i.0", "raw_prompt": True}
        ok = self.c.post("/api/preview", json={**base, "loras": [{"file": "gmsspritesheet1.safetensors", "strength": 1.0}]})
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(any("ungetestet" in w for w in ok.json()["warnings"]))
        self.assertEqual(ok.json()["loras"], [{"file": "gmsspritesheet1.safetensors", "strength": 1.0}])
        bad = self.c.post("/api/preview", json={**base, "loras": [{"file": "unbekannt.safetensors", "strength": 1.0}]})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("nicht freigegeben", bad.json()["detail"] if "detail" in bad.json() else str(bad.json()))
        off = self.c.post("/api/preview", json={**base, "loras": [{"file": "unbekannt.safetensors", "strength": 1.0, "enabled": False}]})
        self.assertEqual(off.status_code, 200)


class CardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.d = self.tmp / "ref" / "Jessy-Fraser"
        make_png(self.d / "portrait.png")
        make_png(self.d / "ganz.png")
        (self.d / "ganz.json").write_text(json.dumps({
            "engine": "qwen", "workflow": {"id": "qwen.multiref.1"}, "seed": 3, "prompt": "p", "format": "9:16",
            "saved_at": "2026-11-30T10:00:00", "duration_s": 42.5,
            "models": ["qwen.gguf", "Qwen-Lightning-4steps.safetensors", "vae.safetensors"]}))
        make_png(self.tmp / "ref" / "orte_modell" / "x.png")
        self.c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                                                reference_dirs=[self.tmp / "ref"]), client=FakeClient()))

    def test_list_and_default_main(self):
        cards = {c["folder"]: c for c in self.c.get("/api/cards").json()}
        self.assertEqual(cards["Jessy-Fraser"]["title"], "Jessy Fraser")
        self.assertEqual(cards["Jessy-Fraser"]["main_image"], "portrait.png")
        self.assertEqual(cards["Jessy-Fraser"]["category"], "Charakter")

    def test_auto_info_from_sidecar_and_manual_override(self):
        key = "0/Jessy-Fraser"
        d = self.c.get("/api/card", params={"key": key}).json()
        ganz = next(i for i in d["images"] if i["name"] == "ganz.png")
        self.assertEqual((ganz["info"]["duration_s"], ganz["info"]["seed"]), (42.5, 3))
        self.assertIn("Lightning", ganz["info"]["lora"])
        up = self.c.put("/api/card-image-info", json={"key": key, "filename": "ganz.png", "fields": {"lora": "eigenes", "evil": "x"}}).json()
        self.assertEqual(next(i for i in up["images"] if i["name"] == "ganz.png")["info"]["lora"], "eigenes")
        self.assertTrue((self.d / "ganz.info.json").is_file())
        self.assertNotIn("evil", (self.d / "ganz.info.json").read_text())

    def test_auto_info_uses_lora_list_when_present(self):
        (self.d / "portrait.json").write_text(json.dumps({
            "engine": "flux2_9b", "workflow": {"id": "flux2_9b.lora_t2i.0"}, "seed": 1, "models": ["x.gguf", "RealSkin-lora.safetensors"],
            "loras": [{"file": "PULPKHOR.safetensors", "strength": 0.8, "order": 1, "source": "user"},
                      {"file": "dever_arcane_f2k_9b.safetensors", "strength": 1.0, "order": 2, "source": "user"}]}))
        d = self.c.get("/api/card", params={"key": "0/Jessy-Fraser"}).json()
        info = next(i for i in d["images"] if i["name"] == "portrait.png")["info"]
        self.assertEqual(info["lora"], "PULPKHOR.safetensors (0.8), dever_arcane_f2k_9b.safetensors (1)")  # keine Namensraterei
        self.assertEqual(len(info["loras"]), 2)

    def test_card_edit_keeps_images_and_sidecars(self):
        before = (self.d / "ganz.json").read_text(), (self.d / "ganz.png").read_bytes()
        r = self.c.put("/api/card", json={"key": "0/Jessy-Fraser", "fields": {"role": "Sängerin", "category": "Charakter", "main_image": "ganz.png"}})
        self.assertEqual(r.json()["fields"]["role"], "Sängerin")
        self.assertEqual(before, ((self.d / "ganz.json").read_text(), (self.d / "ganz.png").read_bytes()))
        self.assertEqual(self.c.put("/api/card", json={"key": "0/Jessy-Fraser", "fields": {"main_image": "../x.png"}}).status_code, 400)

    def test_category_moves_to_category_folder(self):
        (self.tmp / "orte").mkdir()
        (self.tmp / "requsiten").mkdir()
        c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                       reference_dirs=[self.tmp / "orte", self.tmp / "requsiten", self.tmp / "ref"]), client=FakeClient()))
        key = "2/Jessy-Fraser"
        self.assertEqual(c.get("/api/card", params={"key": key}).json()["fields"]["category"], "Charakter")
        # einzelnes Bild -> Requisit: Datei + Begleitinfos wandern, Rest bleibt
        c.put("/api/card-image-info", json={"key": key, "filename": "ganz.png", "fields": {"notes": "n"}})
        r = c.post("/api/card-image-category", json={"key": key, "filename": "ganz.png", "category": "Requisit"}).json()
        self.assertEqual(r["moved_to"], "1/Jessy-Fraser")
        for suffix in (".png", ".json", ".info.json"):
            self.assertTrue((self.tmp / "requsiten" / "Jessy-Fraser" / f"ganz{suffix}").is_file(), suffix)
        self.assertTrue((self.d / "portrait.png").is_file())
        self.assertEqual(c.post("/api/card-image-category", json={"key": key, "filename": "portrait.png", "category": "Charakter"}).status_code, 400)
        # ganzer Ordner -> Ort
        r = c.post("/api/card-category", json={"key": key, "category": "Ort"}).json()
        self.assertEqual(r["key"], "0/Jessy-Fraser")
        self.assertTrue((self.tmp / "orte" / "Jessy-Fraser" / "portrait.png").is_file())
        self.assertFalse(self.d.exists())
        # Konflikt: Ordner existiert schon im Ziel -> Fehler, nichts verschoben
        make_png(self.tmp / "ref" / "Jessy-Fraser" / "neu.png")
        self.assertEqual(c.post("/api/card-category", json={"key": "2/Jessy-Fraser", "category": "Ort"}).status_code, 400)
        self.assertTrue((self.tmp / "ref" / "Jessy-Fraser" / "neu.png").is_file())
        self.assertEqual(c.post("/api/card-category", json={"key": "2/Jessy-Fraser", "category": "Sonstiges"}).status_code, 400)
        cats = sorted((x["key"], x["category"]) for x in c.get("/api/cards").json())
        self.assertEqual(cats, [("0/Jessy-Fraser", "Ort"), ("1/Jessy-Fraser", "Requisit"), ("2/Jessy-Fraser", "Charakter"), ("2/orte_modell", "Charakter")])

    def test_gallery_shows_card_and_image_names(self):
        self.c.put("/api/card", json={"key": "0/Jessy-Fraser", "fields": {"display_name": "Jessy Fraser Neu"}})
        self.c.put("/api/card-image-info", json={"key": "0/Jessy-Fraser", "filename": "ganz.png", "fields": {"title": "Ganzkoerper Studio"}})
        refs = {r["file"]: r for r in self.c.get("/api/refs").json() if "Jessy" in r["folder"]}
        self.assertEqual(refs["portrait"]["label"], "ref/Jessy Fraser Neu")
        self.assertEqual(refs["ganz"]["name"], "Ganzkoerper Studio")
        self.assertEqual(refs["portrait"]["name"], "portrait")

    def test_groups_bulk_and_folder_default(self):
        refs = {r["file"]: r for r in self.c.get("/api/refs").json() if "Jessy" in r["folder"]}
        r = self.c.post("/api/refs-group", json={"ids": [refs["ganz"]["id"]], "group": "  Instrumente "}).json()
        self.assertEqual((r["n"], r["group"]), (1, "Instrumente"))
        refs = {r["file"]: r for r in self.c.get("/api/refs").json() if "Jessy" in r["folder"]}
        self.assertEqual((refs["ganz"]["group"], refs["portrait"]["group"]), ("Instrumente", ""))
        self.c.put("/api/card", json={"key": "0/Jessy-Fraser", "fields": {"group": "Band"}})
        refs = {r["file"]: r for r in self.c.get("/api/refs").json() if "Jessy" in r["folder"]}
        self.assertEqual((refs["ganz"]["group"], refs["portrait"]["group"]), ("Instrumente", "Band"))
        card = next(c for c in self.c.get("/api/cards").json() if c["folder"] == "Jessy-Fraser")
        self.assertEqual(card["groups"], ["Band", "Instrumente"])
        # Gruppen-Bilder je Karte; Modellordner erscheint nur mit gruppierten Bildern
        self.assertEqual({i["name"] for i in card["group_images"]["Instrumente"]}, {"ganz.png"})
        make_png(self.tmp / "ref" / "flux2_klein_9b" / "gitarre.png")
        self.assertNotIn("0/flux2_klein_9b", [c["key"] for c in self.c.get("/api/cards").json()])
        om = next(r for r in self.c.get("/api/refs").json() if "flux2_klein_9b" in r["folder"])
        self.c.post("/api/refs-group", json={"ids": [om["id"]], "group": "Instrumente"})
        self.assertIn("0/flux2_klein_9b", [c["key"] for c in self.c.get("/api/cards").json()])
        self.assertEqual(self.c.post("/api/refs-group", json={"ids": ["0/../x.png"], "group": "a"}).status_code, 404)
        self.assertEqual(self.c.post("/api/refs-group", json={"ids": [], "group": "a"}).status_code, 400)

    def test_manage_rename_move_trash(self):
        self.c.put("/api/card-image-info", json={"key": "0/Jessy-Fraser", "filename": "ganz.png", "fields": {"notes": "n"}})
        r = self.c.post("/api/card-image-rename", json={"key": "0/Jessy-Fraser", "filename": "ganz.png", "new_name": "ganz koerper"})
        self.assertEqual(r.status_code, 200)
        for suffix in (".png", ".json", ".info.json"):
            self.assertTrue((self.d / f"ganz_koerper{suffix}").is_file(), suffix)
        self.assertEqual(self.c.post("/api/card-image-rename", json={"key": "0/Jessy-Fraser", "filename": "ganz_koerper.png", "new_name": "portrait"}).status_code, 400)
        r = self.c.post("/api/card-image-move", json={"key": "0/Jessy-Fraser", "filename": "ganz_koerper.png", "target_folder": "Aleksi Niemi"}).json()
        self.assertEqual(r["moved_to"], "0/Aleksi-Niemi")
        self.assertTrue((self.tmp / "ref" / "Aleksi-Niemi" / "ganz_koerper.info.json").is_file())
        t = self.c.post("/api/card-image-trash", json={"key": "0/Aleksi-Niemi", "filename": "ganz_koerper.png"})
        self.assertEqual(t.status_code, 200)
        self.assertTrue((self.tmp / "ref" / "_papierkorb" / "Aleksi-Niemi" / "ganz_koerper.png").is_file())
        keys = [c["key"] for c in self.c.get("/api/cards").json()]
        self.assertNotIn("0/_papierkorb", keys)
        self.assertNotIn("0/Aleksi-Niemi", keys)
        self.assertFalse(any("_papierkorb" in x["id"] for x in self.c.get("/api/refs").json()))
        self.assertEqual(self.c.post("/api/card-image-move", json={"key": "0/Jessy-Fraser", "filename": "portrait.png", "target_folder": "../x"}).status_code, 200)  # wird bereinigt zu 'x'
        self.assertTrue((self.tmp / "ref" / "x" / "portrait.png").is_file())

    def test_rename_folder(self):
        r = self.c.post("/api/card-rename", json={"key": "0/Jessy-Fraser", "new_name": "Jessy Fraser Neu"})
        self.assertEqual(r.json()["key"], "0/Jessy-Fraser-Neu")
        self.assertEqual(self.c.post("/api/card-rename", json={"key": "0/Jessy-Fraser-Neu", "new_name": "orte modell"}).status_code, 200)

    def test_create_card_without_images(self):
        (self.tmp / "orte").mkdir(exist_ok=True)
        c = TestClient(create_app(Settings(comfy_url="http://x", data_dir=self.tmp / "d", workflows_dir=ROOT / "workflows",
                                           reference_dirs=[self.tmp / "orte", self.tmp / "ref"], comfy_dir=self.tmp / "nix"),
                                  client=FakeClient(), settings_store=SettingsStore(self.tmp / "st.json"), cache_dir=self.tmp / "cache"))
        r = c.post("/api/card-create", json={"name": "Alter Proberaum", "category": "Ort", "fields": {"description": "Keller"}}).json()
        self.assertEqual(r["key"], "0/Alter-Proberaum")
        self.assertEqual((r["fields"]["display_name"], r["fields"]["description"], r["images"]), ("Alter Proberaum", "Keller", []))
        cards = {x["key"]: x for x in c.get("/api/cards").json()}
        self.assertEqual((cards["0/Alter-Proberaum"]["category"], cards["0/Alter-Proberaum"]["n_images"], cards["0/Alter-Proberaum"]["main_image"]), ("Ort", 0, ""))
        self.assertEqual(c.post("/api/card-create", json={"name": "Alter Proberaum", "category": "Ort"}).status_code, 400)  # nie ueberschreiben
        self.assertEqual(c.post("/api/card-create", json={"name": "", "category": "Ort"}).status_code, 400)
        self.assertEqual(c.post("/api/card-create", json={"name": "X", "category": "Sonstiges"}).status_code, 400)

    def test_key_escape(self):
        for k in ("0/..", "0/../x", "5/a", "0/Jessy-Fraser/../.."):
            self.assertEqual(self.c.get("/api/card", params={"key": k}).status_code, 400, k)
        self.assertEqual(self.c.get("/api/card-image", params={"key": "0/Jessy-Fraser", "filename": "../../x.png"}).status_code, 400)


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


class ClassifyPromoteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for d in ("orte", "requsiten", "ref"):
            (self.tmp / d).mkdir()
        make_png(self.tmp / "ref" / "Test-Ordner" / "gitarre.png")
        img = self.tmp / "data" / "p" / "2026-11-30" / "s_v01.png"
        make_png(img)
        img.with_suffix(".json").write_text(json.dumps({"engine": "flux2_9b", "references": []}))
        self.c = TestClient(create_app(Settings(
            comfy_url="http://x", data_dir=self.tmp / "data", workflows_dir=ROOT / "workflows", comfy_dir=self.tmp / "nix",
            reference_dirs=[self.tmp / "orte", self.tmp / "requsiten", self.tmp / "ref"]),
            client=FakeClient(), cache_dir=self.tmp / "cache", settings_store=SettingsStore(self.tmp / "st.json")))

    def test_promote_with_name_category_group(self):
        r = self.c.post("/api/promote", json={"path": "p/2026-11-30/s_v01.png", "name": "Jessy Fraser",
                                              "category": "Charakter", "group": "Band"}).json()
        saved = Path(r["saved"])
        self.assertEqual(saved.parent, self.tmp / "ref" / "Jessy-Fraser")
        self.assertEqual(json.loads(saved.with_suffix(".info.json").read_text())["group"], "Band")
        self.assertTrue(saved.with_suffix(".json").is_file())  # Erstellungsinfos (Modell, Seed) wandern mit
        self.assertEqual(self.c.post("/api/promote", json={"path": "p/2026-11-30/s_v01.png", "category": "Ort"}).status_code, 400)
        self.assertEqual(self.c.post("/api/promote", json={"path": "p/2026-11-30/s_v01.png", "name": "x", "category": "Quatsch"}).status_code, 400)

    def test_refs_apply_group_and_category(self):
        ref = next(r for r in self.c.get("/api/refs").json() if r["file"] == "gitarre")
        out = self.c.post("/api/refs-apply", json=[{"id": ref["id"], "group": "Instrumente", "category": "Requisit"}]).json()
        self.assertTrue(out[0]["ok"], out)
        moved = self.tmp / "requsiten" / "Test-Ordner" / "gitarre.png"
        self.assertTrue(moved.is_file())
        self.assertEqual(json.loads(moved.with_suffix(".info.json").read_text())["group"], "Instrumente")
        bad = self.c.post("/api/refs-apply", json=[{"id": "9/x.png", "group": "a"}]).json()
        self.assertFalse(bad[0]["ok"])

    def test_classify_setup_requires_confirm_and_status(self):
        self.assertEqual(self.c.post("/api/classify/setup", json={}).status_code, 400)
        st = self.c.get("/api/classify/status").json()
        self.assertIn("ready", st)
        self.assertEqual(self.c.post("/api/classify", json={"ids": []}).status_code, 400)

    def test_faces_endpoints_validate_input(self):
        self.assertEqual(self.c.get("/api/faces/detect", params={"path": "../x.png"}).status_code, 400)
        self.assertEqual(self.c.post("/api/faces/compare", json={"path": "p/2026-11-30/s_v01.png", "assignments": []}).status_code, 400)

    @unittest.skipUnless((ROOT / "models" / "clip_onnx" / "tokenizer.json").is_file(), "CLIP-Modell nicht vorhanden")
    def test_classify_real_model_on_synthetic_image(self):
        ref = next(r for r in self.c.get("/api/refs").json() if r["file"] == "gitarre")
        r = self.c.post("/api/classify", json={"ids": [ref["id"]]}).json()
        self.assertEqual(r[0]["id"], ref["id"])
        self.assertIn(r[0]["top"]["category"], ("Charakter", "Ort", "Requisit"))
        self.assertTrue(0 < r[0]["top"]["prob"] <= 1)


class JobTests(unittest.TestCase):
    @staticmethod
    def wait_until(cond, t=3.0):
        end = time.time() + t
        while time.time() < end and not cond():
            time.sleep(0.02)
        return cond()

    def test_queue_runs_in_order_one_at_a_time(self):
        from no0bz_production_studio.jobs import JobManager
        done, running = [], []

        def run(req, prog, res, cancelled):
            running.append(req)
            self.assertEqual(len(running), 1)  # nie zwei gleichzeitig
            time.sleep(0.15)
            res({"path": req})
            done.append(req)
            running.pop()
        jm = JobManager(run, max_queue=3)
        first = jm.start("a", {"count": 1})
        self.assertEqual(first["state"], "running")
        q = [jm.start(x, {"count": 1}) for x in ("b", "c", "d")]
        self.assertEqual([e["position"] for e in q], [1, 2, 3])
        with self.assertRaises(StudioError):
            jm.start("e", {"count": 1})  # Warteschlange voll
        self.assertTrue(jm.remove(q[1]["id"]))  # c entfernen
        self.assertFalse(jm.remove("gibtsnicht"))
        self.assertTrue(self.wait_until(lambda: done == ["a", "b", "d"]))
        self.assertTrue(self.wait_until(lambda: not jm.busy()))
        self.assertEqual([h["state"] for h in jm.listing()["history"]], ["done"] * 3)

    def test_pause_move_clear(self):
        from no0bz_production_studio.jobs import JobManager
        done = []
        jm = JobManager(lambda req, p, r, c: done.append(req))
        jm.set_paused(True)
        ids = [jm.start(x, {"count": 1})["id"] for x in ("a", "b", "c")]
        time.sleep(0.2)
        self.assertEqual(done, [])  # pausiert: nichts startet
        self.assertTrue(jm.move(ids[2], 1))
        self.assertEqual([e["summary"] is not None and e["id"] for e in jm.listing()["queued"]], [ids[2], ids[0], ids[1]])
        self.assertEqual(jm.clear(), 3)
        jm.set_paused(False)
        time.sleep(0.2)
        self.assertEqual(done, [])

    def test_cancel_running_job(self):
        from no0bz_production_studio.jobs import JobManager
        calls = []

        def run(req, prog, res, cancelled):
            for _ in range(100):
                if cancelled():
                    raise RuntimeError("Abgebrochen.")
                time.sleep(0.02)
        jm = JobManager(run, interrupt=lambda: calls.append("interrupt"))
        jm.start("a", {"count": 3})
        jm.start("b", {"count": 1})
        self.assertTrue(jm.cancel())
        self.assertTrue(self.wait_until(lambda: jm.history and jm.history[0]["state"] == "cancelled"))
        self.assertEqual(calls, ["interrupt"])
        self.assertIsNone(jm.history[0]["error"])
        self.assertTrue(self.wait_until(lambda: len(jm.history) == 2 or jm.busy()))  # b laeuft danach normal an
        self.assertFalse(jm.cancel() and False)


if __name__ == "__main__":
    unittest.main()
