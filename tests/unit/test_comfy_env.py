"""Umgebungsangaben im Protokoll (meta["environment"]): ComfyUI-Version, Torch, Custom Nodes mit Git-Stand."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests" / "unit"))

from no0bz_production_studio.comfy_env import ComfyEnv, git_commit

H1, H2, H3 = "a" * 40, "b" * 40, "c" * 40


def repo(base: Path, name: str, head: str, refs: dict | None = None, packed: str = "") -> Path:
    d = base / name
    (d / ".git").mkdir(parents=True)
    (d / ".git" / "HEAD").write_text(head + "\n")
    for ref, h in (refs or {}).items():
        f = d / ".git" / ref
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(h + "\n")
    if packed:
        (d / ".git" / "packed-refs").write_text(packed)
    return d


class TestGitCommit(unittest.TestCase):
    def test_variants(self):
        with tempfile.TemporaryDirectory() as t:
            b = Path(t)
            self.assertEqual(git_commit(repo(b, "a", "ref: refs/heads/main", {"refs/heads/main": H1})), H1)
            self.assertEqual(git_commit(repo(b, "b", H2)), H2)   # detached HEAD
            self.assertEqual(git_commit(repo(b, "c", "ref: refs/heads/main", packed=f"# pack-refs\n{H3} refs/heads/main\n")), H3)
            (b / "kein_git").mkdir()
            self.assertIsNone(git_commit(b / "kein_git"))
            self.assertIsNone(git_commit(b / "gibt_es_nicht"))
            self.assertIsNone(git_commit(repo(b, "d", "ref: refs/heads/fehlt")))


class FakeClient:
    def __init__(self, stats=None, info=None, boom=False):
        self.stats, self.info, self.boom, self.info_calls = stats, info or {}, boom, 0

    def status(self):
        if self.boom:
            raise RuntimeError("ComfyUI aus")
        return self.stats

    def object_info(self):
        self.info_calls += 1
        return self.info


STATS = {"system": {"comfyui_version": "0.46.0", "pytorch_version": "2.14.0+cu130", "python_version": "3.12.3 (main, x) [GCC]"}}
INFO = {"KSampler": {"python_module": "nodes"}, "UnetLoaderGGUF": {"python_module": "custom_nodes.ComfyUI-GGUF"},
        "DWPreprocessor": {"python_module": "custom_nodes.comfyui_controlnet_aux"}, "Fremd": {}}


class TestSnapshot(unittest.TestCase):
    def test_nodes_and_commits(self):
        with tempfile.TemporaryDirectory() as t:
            cn = Path(t) / "custom_nodes"
            repo(cn, "ComfyUI-GGUF", "ref: refs/heads/main", {"refs/heads/main": H1})
            (cn / "comfyui_controlnet_aux").mkdir()   # kein Git: Commit unbekannt
            c = FakeClient(STATS, INFO)
            env = ComfyEnv(c, Path(t)).snapshot({"KSampler", "UnetLoaderGGUF", "DWPreprocessor", "Fremd"})
            self.assertEqual((env["comfyui_version"], env["pytorch"], env["python"]), ("0.46.0", "2.14.0+cu130", "3.12.3"))
            self.assertEqual([(n["name"], n["commit"]) for n in env["custom_nodes"]],
                             [("ComfyUI-GGUF", H1), ("comfyui_controlnet_aux", None)])
            self.assertEqual(env["custom_nodes"][0]["classes"], ["UnetLoaderGGUF"])   # eingebaute Nodes nicht aufgelistet
            ComfyEnv(c, Path(t))  # neue Instanz: eigener Cache
            e2 = ComfyEnv(c, None)
            e2.snapshot({"KSampler"})
            n_calls = c.info_calls
            e2.snapshot({"KSampler"})
            self.assertEqual(c.info_calls, n_calls)   # Zuordnung wird gemerkt, kein erneuter Abruf

    def test_failure_never_raises(self):
        env = ComfyEnv(FakeClient(boom=True), None).snapshot({"KSampler"})
        self.assertIsNone(env["comfyui_version"])
        self.assertIn("error", env)
        self.assertEqual(env["custom_nodes"], [])


class TestEngineMeta(unittest.TestCase):
    def test_meta_has_environment(self):
        from no0bz_production_studio.comfy_client import ComfyClient
        from no0bz_production_studio.engine import Engine, GenerationRequest
        from no0bz_production_studio.results import ResultStore
        from no0bz_production_studio.roles import Reference
        from no0bz_production_studio.workflows import WorkflowRegistry
        from test_studio import FakeHttp
        reg = WorkflowRegistry(ROOT / "workflows")
        with tempfile.TemporaryDirectory() as t:
            http = FakeHttp({n for s in reg.specs for n in s.nodes})
            eng = Engine(ComfyClient("http://x:8188", http=http, sleep=lambda s: None), reg, ResultStore(Path(t) / "d"))
            r = Path(t) / "r.png"
            r.write_bytes(b"x")
            out = eng.generate(GenerationRequest(scene="a cat", refs=[Reference(str(r), "character", "")], fmt="1:1", seed=1,
                                                 project="p", name="n", workflow_id="flux2.multiref.1"))
            meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
            self.assertIn("environment", meta)   # FakeHttp kennt /system_stats nicht: Version unbekannt, aber kein Absturz
            self.assertIsNone(meta["environment"]["comfyui_version"])


if __name__ == "__main__":
    unittest.main()
