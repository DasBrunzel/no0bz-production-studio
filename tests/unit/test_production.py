"""Phase 5: Produktionsprojekte (nur Kopieren, nie ueberschreiben). Alles in temporaeren Ordnern."""
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from PIL import Image

from no0bz_production_studio import production as pr
from no0bz_production_studio.errors import StudioError


def png(p: Path, color=(10, 20, 30)):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (32, 18), color).save(p)
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.data, self.refs, self.proj = self.t / "data", self.t / "refs", self.t / "projekt"
        self.proj.mkdir()
        (self.proj / "fremd.txt").write_text("gehoert dem Produktionsprojekt")
        self.reg = self.t / "reg.json"
        self.pp = pr.register("halo-07", "Halo 07", str(self.proj), [self.data, self.refs], file=self.reg)

    def item(self, name="scene", status="approved", fmt="16:9", refs=None, color=(10, 20, 30), prompt="ein Prompt"):
        p = png(self.data / "proj" / "2026-12-06" / f"{name}_v01.png", color)
        meta = {"engine": "qwen", "format": fmt, "seed": 5, "prompt": prompt, "workflow": {"id": "w"},
                "references": refs or [], "source_video": str(self.t / "geheim" / "clip.mp4")}
        side = p.with_suffix(".json")
        side.write_text(json.dumps(meta))
        return {"rel": f"proj/2026-12-06/{p.name}", "path": str(p), "status": status, "meta": meta,
                "review": {"status": status, "note": "gut", "updated_at": "x"}, "sidecar": str(side), "video": None,
                "project": "proj", "date": "2026-12-06", "name": p.stem, "fmt": fmt}

    def run_plan(self, items, **kw):
        plan = pr.build_plan(self.pp, items, **kw)
        return plan, pr.apply_plan(self.pp, plan, plan["plan_id"])


class RegistryTests(Base):
    def test_register_rules(self):
        reg = lambda i, root, **k: pr.register(i, "n", str(root), [self.data, self.refs], file=self.t / "r2.json", **k)
        for bad in ("Gross", "-x", "", "a b", "x" * 41):
            with self.assertRaises(StudioError):
                reg(bad, self.proj)
        with self.assertRaises(StudioError):
            reg("x", "relativ/pfad")
        with self.assertRaises(StudioError):
            reg("x", self.t / "gibt-es-nicht")
        with self.assertRaises(StudioError):
            reg("x", Path.home())
        with self.assertRaises(StudioError):
            reg("x", Path(Path.home().anchor))
        self.data.mkdir()
        with self.assertRaises(StudioError):
            reg("x", self.data)                   # Studio-Ordner selbst
        with self.assertRaises(StudioError):
            reg("x", self.t)                      # Elternordner eines Studio-Ordners
        for badsd in ("a/b", "..", "_x", "a b"):
            with self.assertRaises(StudioError):
                reg("y", self.proj, studio_dir=badsd)
        reg("ok", self.proj)
        with self.assertRaises(StudioError):
            reg("ok", self.proj)                  # Kurzname doppelt
        with self.assertRaises(StudioError):
            reg("zweiter", self.proj)             # Ordner doppelt

    def test_unregister_keeps_files(self):
        pr.connect(self.pp)
        pr.unregister("halo-07", self.reg)
        self.assertEqual(pr.load_registry(self.reg), [])
        self.assertTrue((self.proj / "reference_studio" / "manifest.json").is_file())
        with self.assertRaises(StudioError):
            pr.unregister("halo-07", self.reg)

    def test_connect_creates_only_studio_dir(self):
        before = sorted(p.name for p in self.proj.iterdir())
        r = pr.connect(self.pp)
        sd = self.proj / "reference_studio"
        self.assertEqual(sorted(p.name for p in sd.iterdir()), sorted([*pr.SUBDIRS, "manifest.json"]))
        self.assertEqual(sorted(p.name for p in self.proj.iterdir()), sorted(before + ["reference_studio"]))
        self.assertEqual((self.proj / "fremd.txt").read_text(), "gehoert dem Produktionsprojekt")
        self.assertTrue(r["created"])
        self.assertEqual(pr.connect(self.pp)["created"], [])   # wiederholbar, nichts neu
        self.assertTrue(pr.status(self.pp)["connected"])

    def test_plan_needs_connection(self):
        with self.assertRaises(StudioError):
            pr.build_plan(self.pp, [self.item()])

    def test_symlinked_studio_dir_refused(self):
        target = self.t / "anderswo"
        target.mkdir()
        try:
            (self.proj / "reference_studio").symlink_to(target)
        except OSError as e:  # Windows ohne Entwicklermodus/Admin: kein Symlink-Recht (WinError 1314)
            self.skipTest(f"Symlinks nicht erlaubt: {e}")
        with self.assertRaises(StudioError):
            pr.connect(self.pp)


