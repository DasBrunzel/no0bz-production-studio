import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def load_script():
    spec = importlib.util.spec_from_file_location("qc_eval_real", ROOT / "scripts" / "qc_eval_real.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class QcEvalReasonsTests(unittest.TestCase):
    def setUp(self):
        self.ev = load_script()

    def test_review_reasons_only_for_rejected_and_old_files(self):
        self.assertEqual(self.ev.review_reasons({"status": "rejected", "note": "alt"}), [])
        self.assertEqual(self.ev.review_reasons({"status": "rejected", "reasons": ["Text", "fremd"]}), ["Text"])
        self.assertEqual(self.ev.review_reasons({"status": "approved", "reasons": ["Text"]}), [])
        self.assertEqual(self.ev.review_reasons({}), [])

    def test_summary_counts_checks_against_reasons(self):
        def row(review, reasons, text, face=None, ref=None):
            m = {"text": {"status": text}}
            if face is not None:
                m["face"] = {"mean": face}
            if ref:
                m["reference"] = [{"role": "location", "status": ref}]
            return {"review": review, "reasons": reasons, "m": m}
        rows = [row("rejected", ["Text"], "warnung"), row("rejected", ["Text", "Gesicht falsch"], "ok", 0.2),
                row("rejected", [], "ok", ref="weicht_ab"), row("approved", [], "ok", 0.7),
                row("rejected", ["Ort falsch"], "ok", ref="weicht_ab")]
        s = self.ev.summarize(rows, 0)
        self.assertEqual(s["reasons"], {"Text": 2, "Gesicht falsch": 1, "Ort falsch": 1})
        self.assertEqual(list(s["reasons"]), ["Text", "Gesicht falsch", "Ort falsch"])  # feste Reihenfolge
        self.assertEqual(s["rejected_without_reason"], 1)
        self.assertEqual(s["checks"]["text"]["grund:Text"], {"warnung": 1, "ok": 1})
        self.assertEqual(s["checks"]["face_nach_grund"]["grund:Gesicht falsch"], {"weicht_ab": 1})
        self.assertEqual(s["checks"]["reference_nach_grund"]["grund:Ort falsch|location"], {"weicht_ab": 1})
        json.dumps(s)  # muss als JSON speicherbar bleiben


class QcEvalNewFileTests(unittest.TestCase):
    def test_neu_never_reuses_existing_file(self):
        import datetime
        import tempfile
        ev = load_script()
        day = datetime.date(2026, 12, 10)
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            self.assertEqual(ev.new_raw_file(out, day).name, "rohdaten_2026-12-10.jsonl")
            (out / "rohdaten_2026-12-10.jsonl").write_text("{}\n")
            self.assertEqual(ev.new_raw_file(out, day).name, "rohdaten_2026-12-10_2.jsonl")
            (out / "rohdaten_2026-12-10_2.jsonl").write_text("")
            self.assertEqual(ev.new_raw_file(out, day).name, "rohdaten_2026-12-10_3.jsonl")
            self.assertEqual((out / "rohdaten_2026-12-10.jsonl").read_text(), "{}\n")


if __name__ == "__main__":
    unittest.main()
