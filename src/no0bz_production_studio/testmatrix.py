"""Standardisierte Testmatrix: feste Zellen (Workflow x Szene x Seed), fortsetzbare Ergebnisliste, Auswertung.

Reine Logik ohne ComfyUI-Zugriff (Konfiguration, Zellen, Fortsetzen, Statistik, Markdown, Kontaktbogen);
der Lauf selbst steht in `scripts/testmatrix.py`. Ergebnisse sind Hinweise, keine Freigaben.
"""
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

from .errors import StudioError

SCHEMA = 1


@dataclass(frozen=True)
class Cell:
    workflow: str
    scene: str
    seed: int

    @property
    def key(self) -> str:
        return f"{self.workflow}|{self.scene}|{self.seed}"


def load_config(path: Path) -> dict:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if cfg.get("face_reference") and not cfg.get("face_references"):
        cfg["face_references"] = [cfg["face_reference"]]   # v1-Konfiguration: nur das Portrait
    for k in ("name", "references", "seeds", "scenes", "workflows", "face_references"):
        if not cfg.get(k):
            raise StudioError(f"Testmatrix: Feld '{k}' fehlt oder ist leer.")
    for k, items in (("scenes", cfg["scenes"]), ("workflows", cfg["workflows"])):
        ids = [i.get("id") for i in items]
        if not all(ids) or len(set(ids)) != len(ids):
            raise StudioError(f"Testmatrix: {k} brauchen eindeutige IDs.")
    for s in cfg["scenes"]:
        if not s.get("prompt") or not s.get("fmt"):
            raise StudioError(f"Testmatrix: Szene {s['id']} braucht prompt und fmt.")
    if len(set(cfg["seeds"])) != len(cfg["seeds"]):
        raise StudioError("Testmatrix: Seeds muessen eindeutig sein.")
    for name, seeds in (cfg.get("stages") or {}).items():
        if not set(seeds) <= set(cfg["seeds"]):
            raise StudioError(f"Testmatrix: Stufe '{name}' nennt Seeds ausserhalb der Seed-Liste.")
    return cfg


def make_cells(cfg: dict, seeds=None, workflows=None, scenes=None) -> list[Cell]:
    """Zellen, Workflow aussen (wenige Modellwechsel), dann Szene, dann Seed."""
    seeds = list(seeds) if seeds else cfg["seeds"]
    unknown = set(seeds) - set(cfg["seeds"])
    if unknown:
        raise StudioError(f"Seeds nicht in der Matrix: {sorted(unknown)}")
    out = []
    for w in cfg["workflows"]:
        if workflows and w["id"] not in workflows:
            continue
        for s in cfg["scenes"]:
            if scenes and s["id"] not in scenes:
                continue
            out += [Cell(w["id"], s["id"], seed) for seed in seeds]
    return out


def pending(cells: list[Cell], rows: list[dict], retry_errors: bool = False) -> list[Cell]:
    """Noch offene Zellen. Fertige (ok, Bild vorhanden) werden uebersprungen, Fehlerzellen nur mit retry_errors."""
    done = {}
    for r in rows:
        done[f"{r['workflow']}|{r['scene']}|{r['seed']}"] = r
    todo = []
    for c in cells:
        r = done.get(c.key)
        if r is None:
            todo.append(c)
        elif r["status"] == "ok" and not (r.get("path") and Path(r["path"]).exists()):
            todo.append(c)   # Bild fehlt -> neu erzeugen (nie ueberschreiben, der Store legt eine neue Version an)
        elif r["status"] == "error" and retry_errors:
            todo.append(c)
    return todo


def merge_row(rows: list[dict], row: dict) -> list[dict]:
    key = (row["workflow"], row["scene"], row["seed"])
    return [r for r in rows if (r["workflow"], r["scene"], r["seed"]) != key] + [row]


def load_results(path: Path) -> dict:
    p = Path(path)
    if not p.exists():
        return {"schema": SCHEMA, "rows": []}
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA:
        raise StudioError(f"{p}: unbekanntes Schema {d.get('schema')}")
    return d


