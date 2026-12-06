"""Standardisierte Testmatrix: gleiche Referenzen/Szenen/Seeds fuer alle Workflows (Konfiguration: workflows/testmatrix.json).

Voraussetzung: ComfyUI laeuft (z. B. ueber die Studio-API POST /api/comfy/start).
  run    erzeugt fehlende Zellen (fortsetzbar; fertige werden uebersprungen, nichts wird geloescht/ueberschrieben)
  rescore berechnet die Gesichtsmetrik fuer vorhandene Bilder neu (nur CPU, kein ComfyUI); mit --from OLD werden die Zeilen
         eines frueheren Laufs (nur Zellen, die diese Konfiguration kennt) uebernommen und neu bewertet
  report schreibt Auswertung (report.md) und Kontaktboegen aus results.json
Beispiel:
  .venv/bin/python scripts/testmatrix.py run --out Bilder/Data/testmatrix_2026-12-06 --stage core
  .venv/bin/python scripts/testmatrix.py report --out Bilder/Data/testmatrix_2026-12-06
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio import testmatrix as tm  # noqa: E402


def cmd_report(cfg, out):
    data = tm.load_results(out / "results.json")
    (out / "report.md").write_text(tm.markdown_report(cfg, data["rows"], out.name), encoding="utf-8")
    for s in cfg["scenes"]:
        p = tm.contact_sheet(cfg, data["rows"], s["id"], out / f"kontaktbogen_{s['id']}.jpg")
        print("Kontaktbogen:", p)
    print("Bericht:", out / "report.md")


def face_refs(cfg, fe):
    refs = {}
    for r in cfg["face_references"]:
        faces = fe.faces(str(ROOT / r))
        if not faces:
            sys.exit(f"Kein Gesicht in der Metrik-Referenz: {r}")
        refs[Path(r).stem] = faces[0].embedding
    return refs


def cmd_rescore(cfg, out, o):
    from no0bz_production_studio.qc.face import FaceEngine
    fe = FaceEngine()
    refs = face_refs(cfg, fe)
    data = tm.load_results(out / "results.json")
    if o.from_dir:
        old = tm.load_results(Path(o.from_dir) / "results.json")["rows"]
        valid = {c.key for c in tm.make_cells(cfg)}
        for r in old:
            if f"{r['workflow']}|{r['scene']}|{r['seed']}" in valid:
                data["rows"] = tm.merge_row(data["rows"], dict(r))
    for r in data["rows"]:
        if r["status"] == "ok" and r.get("path") and Path(r["path"]).exists():
            r.update(tm.score_faces(fe.faces(r["path"]), refs))
            r["small_face"] = bool(r["face_px"] is not None and r["face_px"] < cfg.get("min_face_px", 110))
    data["config"] = cfg["name"]
    tm.save_results(out / "results.json", data)
    print(f"{len(data['rows'])} Zeilen neu bewertet")


def cmd_run(cfg, out, o):
    from no0bz_production_studio.comfy_client import ComfyClient
    from no0bz_production_studio.config import load_settings
    from no0bz_production_studio.engine import Engine, GenerationRequest
    from no0bz_production_studio.qc.face import FaceEngine, cosine
    from no0bz_production_studio.results import ResultStore
    from no0bz_production_studio.roles import Reference
    from no0bz_production_studio.workflows import WorkflowRegistry

    s = load_settings()
    seeds = cfg["stages"][o.stage] if o.stage else ([int(x) for x in o.seeds.split(",")] if o.seeds else None)
    cells = tm.make_cells(cfg, seeds, o.workflows.split(",") if o.workflows else None, o.scenes.split(",") if o.scenes else None)
    results_path = out / "results.json"
    data = tm.load_results(results_path)
    todo = tm.pending(cells, data["rows"], o.retry_errors)
    print(f"{len(cells)} Zellen, {len(todo)} offen", flush=True)
    if not todo:
        return
    refs = [Reference(str(ROOT / r["path"]), r["role"], r.get("name", "")) for r in cfg["references"]]
    for r in refs:
        if not Path(r.path).is_file():
            sys.exit(f"Referenz fehlt: {r.path}")
    eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(out / "_store"))
    fe = FaceEngine()
    ref_embs = face_refs(cfg, fe)
    scenes = {x["id"]: x for x in cfg["scenes"]}
    cfg_copy = out / "config_used.json"
    if not cfg_copy.exists():
        cfg_copy.write_text(json.dumps(cfg, indent=1, ensure_ascii=False), encoding="utf-8")
    consecutive = 0
    for c in todo:
        sc = scenes[c.scene]
        row = {"workflow": c.workflow, "scene": c.scene, "seed": c.seed, "status": "error"}
        t0 = time.time()
        try:
            res = eng.generate(GenerationRequest(scene=sc["prompt"], refs=refs, fmt=sc["fmt"], seed=c.seed, project=c.workflow.replace(".", "_"),
                                                 name=c.scene, workflow_id=c.workflow))[0]
            meta = json.loads(Path(res["path"]).with_suffix(".json").read_text(encoding="utf-8"))
            sc_ = tm.score_faces(fe.faces(res["path"]), ref_embs)
            row.update(status="ok", path=res["path"], seconds=round(meta.get("duration_s", time.time() - t0), 1), **sc_,
                       small_face=bool(sc_["face_px"] is not None and sc_["face_px"] < cfg.get("min_face_px", 110)),
                       warnings=res.get("warnings") or [])
            consecutive = 0
        except Exception as e:  # noqa: BLE001 - jede Zelle einzeln erfassen, Lauf nicht abbrechen
            row.update(error=f"{type(e).__name__}: {e}"[:400], seconds=round(time.time() - t0, 1))
            consecutive += 1
        data["rows"] = tm.merge_row(data["rows"], row)
        data["config"] = cfg["name"]
        tm.save_results(results_path, data)
        print(row, flush=True)
        if consecutive >= cfg.get("max_consecutive_errors", 3):
            sys.exit(f"Abbruch: {consecutive} Fehler in Folge (ComfyUI erreichbar?). Fortsetzen mit erneutem Aufruf.")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("phase", choices=["run", "rescore", "report"])
    a.add_argument("--out", required=True)
    a.add_argument("--config", default=str(ROOT / "workflows" / "testmatrix_v2.json"))
    a.add_argument("--stage", help="Seed-Stufe aus der Konfiguration (core, full)")
    a.add_argument("--seeds", default="")
    a.add_argument("--workflows", default="")
    a.add_argument("--scenes", default="")
    a.add_argument("--from", dest="from_dir", default="", help="rescore: Ergebnisordner eines frueheren Laufs uebernehmen")
    a.add_argument("--retry-errors", action="store_true")
    o = a.parse_args()
    cfg = tm.load_config(Path(o.config))
    os.chdir(ROOT)   # in results.json gespeicherte Bildpfade sind relativ zum Repo-Stamm
    out = Path(o.out).resolve().relative_to(ROOT) if Path(o.out).resolve().is_relative_to(ROOT) else Path(o.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    {"run": lambda: cmd_run(cfg, out, o), "rescore": lambda: cmd_rescore(cfg, out, o), "report": lambda: cmd_report(cfg, out)}[o.phase]()


if __name__ == "__main__":
    main()
