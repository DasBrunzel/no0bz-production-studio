"""Misst die Pruefungen aus `qc/checks.py` (und die Gesichtsmetrik) an ECHTEN Ergebnissen, ohne ComfyUI.

Nur Lesen: Bilder, Sidecars und `.review.json` werden nie veraendert. Ergebnisse mit `nsfw: true` im Sidecar oder
"nsfw" im Pfad werden nicht geoeffnet, nur gezaehlt.

Rohdaten (mit Bildpfaden) gehen nach <data>/qc_eval/rohdaten.jsonl (lokal, nicht versioniert); bereits gemessene
Bilder (gleicher Pfad, gleiche Aenderungszeit) werden beim naechsten Lauf uebersprungen. Die Zusammenfassung ohne
Pfade steht in <data>/qc_eval/zusammenfassung.json und wird ausgegeben. Sie zaehlt die Ablehnungs-Stichwoerter aus
der Oberflaeche (`reasons` in `.review.json`) und je Pruefung den Status gegen jedes Stichwort ("grund:<Stichwort>"),
damit sich Trefferquoten bestimmen lassen (z. B. Pruefung "text" gegen Stichwort "Text").

Aufruf:
  .venv/bin/python scripts/qc_eval_real.py [--data Bilder/Data] [--vision qwen3-vl:4b] [--no-face] [--no-clip]
  .venv/bin/python scripts/qc_eval_real.py --summary-only
  .venv/bin/python scripts/qc_eval_real.py --neu
`--neu` misst alle Bilder frisch (z. B. nach einer Aenderung an `qc/checks.py`) und schreibt in eine neue Datei
`rohdaten_<Datum>.jsonl` (gibt es die schon, `rohdaten_<Datum>_2.jsonl` usw.); aeltere Rohdaten bleiben erhalten.
Ohne `--neu` wird die neueste Rohdaten-Datei weitergefuehrt (so setzt auch ein abgebrochener `--neu`-Lauf fort). Tabelle und Zusammenfassung tragen dieselbe Endung.
`--vision` nur, wenn ein lokaler Ollama (Loopback) laeuft und das Modell schon vorhanden ist (keine Installation).
"""
import argparse
import datetime
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.qc import checks  # noqa: E402
from no0bz_production_studio.review import REJECT_REASONS  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}

# Bekannte Textlage der Prompt-Tests vom 2026-12-09 (docs/knowledge/modelltests.md, Sichtprobe):
# Requisiten A = Vorlage "no text" (5 von 8 mit Buchstaben, Einzelbilder siehe TEXT_PROPS_A_POS), B und C = sauber;
# Orte A und B = Schilder mit lesbarer/verzerrter Schrift, C = "blank" (meist leer, Restschrift moeglich -> nicht gewertet).
# o0 Kassette, o1 CD, o2 Flasche, o3 Buch; Buchstaben per Sichtprobe (2026-12-10 nachgeprueft).
TEXT_PROPS_A_POS = {"A_aktuell_o0_v01", "A_aktuell_o0_v02", "A_aktuell_o2_v01", "A_aktuell_o2_v02", "A_aktuell_o3_v02"}


def text_label(rel: Path) -> str | None:
    """'text' | 'clean' | None (unbekannt) fuer die beiden Prompt-Testsaetze."""
    parts, stem = rel.parts, rel.stem
    if parts[0] == "props_text_test" and len(parts) >= 3 and parts[1] == "2026-12-09":
        if stem.startswith("A_aktuell"):
            return "text" if stem in TEXT_PROPS_A_POS else "clean"
        return "clean"
    if parts[0] == "orte_text_test" and len(parts) >= 3 and parts[1] == "2026-12-09":
        if stem.endswith(("_v01", "_v02")) and stem[:2] in ("A_", "B_"):
            return "text"
    return None


