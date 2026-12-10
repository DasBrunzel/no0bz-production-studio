import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402


class SubfolderModelNameTests(unittest.TestCase):
    def queued(self, options, value):
        sent = []

        def http(method, url, data=None, headers=None, timeout=60):
            if url.endswith("/object_info"):
                return 200, json.dumps({"Loader": {"input": {"required": {"name": [options]}}}}).encode()
            sent.append(json.loads(data)["prompt"])
            return 200, b'{"prompt_id": "x"}'

        wf = {"1": {"class_type": "Loader", "inputs": {"name": value}}}
        ComfyClient(http=http).queue(wf)
        self.assertEqual(wf["1"]["inputs"]["name"], value)  # Original bleibt unveraendert
        return sent[0]["1"]["inputs"]["name"]

    def test_windows_server_gets_backslash(self):
        self.assertEqual(self.queued([r"sub\m.safetensors"], "sub/m.safetensors"), r"sub\m.safetensors")

    def test_posix_server_and_unknown_unchanged(self):
        self.assertEqual(self.queued(["sub/m.safetensors"], "sub/m.safetensors"), "sub/m.safetensors")
        self.assertEqual(self.queued([], "sub/x.gguf"), "sub/x.gguf")


if __name__ == "__main__":
    unittest.main()
