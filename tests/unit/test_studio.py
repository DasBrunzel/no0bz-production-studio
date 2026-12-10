import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.engine import Engine, GenerationRequest  # noqa: E402
from no0bz_production_studio.errors import ComfyConnectionError, ComfyError, WorkflowError  # noqa: E402
from no0bz_production_studio.formats import resolve_size  # noqa: E402
from no0bz_production_studio.results import ResultStore  # noqa: E402
from no0bz_production_studio.roles import Reference, build_prompt  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402


class FakeHttp:
    """Simuliert ComfyUI: speichert Aufrufe, liefert vorbereitete Antworten."""
    def __init__(self, nodes, prompt_status=200, history_ok=True):
        self.nodes, self.calls, self.prompt_status, self.history_ok = nodes, [], prompt_status, history_ok
        self.queued = []

    def __call__(self, method, url, data=None, headers=None, timeout=60):
        self.calls.append((method, url))
        path = url.split("8188", 1)[-1]
        if path == "/object_info":
            return 200, json.dumps({n: {} for n in self.nodes}).encode()
        if path == "/upload/image":
            return 200, json.dumps({"name": "up.png"}).encode()
        if path == "/prompt":
            if self.prompt_status != 200:
                return self.prompt_status, json.dumps({"error": {"message": "bad"}, "node_errors": {
                    "7": {"class_type": "KSampler", "errors": [{"message": "Value too small", "details": "steps"}]}}}).encode()
            self.queued.append(json.loads(data)["prompt"])
            return 200, json.dumps({"prompt_id": "p1"}).encode()
        if path.startswith("/history/"):
            st = {"status_str": "success" if self.history_ok else "error"}
            return 200, json.dumps({"p1": {"status": st, "outputs": {"9": {"images": [
                {"filename": "x_composite_1.png", "subfolder": "", "type": "output"}]}}}}).encode()
        if path.startswith("/view"):
            return 200, b"PNGDATA"
        return 404, b"{}"


def make_ref(tmp, name="a.png"):
    p = Path(tmp) / name
    p.write_bytes(b"img-" + name.encode())
    return str(p)


class TestFormats(unittest.TestCase):
    def test_sizes_divisible_by_16(self):
        for fmt in ("16:9", "9:16", "4:3", "3:4", "1:1"):
            for q in ("standard", "hd"):
                w, h = resolve_size(fmt, q)
                self.assertEqual((w % 16, h % 16), (0, 0))
                a, b = (int(x) for x in fmt.split(":"))
                self.assertAlmostEqual(w / h, a / b, places=2)

    def test_unknown(self):
        with self.assertRaises(WorkflowError):
            resolve_size("7:5")

    def test_cap_edge(self):
        from no0bz_production_studio.formats import cap_edge
        self.assertEqual(cap_edge(1280, 720, 1024), (1024, 576))
        self.assertEqual(cap_edge(720, 1280, 1024), (576, 1024))
        self.assertEqual(cap_edge(1280, 1280, 1024), (1024, 1024))
        self.assertEqual(cap_edge(768, 1024, 1024), (768, 1024))  # schon klein genug
        self.assertEqual(cap_edge(1536, 864, None), (1536, 864))  # ohne Grenze unveraendert


class TestRoles(unittest.TestCase):
    def test_prompt_names_images_and_protection(self):
        refs = [Reference("a", "character", "Kade"), Reference("b", "object"), Reference("c", "location")]
        p = build_prompt("He plays bass.", refs, single_subject=True)
        self.assertIn("Image 1 shows the person (Kade)", p)
        self.assertIn("Image 2 shows the object", p)
        self.assertIn("Image 3 shows the location", p)
        self.assertIn("no other people", p)
        self.assertIn("He plays bass.", p)

    def test_filter_words_and_realism(self):
        from no0bz_production_studio.roles import REALISM_SUFFIX, filter_words
        self.assertEqual(filter_words("A cinematic, dramatic sunset"), ["cinematic", "dramatic"])
        self.assertEqual(filter_words("plain rooftop"), [])
        self.assertIn("no filter", REALISM_SUFFIX)

    def test_bad_role_and_empty_scene(self):
        with self.assertRaises(WorkflowError):
            Reference("a", "monster")
        with self.assertRaises(WorkflowError):
            build_prompt("  ", [])