def save_results(path: Path, data: dict) -> None:
    p = Path(path)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def score_faces(gen_faces: list, ref_embeddings: dict) -> dict:
    """Aehnlichkeit des besten Gesichts im Bild zu den Referenzen: `sim` = Maximum ueber alle Referenzen,
    `sim_by_ref` je Referenz (bestes Gesicht), `sim_ref` = Name der besten Referenz, `face_px` des best passenden Gesichts."""
    import numpy as np

    def cos(a, b):
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

    if not gen_faces:
        return {"sim": None, "sim_ref": None, "sim_by_ref": {}, "face_px": None, "faces": 0}
    best = (None, -2.0, None)
    by_ref = {}
    for name, emb in ref_embeddings.items():
        sims = [cos(f.embedding, emb) for f in gen_faces]
        i = max(range(len(sims)), key=sims.__getitem__)
        by_ref[name] = round(sims[i], 3)
        if sims[i] > best[1]:
            best = (name, sims[i], gen_faces[i])
    b = best[2].bbox
    return {"sim": round(best[1], 3), "sim_ref": best[0], "sim_by_ref": by_ref,
            "face_px": round(max(b[2] - b[0], b[3] - b[1])), "faces": len(gen_faces)}


def _stats(vals: list[float]) -> dict:
    if not vals:
        return {"n": 0, "mean": None, "sd": None, "min": None, "max": None}
    return {"n": len(vals), "mean": round(statistics.mean(vals), 3),
            "sd": round(statistics.stdev(vals), 3) if len(vals) > 1 else 0.0,
            "min": round(min(vals), 3), "max": round(max(vals), 3)}


def aggregate(rows: list[dict], group=("workflow", "scene")) -> dict:
    """Kennzahlen je Gruppe: Gesichtsaehnlichkeit, Laufzeit, Fehler, Zellen ohne erkanntes Gesicht."""
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault(tuple(r[g] for g in group), []).append(r)
    out = {}
    for k, rs in groups.items():
        ok = [r for r in rs if r["status"] == "ok"]
        sims = [r["sim"] for r in ok if r.get("sim") is not None]
        out[k] = {"cells": len(rs), "errors": len(rs) - len(ok), "no_face": len([r for r in ok if r.get("sim") is None]),
                  "small_face": len([r for r in ok if r.get("face_px") is not None and r.get("small_face")]),
                  "sim": _stats(sims), "seconds": _stats([r["seconds"] for r in ok if r.get("seconds") is not None])}
    return out


def _f(v, d=2):
    return "-" if v is None else f"{v:.{d}f}".replace(".", ",")


def verdict(sim, thresholds) -> str:
    if sim is None:
        return "kein Gesicht"
    return "passt" if sim >= thresholds["passt"] else ("unsicher" if sim >= thresholds["unsicher"] else "weicht ab")


