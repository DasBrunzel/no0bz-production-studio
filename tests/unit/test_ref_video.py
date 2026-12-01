"""Video-Referenzen (H3 <Video n>): Aufbereitung mit ffmpeg, Einbau in den Workflow, Engine-Regeln."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio import ref_video as rv  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402


class RefVideo(unittest.TestCase):
    def test_target_size_keeps_aspect_and_32_steps(self):
        w, h = rv.target_size(1080, 1920, 640 * 352)
        self.assertEqual((w % 32, h % 32), (0, 0))
        self.assertLess(w, h)
        self.assertAlmostEqual(w * h, 640 * 352, delta=640 * 352 * 0.25)

    def test_add_to_workflow(self):
        wf = {"5": {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": {}}}
        rv.add_to_workflow(wf, ["a.mp4", "b.mp4"], "5")
        self.assertEqual(wf["5"]["inputs"]["ref_videos.ref_video_1"], ["911", 0])
        self.assertEqual(wf["5"]["inputs"]["ref_video_audios.ref_video_audio_0"], ["901", 1])
        self.assertEqual(wf["900"]["inputs"]["file"], "a.mp4")

    def test_manifest_flags(self):
        reg = WorkflowRegistry(ROOT / "workflows")
        self.assertEqual(reg.get("h3.ref2video_full_a.4").data["video_refs"]["max"], 3)
        self.assertNotIn("video_refs", reg.get("h3.ref2video_full.4").data)

    def test_rejects_bad_files(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "x.exe"
            bad.write_bytes(b"x")
            with self.assertRaises(StudioError):
                rv.check_video(bad)
            with self.assertRaises(StudioError):
                rv.check_video(Path(d) / "fehlt.mp4")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg fehlt")
    def test_prepare_trims_and_resamples(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "in.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x576:rate=60:duration=6",
                            "-f", "lavfi", "-i", "sine=duration=6", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)
            out = Path(d) / "out.mp4"
            info = rv.prepare(src, out, max_secs=3, area=256 * 448)
            self.assertAlmostEqual(info["secs"], 3.0)
            p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,width,height",
                                "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip().split(",")
            self.assertEqual(p[2], "24/1")
            self.assertEqual(int(p[0]) % 32, 0)
            short = Path(d) / "short.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=64x64:rate=24:duration=1", str(short)], check=True)
            with self.assertRaises(StudioError):
                rv.prepare(short, Path(d) / "o2.mp4")


if __name__ == "__main__":
    unittest.main()