class TestWorkflows(unittest.TestCase):
    def setUp(self):
        self.reg = WorkflowRegistry(ROOT / "workflows")

    def test_every_workflow_renders_and_is_complete(self):
        for s in self.reg.specs:
            vals = {"PROMPT": 'a "quoted"\nprompt', "SEED": 5, "WIDTH": 1280, "HEIGHT": 720, "SEGMENT": "bass", "THRESHOLD": 0.5,
                    "DENOISE": 0.3, "MEGAPIXELS": 2.0, "STRENGTH": 1.0, "SCENE_MP": 2.0, "SHEET_W": 3072, "SHEET_H": 1536, "VID_W": 640, "VID_H": 352, "FRAMES": 22, "STEPS": 10, "CFG": 4.0, "RESOLUTION": 1024, "REFSIZE": "max", "LORA": "x.safetensors", "AUDIO": "m.wav", "AUDIO_SECS": 2.0, "VIDEO": "clip.mp4", "PLACE": "aligned (trained)", "BOOST": 4.0}
            vals.update({f"REF{i}": f"r{i}.png" for i in range(1, 11)})
            wf = s.render(vals)
            self.assertTrue(all("class_type" in n for n in wf.values()), s.id)
            used = {n["class_type"] for n in wf.values()}
            if s.data.get("lora_slot"):
                used.add("LoraLoaderModelOnly")  # kommt erst mit der Auswahl zur Laufzeit hinzu
            self.assertEqual(set(s.nodes), used, s.id)
            self.assertIn("version", s.data)
            self.assertTrue(s.models)

    def test_var_ui_checks(self):
        spec = self.reg.get("krea2.identity_edit.2")
        ok = {**spec.defaults}
        spec.check_vars(ok)  # Standardwerte sind gueltig
        spec.check_vars({**ok, "PLACE": "beside (right of target)", "BOOST": "2.5"})
        for bad in ({"PLACE": "irgendwo"}, {"BOOST": 0.5}, {"BOOST": 9}, {"BOOST": "viel"}):
            with self.assertRaises(WorkflowError, msg=str(bad)):
                spec.check_vars({**ok, **bad})
        for s in self.reg.specs:  # jede Auswahlliste enthaelt den Standardwert
            for k, ui in (s.data.get("var_ui") or {}).items():
                if ui.get("choices") and k in s.defaults:
                    self.assertIn(s.defaults[k], [c["value"] for c in ui["choices"]], s.id)

    def test_numbers_stay_numbers(self):
        wf = self.reg.get("qwen.multiref.2").render(
            {"PROMPT": "x", "SEED": 5, "WIDTH": 1280, "HEIGHT": 720, "REF1": "a", "REF2": "b"})
        self.assertEqual(wf["20"]["inputs"]["seed"], 5)
        self.assertEqual(wf["16"]["inputs"]["width"], 1280)

    def test_float_placeholders_and_refine_defaults(self):
        spec = self.reg.get("flux2.refine")
        self.assertEqual(spec.defaults["DENOISE"], 0.3)
        wf = spec.render({"PROMPT": "x", "SEED": 1, "REF1": "a", **spec.defaults})
        self.assertEqual(wf["20"]["inputs"]["denoise"], 0.3)
        self.assertEqual(wf["13"]["inputs"]["megapixels"], 2.0)
        self.assertEqual(self.reg.select("flux2", "refine", 1).id, "flux2.refine")

    def test_missing_value(self):
        with self.assertRaises(WorkflowError):
            self.reg.get("qwen.multiref.2").render({"PROMPT": "x"})

    def test_select(self):
        self.assertEqual(self.reg.select("qwen", "generate", 3).id, "qwen.multiref.3")
        self.assertEqual(self.reg.select("flux2", "generate", 0).id, "flux2.text_to_image")
        with self.assertRaises(WorkflowError):
            self.reg.select("qwen", "generate", 5)
        with self.assertRaises(WorkflowError):
            self.reg.get("nope")