class SyncTests(Base):
    def setUp(self):
        super().setUp()
        pr.connect(self.pp)
        self.sd = self.proj / "reference_studio"

    def test_flat_folder_has_no_doubled_name(self):
        """Flacher Ergebnisordner (<Projekt>/<Name>.png): der Elternordner ist das Projekt, es gibt kein Datum -> Name nicht doppelt."""
        it = self.item("flach")
        flat = self.data / "ordner" / Path(it["path"]).name
        flat.parent.mkdir(parents=True)
        Path(it["path"]).replace(flat)
        Path(it["sidecar"]).replace(flat.with_suffix(".json"))
        it.update(path=str(flat), sidecar=str(flat.with_suffix(".json")), rel=f"ordner/{flat.name}", project="ordner", date="ordner", name=flat.stem)
        plan, res = self.run_plan([it])
        self.assertEqual(res["failed"], [])
        names = sorted(p.relative_to(self.sd).as_posix() for p in self.sd.rglob("*") if p.is_file())
        self.assertIn("approved/16x9/ordner_flach_v01.png", names)
        self.assertIn("scenes/ordner_flach_v01.txt", names)
        self.assertFalse(any("ordner_ordner" in n for n in names))
        e = next(x for x in json.loads((self.sd / "manifest.json").read_text())["entries"] if x["file"].endswith("flach_v01.png"))
        self.assertEqual(e["source"]["date"], "")
        self.assertTrue((self.sd / "scenes/ordner_flach_v01.txt").read_text().startswith("Szene: ordner / flach_v01\n"))

    def test_happy_path_and_manifest(self):
        it = self.item("a", fmt="16:9")
        it2 = self.item("b", fmt="9:16", color=(99, 0, 0))
        plan, res = self.run_plan([it, it2])
        self.assertEqual(res["failed"], [])
        names = sorted(p.relative_to(self.sd).as_posix() for p in self.sd.rglob("*") if p.is_file())
        self.assertIn("approved/16x9/proj_2026-12-06_a_v01.png", names)
        self.assertIn("approved/9x16/proj_2026-12-06_b_v01.png", names)
        self.assertIn("scenes/proj_2026-12-06_a_v01.txt", names)
        side = json.loads((self.sd / "approved/16x9/proj_2026-12-06_a_v01.json").read_text())
        self.assertNotIn(str(self.t), json.dumps(side))             # keine lokalen Pfade
        self.assertEqual(side["source_video"], "clip.mp4")
        mf = json.loads((self.sd / "manifest.json").read_text())
        e = next(x for x in mf["entries"] if x["file"].endswith("a_v01.png"))
        self.assertEqual(e["sha256"], pr.sha256_file(Path(it["path"])))
        self.assertEqual(e["status"], "approved")
        self.assertEqual(e["source"]["name"], "a_v01")
        # Original im Studio unveraendert, fremde Datei unberuehrt
        self.assertEqual(pr.sha256_file(Path(it["path"])), e["sha256"])
        self.assertEqual((self.proj / "fremd.txt").read_text(), "gehoert dem Produktionsprojekt")

    def test_only_approved(self):
        plan = pr.build_plan(self.pp, [self.item("a"), self.item("b", status="rejected"), self.item("c", status="unreviewed")])
        self.assertEqual(len(plan["skipped_items"]), 2)
        self.assertFalse(any("b_v01" in a["dest"] or "c_v01" in a["dest"] for a in plan["actions"]))
        with self.assertRaises(StudioError):
            pr.build_plan(self.pp, [])

    def test_repeat_is_skip(self):
        it = self.item()
        self.run_plan([it])
        plan, res = self.run_plan([it])
        self.assertEqual(plan["counts"], {"copy": 0, "skip": len(plan["actions"]), "conflict": 0})
        self.assertEqual((res["copied"], res["skipped"]), (0, len(plan["actions"])))

    def test_review_timestamp_change_is_not_a_conflict(self):
        it = self.item()
        self.run_plan([it])
        it["review"] = {**it["review"], "updated_at": "spaeter", "production": [{"id": "halo-07"}], "qc_check": {"x": 1}}   # nur Zeitstempel/Vermerke aendern sich
        plan, _ = self.run_plan([it])
        self.assertEqual(plan["counts"]["copy"] + plan["counts"]["conflict"], 0)
        rev = json.loads((self.sd / "approved/16x9/proj_2026-12-06_scene_v01.review.json").read_text())
        self.assertEqual(sorted(rev), ["note", "status"])

    def test_conflict_never_overwrites(self):
        it = self.item()
        dest = self.sd / "approved" / "16x9" / "proj_2026-12-06_scene_v01.png"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"fremder Inhalt")
        plan, res = self.run_plan([it])
        self.assertEqual(dest.read_bytes(), b"fremder Inhalt")
        self.assertGreaterEqual(plan["counts"]["conflict"], 1)
        self.assertTrue((self.sd / "approved/16x9/proj_2026-12-06_scene_v01_2.png").is_file())
        # zweiter Lauf: alles schon synchron, kein _3
        plan2, _ = self.run_plan([it])
        self.assertEqual(plan2["counts"]["copy"] + plan2["counts"]["conflict"], 0)
        self.assertFalse((self.sd / "approved/16x9/proj_2026-12-06_scene_v01_3.png").exists())

    def test_plan_id_must_match(self):
        plan = pr.build_plan(self.pp, [self.item()])
        with self.assertRaises(StudioError):
            pr.apply_plan(self.pp, plan, "falsch")
        self.assertFalse((self.sd / "approved" / "16x9").exists() and any((self.sd / "approved" / "16x9").iterdir()))

    def test_dest_appearing_after_plan_is_not_overwritten(self):
        it = self.item()
        plan = pr.build_plan(self.pp, [it])
        dest = self.sd / "approved" / "16x9" / "proj_2026-12-06_scene_v01.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"neu dazugekommen")
        res = pr.apply_plan(self.pp, plan, plan["plan_id"])
        self.assertEqual(dest.read_bytes(), b"neu dazugekommen")
        self.assertTrue(any("dest" in f and f["dest"].endswith("scene_v01.png") for f in res["failed"]))
        self.assertFalse(list(self.sd.rglob("*.part")))

    def test_source_changed_after_plan_detected(self):
        it = self.item()
        plan = pr.build_plan(self.pp, [it])
        png(Path(it["path"]), (200, 200, 200))                      # Quelle aendert sich zwischen Vorschau und Kopieren
        res = pr.apply_plan(self.pp, plan, plan["plan_id"])
        self.assertTrue(any("Pruefsumme" in f["reason"] for f in res["failed"]))
        self.assertFalse((self.sd / "approved/16x9/proj_2026-12-06_scene_v01.png").exists())
        self.assertFalse(list(self.sd.rglob("*.part")))

    def test_no_meta_option(self):
        plan, _ = self.run_plan([self.item()], include_meta=False)
        kinds = {a["kind"] for a in plan["actions"]}
        self.assertEqual(kinds, {"approved"})
        self.assertFalse(list((self.sd / "scenes").iterdir()))

    def test_references_and_real_photo_rule(self):
        ort = png(self.t / "ort.png", (1, 2, 3))
        fic = png(self.t / "fic.png", (4, 5, 6))
        real = png(self.t / "real.png", (7, 8, 9))
        refs = [{"role": "location", "file": str(ort), "name": "Park"}, {"role": "character", "file": str(fic), "name": "Figur"},
                {"role": "character", "file": str(real), "name": "Foto"}, {"role": "object", "file": str(self.t / "weg.png"), "name": "x"}]
        origin = lambda p: "fictional" if p.name == "fic.png" else "real_photo"
        plan, _ = self.run_plan([self.item(refs=refs)], origin_of=origin)
        dests = [a["dest"] for a in plan["actions"] if a["kind"] == "reference"]
        self.assertEqual(len(dests), 2)
        self.assertTrue(any(d.startswith("references/location/Park__") for d in dests))
        self.assertTrue(any(d.startswith("references/character/Figur__") for d in dests))
        self.assertTrue(any("real.png" in n for n in plan["notes"]))
        self.assertTrue(any("weg.png" in n for n in plan["notes"]))
        # mit eigener Bestaetigung
        plan2 = pr.build_plan(self.pp, [self.item(refs=refs)], origin_of=origin, include_real_photos=True)
        self.assertEqual(len([a for a in plan2["actions"] if a["kind"] == "reference" and a["action"] == "copy"]), 1)   # nur das Foto neu
        # ohne Referenzen kopieren
        plan3 = pr.build_plan(self.pp, [self.item(refs=refs)], include_references=False)
        self.assertFalse([a for a in plan3["actions"] if a["kind"] == "reference"])

    def test_same_dest_different_content_in_one_plan(self):
        taken = {"approved/x.png": "aaa"}
        self.assertEqual(pr._free_dest(self.sd, Path("approved/x.png"), "bbb", taken), ("conflict", Path("approved/x_2.png")))
        self.assertEqual(pr._free_dest(self.sd, Path("approved/x.png"), "aaa", taken)[0], "skip")

    def test_public_plan_has_no_paths_or_content(self):
        plan = pr.build_plan(self.pp, [self.item()])
        pub = json.dumps(pr.public_plan(plan))
        self.assertNotIn(str(self.t), pub)
        self.assertNotIn('"content"', pub)

    def test_archive(self):
        with self.assertRaises(StudioError):
            pr.archive(self.pp, "x")                                # noch nichts bereitgestellt
        self.run_plan([self.item("a"), self.item("b", color=(5, 5, 5))])
        r = pr.archive(self.pp, "Abgabe 1")
        z = zipfile.ZipFile(self.sd / r["zip"])
        names = z.namelist()
        self.assertIn("liste.md", names)
        self.assertIn("manifest.json", names)
        self.assertTrue(any(n.endswith("a_v01.png") for n in names))
        self.assertEqual(r["not_included"], [])
        r2 = pr.archive(self.pp, "Abgabe 1")                        # gleicher Name: nie ueberschreiben
        self.assertNotEqual(r["zip"], r2["zip"])
        # veraenderte Datei im Ziel wird nicht aufgenommen und gemeldet
        f = self.sd / "approved/16x9/proj_2026-12-06_a_v01.png"
        f.write_bytes(b"manipuliert")
        r3 = pr.archive(self.pp, "Abgabe 3")
        self.assertTrue(any(c["file"].endswith("a_v01.png") for c in r3["not_included"]))
        self.assertEqual(f.read_bytes(), b"manipuliert")             # das Archiv aendert nichts im Ziel
        mf = json.loads((self.sd / "manifest.json").read_text())
        self.assertEqual(sum(1 for e in mf["entries"] if e["kind"] == "archive"), 3)
        self.assertEqual(pr.status(self.pp)["files"], sum(1 for e in mf["entries"] if e["kind"] != "archive"))   # Archive zaehlen nicht als bereitgestellt

    def test_helpers(self):
        self.assertEqual((pr.format_dir("16:9"), pr.format_dir("9:16"), pr.format_dir("21:9"), pr.format_dir(None), pr.format_dir("../x")),
                         ("16x9", "9x16", "21x9", "sonstige", "sonstige"))
        self.assertEqual(pr._strip_paths({"a": "/home/x/y.png", "b": ["C:\\\\u\\\\z.mp4", "text"], "c": 3}), {"a": "y.png", "b": ["z.mp4", "text"], "c": 3})
        self.assertEqual(pr._clean("../../etc/passwd"), "etc_passwd")


if __name__ == "__main__":
    unittest.main()
