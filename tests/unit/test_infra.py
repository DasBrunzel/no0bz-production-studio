import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import gpu  # noqa: E402
from no0bz_production_studio.comfy_process import ComfyProcess  # noqa: E402
from no0bz_production_studio.config import Settings  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.jobs import JobManager  # noqa: E402
from no0bz_production_studio.progress import ProgressListener  # noqa: E402


class ComfyProcessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "ComfyUI").mkdir()
        (self.tmp / "ComfyUI" / "main.py").write_text("print('hi')")
        sub = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
        self.venv_py = (self.tmp / "venv").joinpath(*sub)
        self.venv_py.parent.mkdir(parents=True)
        self.venv_py.write_text("")
        self.s = Settings(comfy_dir=self.tmp / "ComfyUI", comfy_port=59999)

    def make(self):
        return ComfyProcess(self.s, log_file=self.tmp / "log.txt", pid_file=self.tmp / "pid")

    def test_missing_install_and_venv(self):
        with self.assertRaises(StudioError):
            ComfyProcess(Settings(comfy_dir=self.tmp / "nix"), log_file=self.tmp / "l", pid_file=self.tmp / "p").start()
        self.venv_py.unlink()
        with self.assertRaises(StudioError):
            self.make().start()

    def test_start_builds_command_and_stop_without_process(self):
        calls = []

        class P:
            pid = 999999999

            def poll(self):
                return None

        c = ComfyProcess(self.s, popen=lambda cmd, **kw: calls.append((cmd, kw)) or P(),
                         log_file=self.tmp / "log.txt", pid_file=self.tmp / "pid")
        c.start("--lowvram")
        cmd = calls[0][0]
        self.assertEqual(cmd[1:3], ["main.py", "--listen"])
        self.assertIn("--preview-method", cmd)
        self.assertIn("--lowvram", cmd)
        self.assertEqual(calls[0][1]["cwd"], str(self.tmp / "ComfyUI"))
        self.assertTrue(c.state()["managed"])
        with self.assertRaises(StudioError):
            c.start("")  # laeuft schon

    def test_log_offsets(self):
        c = self.make()
        (self.tmp / "log.txt").write_bytes(b"eins\nzwei\nteil")
        r = c.log(0)
        self.assertEqual([x["text"] for x in r["lines"]], ["eins", "zwei"])
        self.assertEqual(c.log(r["next"])["lines"], [])  # unvollstaendige Zeile wird nicht ausgegeben
        with open(self.tmp / "log.txt", "ab") as f:
            f.write(b"weiter\n")
        self.assertEqual([x["text"] for x in c.log(r["next"])["lines"]], ["teilweiter"])
        (self.tmp / "log.txt").write_bytes(b"neu\n")  # Datei kleiner als Offset (neu gestartet)
        self.assertEqual([x["text"] for x in c.log(500)["lines"]], ["neu"])


class ProgressTests(unittest.TestCase):
    def test_events_and_preview_frames(self):
        got = []
        pl = ProgressListener("http://127.0.0.1:1", "cid", got.append)
        pl._handle(json.dumps({"type": "progress", "data": {"value": 3, "max": 8, "node": "5"}}))
        pl._handle(json.dumps({"type": "executing", "data": {"node": None}}))
        pl._handle((1).to_bytes(4, "big") + (2).to_bytes(4, "big") + b"PNGDATA")
        pl._handle(b"zu")
        self.assertEqual(got[0], {"type": "progress", "value": 3, "max": 8, "node": "5"})
        self.assertEqual(got[1]["phase"], "saving")
        self.assertEqual((got[2]["data"], got[2]["mime"]), (b"PNGDATA", "image/png"))
        self.assertEqual(len(got), 3)
        self.assertTrue(pl.url.startswith("ws://127.0.0.1:1/ws?clientId=cid"))


class JobProgressTests(unittest.TestCase):
    def test_job_tracks_steps_eta_and_preview(self):
        holder = {}

        class FakeListener:
            def __init__(self, cb):
                holder["cb"] = cb

            def start(self):
                pass

            def stop(self):
                pass

        def run(req, prog, res, cancelled=None):
            cb = holder["cb"]
            cb({"type": "phase", "phase": "loading"})
            cb({"type": "progress", "value": 1, "max": 4})
            time.sleep(0.2)
            cb({"type": "progress", "value": 3, "max": 4})
            cb({"type": "preview", "data": b"jpg", "mime": "image/jpeg"})
            self.mid = dict(jm.current)
            res({"path": "x"})
        jm = JobManager(run, FakeListener)
        jm.start("r", {"count": 2})
        time.sleep(0.6)
        j = jm.current
        self.assertEqual(j["state"], "done")
        self.assertEqual((self.mid["phase"], self.mid["step"], self.mid["max_steps"]), ("sampling", 3, 4))
        self.assertIsNotNone(self.mid["eta_s"])
        self.assertEqual(self.mid["preview_v"], 1)
        self.assertEqual(j["index"], 2)
        self.assertIsNone(j["preview"])


class GpuTests(unittest.TestCase):
    def test_tiers_and_sources(self):
        self.assertEqual([gpu.tier(v) for v in (None, 8, 12, 16, 24, 48)], ["8", "8", "12", "16", "24+", "24+"])
        self.assertEqual(gpu.from_comfy_stats({"devices": [{"name": "X", "vram_total": 8 * 2**30}]})["vram_gb"], 8.0)
        self.assertIsNone(gpu.from_comfy_stats({}))


if __name__ == "__main__":
    unittest.main()