class TestResults(unittest.TestCase):
    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as t:
            st = ResultStore(Path(t))
            a = st.save("proj", "scene", b"1", {"k": 1})
            b = st.save("proj", "scene", b"2", {"k": 2})
            self.assertNotEqual(a, b)
            self.assertEqual(a.read_bytes(), b"1")
            self.assertTrue(a.with_suffix(".json").is_file())
            self.assertTrue(a.name.endswith("_v01.png") and b.name.endswith("_v02.png"))

    def test_safe_names(self):
        with tempfile.TemporaryDirectory() as t:
            p = ResultStore(Path(t)).save("../evil", "a/b", b"x", {})
            self.assertTrue(str(p).startswith(t))


class TestClient(unittest.TestCase):
    def test_connection_error_is_readable(self):
        def boom(*a, **k):
            raise ComfyConnectionError("ComfyUI ist nicht erreichbar")
        with self.assertRaises(ComfyConnectionError):
            ComfyClient(http=boom).status()

    def test_rejected_workflow_explains_node(self):
        c = ComfyClient("http://x:8188", http=FakeHttp([], prompt_status=400))
        with self.assertRaises(ComfyError) as e:
            c.queue({})
        self.assertIn("KSampler", str(e.exception))

    def test_failed_run_and_timeout(self):
        c = ComfyClient("http://x:8188", http=FakeHttp([], history_ok=False), sleep=lambda s: None)
        with self.assertRaises(ComfyError):
            c.wait("p1")
        class Never(FakeHttp):
            def __call__(self, method, url, *a, **k):
                if "/history/" in url:
                    return 200, b"{}"
                return super().__call__(method, url, *a, **k)
        c2 = ComfyClient("http://x:8188", http=Never([]), sleep=lambda s: None)
        with self.assertRaises(ComfyError):
            c2.wait("p1", timeout=0)

    def test_upload_missing_file(self):
        with self.assertRaises(ComfyError):
            ComfyClient("http://x:8188", http=FakeHttp([])).upload_image("/does/not/exist.png")


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reg = WorkflowRegistry(ROOT / "workflows")
        all_nodes = {n for s in self.reg.specs for n in s.nodes}
        self.http = FakeHttp(all_nodes)
        self.client = ComfyClient("http://x:8188", http=self.http, sleep=lambda s: None)
        self.engine = Engine(self.client, self.reg, ResultStore(Path(self.tmp.name) / "data"))

    def tearDown(self):
        self.tmp.cleanup()

    def req(self, **kw):
        refs = [Reference(make_ref(self.tmp.name, "k.png"), "character", "Kade"),
                Reference(make_ref(self.tmp.name, "b.png"), "object", "Bass")]
        d = dict(scene="plays bass", refs=refs, fmt="9:16", seed=10, project="p", name="s")
        d.update(kw)
        return GenerationRequest(**d)

    def test_end_to_end_saves_image_and_metadata(self):
        out = self.engine.generate(self.req())
        self.assertEqual(len(out), 1)
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertEqual(meta["workflow"]["id"], "qwen.multiref.2")
        self.assertEqual(meta["seed"], 10)
        self.assertEqual(meta["status"], "unreviewed")
        self.assertEqual(len(meta["references"]), 2)
        self.assertEqual(len(meta["references"][0]["sha256"]), 64)
        wf = self.http.queued[0]
        self.assertEqual((wf["16"]["inputs"]["width"], wf["16"]["inputs"]["height"]), (720, 1280))

    def test_video_output_is_saved_next_to_still(self):
        orig = self.http.__call__

        def with_video(method, url, data=None, headers=None, timeout=60):
            if url.split("8188", 1)[-1].startswith("/history/"):
                return 200, json.dumps({"p1": {"status": {"status_str": "success"}, "outputs": {
                    "15": {"images": [{"filename": "h3_video_00001.mp4", "subfolder": "", "type": "output"}]},
                    "13": {"images": [{"filename": "h3_video_still_00001.png", "subfolder": "", "type": "output"}]}}}}).encode()
            return orig(method, url, data, headers, timeout)
        self.client = ComfyClient("http://x:8188", http=with_video, sleep=lambda s: None)
        self.engine = Engine(self.client, self.reg, ResultStore(Path(self.tmp.name) / "data"))
        refs = [Reference(make_ref(self.tmp.name, f"r{i}.png"), "character", "") for i in range(2)]
        out = self.engine.generate(GenerationRequest(scene="x", refs=refs, fmt="16:9", seed=1, project="p", name="clip", workflow_id="h3.ref2video.2",
                                                     vars={"VID_W": 640, "VID_H": 352, "FRAMES": 22}, raw_prompt=True))
        png = Path(out[0]["path"])
        self.assertEqual(png.suffix, ".png")
        self.assertTrue(png.with_suffix(".mp4").is_file())
        self.assertTrue(json.loads(png.with_suffix(".json").read_text())["video"])
        self.assertEqual(self.http.queued[-1]["5"]["inputs"]["length"], 22)

    def test_count_increments_seed_and_limit(self):
        out = self.engine.generate(self.req(count=3))
        self.assertEqual([o["seed"] for o in out], [10, 11, 12])
        with self.assertRaises(WorkflowError):
            self.engine.generate(self.req(count=5))
        with self.assertRaises(WorkflowError):
            self.engine.generate(self.req(count=0))

    def test_wrong_ref_count_and_missing_vars(self):
        with self.assertRaises(WorkflowError):
            self.engine.generate(self.req(workflow_id="qwen.multiref.3"))
        with self.assertRaises(WorkflowError):
            self.engine.generate(self.req(workflow_id="qwen.segment_swap"))

    def test_segment_clean_picks_composite(self):
        out = self.engine.generate(self.req(workflow_id="qwen.segment_clean.1", refs=self.req().refs[:1], vars={"SEGMENT": "sign"}))
        self.assertEqual(out[0]["workflow"], "qwen.segment_clean.1")

    def test_text_clean_prompt(self):
        from no0bz_production_studio.qc.checks import text_clean_prompt
        self.assertIn("Remove all text", text_clean_prompt(' "sign" '))
        self.assertIn("from the sign.", text_clean_prompt(' "sign" '))
        p = text_clean_prompt("poster", ' BAR  "77" ')
        self.assertIn('the text "BAR 77"', p)
        self.assertIn("Keep everything else unchanged", p)
        # Nur die Hauptzeile und nur einmal je Objekt; "all lettering" verdoppelte den Text im Ausschnitt (Test 2026-12-10)
        self.assertNotIn("all lettering", p)
        self.assertIn('Replace only the main headline on each poster with the text "BAR 77"', p)
        self.assertIn("All other text on the poster stays exactly as it is", p)
        self.assertEqual(p.count("BAR 77"), 1)   # Text nur einmal nennen (Wiederholung im Prompt verdoppelte ihn im Bild)
        self.assertIn("main headline on each sign or poster", text_clean_prompt("sign, poster", "CAFE"))
        from no0bz_production_studio.qc.checks import mask_terms, sam3_mask_prompt
        self.assertEqual(mask_terms(' sign:3, "poster" ,(screen), sign '), ["sign", "poster", "screen"])
        self.assertEqual(sam3_mask_prompt("sign, poster"), "sign:8, poster:8")
        self.assertEqual(sam3_mask_prompt("chair", 1), "chair")             # ":1" allein wuerde ComfyUI als Text weiterreichen
        self.assertEqual(sam3_mask_prompt("chair, lamp", 3), "chair:3, lamp:3")
        self.assertIn("from the signs and posters.", text_clean_prompt("sign, poster"))

    def test_segment_workflows_keep_original_size(self):
        # 1.2.0: Maske auf dem Original (10), Ausschnitt (70), Edit (21) per Stitch (71) ins Original
        for wid, refs in (("qwen.segment_clean.1", {"REF1": "a"}), ("qwen.segment_swap", {"REF1": "a", "REF2": "b"})):
            spec = self.reg.get(wid)
            wf = spec.render({"PROMPT": "x", "SEED": 1, "SEGMENT": "sign:8", **refs, **spec.defaults})
            self.assertEqual(wf["42"]["inputs"]["image"], ["10", 0], wid)
            self.assertEqual(wf["70"]["inputs"]["image"], ["10", 0], wid)
            self.assertEqual((wf["71"]["inputs"]["stitcher"], wf["71"]["inputs"]["inpainted"]), (["70", 2], ["21", 0]), wid)
            self.assertEqual(wf["51"]["inputs"]["images"], ["71", 0], wid)
            self.assertEqual(wf["41"]["inputs"]["text"], "sign:8", wid)

    def test_segment_swap_with_var(self):
        out = self.engine.generate(self.req(workflow_id="qwen.segment_swap", vars={"SEGMENT": "bass"}))
        self.assertEqual(out[0]["workflow"], "qwen.segment_swap")

    def test_refine_uses_defaults_and_overrides(self):
        r = self.req(workflow_id="flux2.refine", refs=[Reference(make_ref(self.tmp.name, "k.png"), "character")],
                     vars={"DENOISE": 0.2}, raw_prompt=True)
        out = self.engine.generate(r)
        self.assertEqual(out[0]["workflow"], "flux2.refine")
        wf = self.http.queued[-1]
        self.assertEqual(wf["20"]["inputs"]["denoise"], 0.2)
        self.assertEqual(wf["13"]["inputs"]["megapixels"], 2.0)

    def test_realism_and_warnings(self):
        out = self.engine.generate(self.req(scene="dramatic sunset", count=1))
        self.assertTrue(out[0]["warnings"])
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertFalse(meta["realism"])
        out2 = self.engine.generate(self.req(scene="plain rooftop", realism=True))
        meta2 = json.loads(Path(out2[0]["path"]).with_suffix(".json").read_text())
        self.assertIn("no filter", meta2["prompt"])
        self.assertEqual(out2[0]["warnings"], [])

    def test_h3_image_uses_picture_labels_and_hd(self):
        out = self.engine.generate(self.req(engine="h3image", fmt="16:9", quality="standard"))
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertEqual(meta["workflow"]["id"], "h3image.multiref.2")
        self.assertIn("<Picture 1> shows the person", meta["prompt"])
        wf = self.http.queued[-1]
        self.assertEqual((wf["40"]["inputs"]["width"], wf["40"]["inputs"]["height"]), (1536, 864))
        self.assertEqual(wf["40"]["inputs"]["width"] % 32, 0)

    def test_9b_workflows_registered(self):
        self.assertEqual(self.reg.select("flux2_9b", "generate", 1).id, "flux2_9b.multiref.1")
        self.assertEqual(self.reg.select("flux2_9b", "generate", 0).id, "flux2_9b.text_to_image")

    def test_preflight_missing_nodes(self):
        self.http.nodes = set()
        with self.assertRaises(WorkflowError) as e:
            self.engine.generate(self.req())
        self.assertIn("fehlen Nodes", str(e.exception))