def markdown_report(cfg: dict, rows: list[dict], title: str = "") -> str:
    """Markdown mit Tabelle je Szene und Gesamtuebersicht je Workflow."""
    wf_label = {w["id"]: w["label"] for w in cfg["workflows"]}
    sc_label = {s["id"]: s["label"] for s in cfg["scenes"]}
    th = cfg.get("thresholds", {"unsicher": 0.35, "passt": 0.5})
    lines = [f"# Testmatrix {cfg['name']}" + (f" - {title}" if title else ""), "",
             "Gesichtsaehnlichkeit zur Referenz (InsightFace, Kosinus; Schwellen: >= "
             f"{_f(th['passt'])} passt, {_f(th['unsicher'])}-{_f(th['passt'])} unsicher). Zeit in Sekunden je Bild. "
             "Gesicht unter der Mindestgroesse zaehlt mit, wird aber als 'klein' gezaehlt (Wert unzuverlaessig).", ""]
    by_ws = aggregate(rows)
    by_w = aggregate(rows, ("workflow",))
    lines += ["## Gesamt je Workflow", "", "| Workflow | Zellen | Fehler | Aehnlichkeit Mittel | SD | Min | Max | kein Gesicht | kleines Gesicht | Zeit Mittel (s) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for w in cfg["workflows"]:
        a = by_w.get((w["id"],))
        if a:
            s = a["sim"]
            lines.append(f"| {w['label']} (`{w['id']}`) | {a['cells']} | {a['errors']} | {_f(s['mean'])} | {_f(s['sd'])} | {_f(s['min'])} | {_f(s['max'])} | "
                         f"{a['no_face']} | {a['small_face']} | {_f(a['seconds']['mean'], 0)} |")
    for sc in cfg["scenes"]:
        lines += ["", f"## Szene {sc['label']} (`{sc['id']}`, {sc['fmt']})", "", f"Prompt: {sc['prompt']}", "",
                  "| Workflow | Seeds | Fehler | Aehnlichkeit Mittel | SD | Min | Max | einzeln (Seeds in Reihenfolge) | Zeit Mittel (s) |", "|---|---|---|---|---|---|---|---|---|"]
        for w in cfg["workflows"]:
            a = by_ws.get((w["id"], sc["id"]))
            if not a:
                continue
            single = [r for r in sorted(rows, key=lambda r: r["seed"]) if r["workflow"] == w["id"] and r["scene"] == sc["id"]]
            ein = ", ".join(_f(r.get("sim")) if r["status"] == "ok" else "FEHLER" for r in single)
            s = a["sim"]
            lines.append(f"| {w['label']} | {a['cells']} | {a['errors']} | {_f(s['mean'])} ({verdict(s['mean'], th)}) | {_f(s['sd'])} | "
                         f"{_f(s['min'])} | {_f(s['max'])} | {ein} | {_f(a['seconds']['mean'], 0)} |")
    errs = [r for r in rows if r["status"] != "ok"]
    if errs:
        lines += ["", "## Fehlerzellen", ""] + [f"- {wf_label.get(r['workflow'], r['workflow'])} / {sc_label.get(r['scene'], r['scene'])} / Seed {r['seed']}: {r.get('error', '')[:200]}" for r in errs]
    return "\n".join(lines) + "\n"


def contact_sheet(cfg: dict, rows: list[dict], scene_id: str, out_path: Path, thumb: int = 360) -> Path | None:
    """Kontaktbogen einer Szene: Zeilen = Workflows, Spalten = Seeds. Beschriftung mit Aehnlichkeit."""
    from PIL import Image, ImageDraw
    seeds = sorted({r["seed"] for r in rows if r["scene"] == scene_id})
    wfs = [w for w in cfg["workflows"] if any(r["workflow"] == w["id"] and r["scene"] == scene_id for r in rows)]
    if not seeds or not wfs:
        return None
    lab_h, left = 22, 130
    cells = {(r["workflow"], r["seed"]): r for r in rows if r["scene"] == scene_id}
    first = next((r["path"] for r in cells.values() if r["status"] == "ok" and r.get("path") and Path(r["path"]).exists()), None)
    ratio = 1.0
    if first:
        with Image.open(first) as sample:
            ratio = sample.height / sample.width
    th = max(1, round(thumb * ratio))
    sheet = Image.new("RGB", (left + len(seeds) * thumb, 24 + len(wfs) * (th + lab_h)), "white")
    d = ImageDraw.Draw(sheet)
    for ci, seed in enumerate(seeds):
        d.text((left + ci * thumb + 4, 6), f"Seed {seed}", fill="black")
    for ri, w in enumerate(wfs):
        y = 24 + ri * (th + lab_h)
        d.text((4, y + th // 2), w["label"], fill="black")
        for ci, seed in enumerate(seeds):
            r = cells.get((w["id"], seed))
            x = left + ci * thumb
            if r and r["status"] == "ok" and r.get("path") and Path(r["path"]).exists():
                with Image.open(r["path"]) as src:
                    im = src.convert("RGB")
                im.thumbnail((thumb, th))
                sheet.paste(im, (x, y))
                d.text((x + 4, y + th + 4), f"{_f(r.get('sim'))}  {_f(r.get('seconds'), 0)} s", fill="black")
            else:
                d.text((x + 4, y + th // 2), "kein Bild" if not r else "FEHLER", fill="red")
    out_path = Path(out_path)
    if out_path.exists():   # nie ueberschreiben
        i = 2
        while out_path.with_name(f"{out_path.stem}_{i}{out_path.suffix}").exists():
            i += 1
        out_path = out_path.with_name(f"{out_path.stem}_{i}{out_path.suffix}")
    sheet.save(out_path, quality=90)
    return out_path
