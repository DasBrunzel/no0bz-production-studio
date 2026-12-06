"""Modell-Angaben im Protokoll (meta["model_files"])."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import model_info as mi
from no0bz_production_studio.model_info import ModelInfo


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class TestModelInfo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.comfy = Path(self.tmp.name) / "comfy"
        (self.comfy / "models" / "loras").mkdir(parents=True)
        (self.comfy / "main.py").write_text("")
        self.cache = Path(self.tmp.name) / "cache" / "h.json"

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, data):
        (self.comfy / "models" / "loras" / name).write_bytes(data)

    def info(self, catalog):
        return ModelInfo(self.comfy, self.cache, catalog)

    def test_catalog_hash_when_size_matches(self):
        self.put("a.safetensors", b"hello")
        cat = [{"file": "a.safetensors", "folder": "loras", "size": 5, "sha256": "f" * 64}]
        r = self.info(cat).describe(["a.safetensors"])[0]
        self.assertEqual((r["size"], r["sha256"], r["hash_source"]), (5, "f" * 64, "catalog+size"))
        self.assertFalse(self.cache.exists())   # nichts gehasht

    def test_computed_when_size_differs_or_hash_missing_and_cached(self):
        self.put("b.safetensors", b"abcdef")
        cat = [{"file": "b.safetensors", "folder": "loras", "size": 999, "sha256": "f" * 64},
               {"file": "c.safetensors", "folder": "loras"}]
        self.put("c.safetensors", b"xyz")
        m = self.info(cat)
        r = m.describe(["b.safetensors", "c.safetensors"])
        self.assertEqual((r[0]["sha256"], r[0]["hash_source"]), (sha(b"abcdef"), "computed"))   # Katalog passt nicht: echter Hash
        self.assertEqual(r[1]["sha256"], sha(b"xyz"))
        saved = json.loads(self.cache.read_text())
        self.assertEqual(len(saved), 2)
        calls = []
        orig = mi.sha256_file
        mi.sha256_file = lambda p: calls.append(p) or orig(p)
        try:
            self.info(cat).describe(["b.safetensors"])   # neue Instanz: Zwischenspeicher aus Datei
            self.assertEqual(calls, [])
            self.put("b.safetensors", b"changed!")   # Groesse anders: neu hashen
            r2 = self.info(cat).describe(["b.safetensors"])[0]
            self.assertEqual(r2["sha256"], sha(b"changed!"))
            self.assertEqual(len(calls), 1)
        finally:
            mi.sha256_file = orig

    def test_large_file_without_match_is_not_hashed(self):
        self.put("d.safetensors", b"12345678")
        old = mi.MAX_HASH_BYTES
        mi.MAX_HASH_BYTES = 4
        try:
            r = self.info([{"file": "d.safetensors", "folder": "loras", "size": 1, "sha256": "e" * 64}]).describe(["d.safetensors"])[0]
        finally:
            mi.MAX_HASH_BYTES = old
        self.assertIsNone(r["sha256"])
        self.assertIn("note", r)

    def test_missing_and_unknown(self):
        cat = [{"file": "e.safetensors", "folder": "loras", "size": 1, "sha256": "e" * 64}]
        r = self.info(cat).describe(["e.safetensors", "unbekannt.safetensors"])
        self.assertIsNone(r[0]["sha256"])
        self.assertEqual(r[0]["catalog_sha256"], "e" * 64)   # nur als Hinweis, nicht als Pruefung
        self.assertIn("nicht gefunden", r[0]["note"])
        self.assertEqual((r[1]["size"], r[1]["sha256"]), (None, None))
        self.assertEqual(ModelInfo(None, None, []).describe(["x"])[0]["sha256"], None)   # ohne ComfyUI-Ordner

    def test_engine_meta_has_model_files(self):
        sys.path.insert(0, str(ROOT / "tests" / "unit"))
        from no0bz_production_studio.comfy_client import ComfyClient
        from no0bz_production_studio.engine import Engine, GenerationRequest
        from no0bz_production_studio.results import ResultStore
        from no0bz_production_studio.roles import Reference
        from no0bz_production_studio.workflows import WorkflowRegistry
        from test_studio import FakeHttp
        reg = WorkflowRegistry(ROOT / "workflows")
        http = FakeHttp({n for s in reg.specs for n in s.nodes})
        eng = Engine(ComfyClient("http://x:8188", http=http, sleep=lambda s: None), reg, ResultStore(Path(self.tmp.name) / "d"))
        r = Path(self.tmp.name) / "r.png"
        r.write_bytes(b"x")
        out = eng.generate(GenerationRequest(scene="a cat", refs=[Reference(str(r), "character", "")], fmt="1:1", seed=1,
                                             project="p", name="n", workflow_id="flux2.multiref.1"))
        meta = json.loads(Path(out[0]["path"]).with_suffix(".json").read_text())
        self.assertEqual([m["file"] for m in meta["model_files"]], meta["models"])   # gleiche Dateien, gleiche Reihenfolge


if __name__ == "__main__":
    unittest.main()