if __name__ == "__main__":
    unittest.main()


class TestFaceMetric(unittest.TestCase):
    def test_cosine_and_verdict(self):
        from no0bz_production_studio.qc.face import cosine, verdict
        self.assertAlmostEqual(cosine([1, 0], [2, 0]), 1.0)
        self.assertAlmostEqual(cosine([1, 0], [0, 3]), 0.0)
        self.assertEqual(verdict(0.8), "passt")
        self.assertEqual(verdict(0.4), "unsicher")
        self.assertEqual(verdict(0.1), "weicht ab")
        self.assertEqual(verdict(None), "kein Gesicht erkannt")

    def test_compare_with_stub_faces(self):
        from no0bz_production_studio.qc.face import Face, FaceEngine
        eng = FaceEngine()
        data = {"gen.png": [Face([1, 0], (0, 0, 200, 200), 0.9), Face([0, 1], (0, 0, 50, 50), 0.9)],
                "ref.png": [Face([1, 0], (0, 0, 100, 100), 0.9)], "none.png": []}
        eng.faces = lambda p: data[p]
        r = eng.compare("gen.png", ["ref.png"])
        self.assertEqual(r["references"][0]["similarity"], 1.0)
        self.assertNotIn("hint", r)
        small = {"g.png": [Face([1, 0], (0, 0, 60, 60), 0.9)], "ref.png": data["ref.png"]}
        eng.faces = lambda p: small[p]
        self.assertIn("hint", eng.compare("g.png", ["ref.png"]))
        eng.faces = lambda p: data[p]
        self.assertIsNone(eng.compare("none.png", ["ref.png"])["references"][0]["similarity"])
        # any_face: zweites Gesicht passt besser als das groesste
        data["multi.png"] = [Face([0, 1], (0, 0, 300, 300), 0.9), Face([1, 0], (0, 0, 120, 120), 0.9)]
        self.assertEqual(eng.compare("multi.png", ["ref.png"])["references"][0]["similarity"], 0.0)
        self.assertEqual(eng.compare("multi.png", ["ref.png"], any_face=True)["references"][0]["similarity"], 1.0)