def collect(data: Path):
    """Alle Ergebnisse mit Sidecar (Schluessel "workflow"); NSFW wird nur gezaehlt."""
    items, nsfw = [], 0
    for img in sorted(data.rglob("*")):
        if img.suffix.lower() not in IMG_EXT or "qc_eval" in img.parts:
            continue
        side = img.with_suffix(".json")
        if not side.is_file():
            continue
        try:
            meta = json.loads(side.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(meta, dict) or "workflow" not in meta:
            continue
        if meta.get("nsfw") or any("nsfw" in p.lower() for p in img.relative_to(data).parts):
            nsfw += 1
            continue
        rev = img.with_name(img.stem + ".review.json")
        review = {}
        if rev.is_file():
            try:
                review = json.loads(rev.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                review = {}
        items.append((img, meta, review))
    return items, nsfw


def new_raw_file(out: Path, day) -> Path:
    """Freie neue Rohdaten-Datei fuer `--neu`: rohdaten_<Datum>.jsonl, bei einem zweiten Lauf am selben Tag _2, _3 ...
    Vorhandene Dateien werden nie weitergefuehrt oder ueberschrieben (ein abgebrochener Lauf setzt ohne `--neu` fort)."""
    base = f"rohdaten_{day.isoformat()}"
    raw, n = out / f"{base}.jsonl", 1
    while raw.exists():
        n += 1
        raw = out / f"{base}_{n}.jsonl"
    return raw


_REGISTRY = None


def workflow_spec(meta: dict):
    """Workflow laut Sidecar aus workflows/manifest.json (fuer `size_from` und `faces_same_person`), sonst None."""
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = WorkflowRegistry(ROOT / "workflows")
    return _REGISTRY.spec_for(meta)


def measure(img: Path, meta: dict, emb, fe, vision) -> dict:
    row = {}
    t = time.time()
    spec = workflow_spec(meta)
    row["format"] = checks.check_format(img, fmt=meta.get("format"), size_from=spec.size_from if spec else None)
    row["sharp"], row["exposure"] = checks.check_defects(img)
    row["compression"] = checks.check_compression(img)
    row["text"] = checks.check_text(img)
    if vision:
        row["text_vision"] = checks.check_text(img, vision)
    if fe is not None:
        try:
            row["composition"] = checks.check_composition(img, fe)
        except Exception as e:  # unlesbares Bild o. Ae.
            row["composition"] = {"status": "fehler", "hint": str(e)[:200]}
    refs = [{"role": r.get("role"), "path": r.get("file"), "name": r.get("name")}
            for r in meta.get("references") or [] if r.get("file") and Path(r["file"]).is_file()]
    row["refs_missing"] = len([r for r in meta.get("references") or [] if r.get("file") and not Path(r["file"]).is_file()])
    other = [r for r in refs if r["role"] != "character"]
    if other and emb is not None:
        row["reference"] = checks.check_reference(emb, img, other)
    chars = [r["path"] for r in refs if r["role"] == "character"]
    if chars and fe is not None:
        try:
            res = fe.compare(str(img), chars, same_person=bool(spec and spec.data.get("faces_same_person")))
            row["face"] = {"mean": res["mean_similarity"], "faces": res["faces_in_generated"], "px": res["face_px"],
                           "det": res["face_det"], "rule": res["face_rule"]}
        except Exception as e:
            row["face"] = {"error": str(e)[:200]}
    row["seconds"] = round(time.time() - t, 1)
    return row


def summarize(rows: list[dict], nsfw: int) -> dict:
    """Zaehlungen je Pruefung und Label, ohne Pfade."""
    from collections import Counter, defaultdict
    s = {"results": len(rows), "nsfw_skipped": nsfw, "review": Counter(r["review"] for r in rows),
         "notes": sum(1 for r in rows if r.get("note")),
         "reasons": Counter(x for r in rows for x in r.get("reasons") or []),
         "rejected_without_reason": sum(1 for r in rows if r["review"] == "rejected" and not r.get("reasons")),
         "checks": {}}
    for key in ("format", "sharp", "exposure", "compression", "text", "text_vision", "composition"):
        by = defaultdict(Counter)
        for r in rows:
            if key in r["m"]:
                by["alle"][r["m"][key]["status"]] += 1
                by["review:" + r["review"]][r["m"][key]["status"]] += 1
                if r.get("text_label"):
                    by["textlabel:" + r["text_label"]][r["m"][key]["status"]] += 1
                for x in r.get("reasons") or []:
                    by["grund:" + x][r["m"][key]["status"]] += 1
        s["checks"][key] = {k: dict(v) for k, v in by.items()}
    ref, ref_by = defaultdict(Counter), defaultdict(Counter)
    for r in rows:
        for x in r["m"].get("reference", []):
            ref[x.get("role")][x["status"]] += 1
            for g in r.get("reasons") or []:
                ref_by[f"grund:{g}|{x.get('role')}"][x["status"]] += 1
    s["checks"]["reference"] = {k: dict(v) for k, v in ref.items()}
    s["checks"]["reference_nach_grund"] = {k: dict(v) for k, v in ref_by.items()}
    face, face_by = Counter(), defaultdict(Counter)
    for r in rows:
        f = r["m"].get("face")
        if not f:
            continue
        if f.get("mean") is not None:
            v = f["mean"]
            st = "passt" if v >= 0.5 else ("unsicher" if v >= 0.35 else "weicht_ab")
        else:
            st = "kein_gesicht"
        face[st] += 1
        for g in r.get("reasons") or []:
            face_by["grund:" + g][st] += 1
    s["checks"]["face"] = dict(face)
    s["checks"]["face_nach_grund"] = {k: dict(v) for k, v in face_by.items()}
    s["reasons"] = {k: s["reasons"][k] for k in REJECT_REASONS if s["reasons"][k]}
    return s


def review_reasons(review: dict) -> list[str]:
    """Stichwoerter nur bei abgelehnten Bildern; aeltere review.json ohne Feld -> []."""
    if review.get("status") != "rejected":
        return []
    return [x for x in review.get("reasons") or [] if x in REJECT_REASONS]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", default=str(ROOT / "Bilder" / "Data"))
    a.add_argument("--vision", default="", help="Ollama-Modell, z. B. qwen3-vl:4b (nur lokal, nur wenn vorhanden)")
    a.add_argument("--ollama", default="http://127.0.0.1:11434")
    a.add_argument("--no-face", action="store_true")
    a.add_argument("--no-clip", action="store_true")
    a.add_argument("--summary-only", action="store_true")
    a.add_argument("--neu", action="store_true", help="alle Bilder neu messen, neue Rohdaten-Datei mit Datum")
    o = a.parse_args()
    data = Path(o.data).resolve()
    out = data / "qc_eval"
    out.mkdir(exist_ok=True)
    if o.neu:
        raw = new_raw_file(out, datetime.date.today())
    else:
        known = sorted(out.glob("rohdaten*.jsonl"), key=lambda f: f.stat().st_mtime)
        raw = known[-1] if known else out / "rohdaten.jsonl"
    suffix = raw.stem.removeprefix("rohdaten")
    done = {}
    if raw.is_file():
        for line in raw.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[(r["path"], r["mtime"])] = r
    items, nsfw = collect(data)
    emb = fe = None
    vision = {"url": o.ollama, "model": o.vision} if o.vision else None
    if not o.summary_only:
        if not o.no_clip:
            from no0bz_production_studio.classify import Classifier, models_ready
            emb = Classifier() if models_ready() else None
        if not o.no_face:
            from no0bz_production_studio.qc.face import FaceEngine, models_present
            fe = FaceEngine() if models_present() else None
        print(f"{len(items)} Ergebnisse, {nsfw} NSFW uebersprungen, CLIP {'ja' if emb else 'nein'}, Gesicht {'ja' if fe else 'nein'}, Vision {o.vision or 'nein'}", flush=True)
    rows = []
    with raw.open("a", encoding="utf-8") as fh:
        for i, (img, meta, review) in enumerate(items, 1):
            key = (str(img), img.stat().st_mtime)
            old = done.get(key)
            need_vision = vision and old is not None and "text_vision" not in old["m"]
            if old is not None and not need_vision or o.summary_only:
                if old is None:
                    continue
                r = old
            else:
                m = measure(img, meta, emb, fe, vision) if old is None else {**old["m"], "text_vision": checks.check_text(img, vision)}
                r = {"path": str(img), "mtime": img.stat().st_mtime, "m": m}
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                fh.flush()
                if i % 25 == 0:
                    print(f"{i}/{len(items)}", flush=True)
            rel = img.relative_to(data)
            r = {**r, "rel": str(rel), "project": rel.parts[0], "workflow": (meta.get("workflow") or {}).get("id"),
                 "review": review.get("status") or "unreviewed", "note": review.get("note") or "",
                 "reasons": review_reasons(review), "text_label": text_label(rel)}
            rows.append(r)
    # letzte Messung je Bild gewinnt
    latest = {}
    for r in rows:
        latest[r["path"]] = r
    rows = list(latest.values())
    (out / f"tabelle{suffix}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    s = summarize(rows, nsfw)
    (out / f"zusammenfassung{suffix}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))
    print(f"Rohdaten: {raw.name}", flush=True)


if __name__ == "__main__":
    main()
