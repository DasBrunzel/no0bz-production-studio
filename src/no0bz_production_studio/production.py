"""Phase 5: Produktionsprojekte anbinden.

Grundsaetze (docs/PHASE5_ENTWURF.md):
- Das Studio schreibt nur unter `<root>/<studio_dir>/` des registrierten Produktionsprojekts.
- Nur kopieren: nie loeschen, nie ueberschreiben, nie zurueckholen. Jede Datei bekommt einen SHA-256.
- Gleicher Name und gleicher Inhalt: ueberspringen. Gleicher Name, anderer Inhalt: neue Datei mit Zaehler (Konflikt).
- Zuerst ein Trockenlauf (`build_plan`), geschrieben wird erst mit `apply_plan` und nur, wenn der Stand unveraendert ist.
"""
import hashlib
import json
import os
import re
import shutil
import zipfile
from datetime import date, datetime
from pathlib import Path

from .config import ROOT
from .errors import StudioError

REGISTRY = ROOT / "config" / "production_projects.json"
SUBDIRS = ("references", "scenes", "generations", "approved", "exports")
MANIFEST = "manifest.json"
MAX_ITEMS = 500
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
DIR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
ABS_RE = re.compile(r"^(/|[A-Za-z]:[\\/]|\\\\)")


# --- Registrierung --------------------------------------------------------------------------------

def load_registry(file: Path = REGISTRY) -> list[dict]:
    try:
        data = json.loads(Path(file).read_text("utf-8")) if Path(file).is_file() else {}
    except ValueError:
        raise StudioError(f"{Path(file).name} ist nicht lesbar (kein gueltiges JSON).") from None
    return [p for p in data.get("projects", []) if isinstance(p, dict) and p.get("id") and p.get("root")]


def _save_registry(projects: list[dict], file: Path) -> None:
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_name(file.name + ".tmp")
    tmp.write_text(json.dumps({"projects": projects}, indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, file)


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def check_root(root: str, protected: list[Path]) -> Path:
    """Prueft den Projektordner: absolut, vorhanden, nicht zu breit, nicht im Studio selbst."""
    root = str(root or "").strip()
    if not root:
        raise StudioError("Bitte den Ordner des Produktionsprojekts angeben.")
    p = Path(root).expanduser()
    if not p.is_absolute():
        raise StudioError("Bitte einen absoluten Pfad angeben.")
    if not p.is_dir():
        raise StudioError(f"Der Ordner existiert nicht: {p}")
    r = p.resolve()
    if r == Path(r.anchor) or r == Path.home().resolve() or r in Path.home().resolve().parents:
        raise StudioError("Dieser Ordner ist zu breit (Laufwerkswurzel oder Benutzerordner). Bitte den Ordner des Projekts waehlen.")
    for q in protected:
        q = Path(q)
        if q.exists() and (_is_within(r, q) or _is_within(q, r)):
            raise StudioError(f"Der Ordner liegt im oder um einen Studio-Ordner ({q}). Das Produktionsprojekt muss ein eigener Ordner sein.")
    return r


def register(project_id: str, name: str, root: str, protected: list[Path], studio_dir: str = "reference_studio",
             file: Path = REGISTRY) -> dict:
    if not ID_RE.match(project_id or ""):
        raise StudioError("Kurzname: nur Kleinbuchstaben, Ziffern und Bindestrich (hoechstens 40 Zeichen, nicht mit Bindestrich beginnen).")
    if not DIR_RE.match(studio_dir or ""):
        raise StudioError("Name des Studio-Unterordners: nur Buchstaben, Ziffern, Bindestrich und Unterstrich (ein einzelner Ordnername).")
    name = " ".join(str(name or "").split())[:80] or project_id
    r = check_root(root, protected)
    projects = load_registry(file)
    if any(p["id"] == project_id for p in projects):
        raise StudioError(f"Der Kurzname '{project_id}' ist schon vergeben.")
    if any(Path(p["root"]).resolve() == r for p in projects):
        raise StudioError("Dieser Ordner ist schon als Produktionsprojekt eingetragen.")
    entry = {"id": project_id, "name": name, "root": str(r), "studio_dir": studio_dir}
    _save_registry(projects + [entry], file)
    return entry


def unregister(project_id: str, file: Path = REGISTRY) -> None:
    """Entfernt nur den Eintrag. Dateien im Produktionsprojekt bleiben unberuehrt."""
    projects = load_registry(file)
    if not any(p["id"] == project_id for p in projects):
        raise StudioError("Unbekanntes Produktionsprojekt.")
    _save_registry([p for p in projects if p["id"] != project_id], file)


def get_project(project_id: str, file: Path = REGISTRY) -> dict:
    for p in load_registry(file):
        if p["id"] == project_id:
            return p
    raise StudioError("Unbekanntes Produktionsprojekt.")


def studio_path(pp: dict) -> Path:
    root = Path(pp["root"]).resolve()
    sd = root / pp.get("studio_dir", "reference_studio")
    if sd.is_symlink() or (sd.exists() and not _is_within(sd, root)):
        raise StudioError("Der Studio-Unterordner ist ein Link oder liegt ausserhalb des Projekts. Abgebrochen.")
    return sd


def connect(pp: dict) -> dict:
    """Legt `<root>/<studio_dir>/` mit den Unterordnern und einem leeren Manifest an (nur nach Bestaetigung aufrufen)."""
    root = Path(pp["root"])
    if not root.is_dir():
        raise StudioError(f"Der Projektordner existiert nicht mehr: {root}")
    sd = studio_path(pp)
    created = []
    for d in (sd, *[sd / x for x in SUBDIRS]):
        if not d.exists():
            d.mkdir(parents=True)
            created.append(str(d.relative_to(root)))
    m = sd / MANIFEST
    if not m.exists():
        _write_manifest(sd, {"version": 1, "project": pp["id"], "entries": []})
        created.append(str(m.relative_to(root)))
    return {"studio_dir": str(sd), "created": created}


def status(pp: dict) -> dict:
    root = Path(pp["root"])
    out = {"id": pp["id"], "name": pp["name"], "root": pp["root"], "studio_dir": pp.get("studio_dir", "reference_studio"),
           "root_exists": root.is_dir(), "connected": False, "files": 0}
    if out["root_exists"]:
        sd = root / out["studio_dir"]
        out["connected"] = sd.is_dir() and (sd / MANIFEST).is_file()
        if out["connected"]:
            out["files"] = sum(1 for e in _read_manifest(sd).get("entries", []) if e.get("kind") != "archive")
    return out


# --- Manifest -------------------------------------------------------------------------------------

def _read_manifest(sd: Path) -> dict:
    f = sd / MANIFEST
    try:
        return json.loads(f.read_text("utf-8")) if f.is_file() else {"version": 1, "entries": []}
    except ValueError:
        raise StudioError("manifest.json im Produktionsprojekt ist nicht lesbar. Es wird nichts geschrieben.") from None


def _write_manifest(sd: Path, data: dict) -> None:
    tmp = sd / (MANIFEST + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, sd / MANIFEST)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


# --- Namen und Begleitdaten -----------------------------------------------------------------------

def _clean(s: str) -> str:
    out = re.sub(r"[^\w.\-]+", "_", str(s), flags=re.UNICODE).strip("._")
    return out or "x"


def format_dir(fmt) -> str:
    """'16:9' -> '16x9', '9:16' -> '9x16'; alles andere nach Seitenverhaeltnis oder 'sonstige'."""
    m = re.fullmatch(r"(\d{1,2}):(\d{1,2})", str(fmt or ""))
    return f"{m.group(1)}x{m.group(2)}" if m else "sonstige"


def _strip_paths(v):
    """Absolute Pfade in Begleitdaten durch den Dateinamen ersetzen (keine lokalen Pfade ins Produktionsprojekt)."""
    if isinstance(v, str):
        return re.split(r"[\\/]", v.rstrip("\\/"))[-1] if ABS_RE.match(v) else v
    if isinstance(v, list):
        return [_strip_paths(x) for x in v]
    if isinstance(v, dict):
        return {k: _strip_paths(x) for k, x in v.items()}
    return v


def sanitize_meta(meta: dict) -> dict:
    m = _strip_paths(meta)
    m["references"] = [{"role": r.get("role"), "name": r.get("name"), "sha256": r.get("sha256"),
                        "file": _base(r.get("file"))} for r in meta.get("references", []) if isinstance(r, dict)]
    return m


def _base(path) -> str:
    return re.split(r"[\\/]", str(path or "").rstrip("\\/"))[-1]


def scene_text(meta: dict, source: dict) -> str:
    lines = [f"- {r.get('role')}: {r.get('name') or _base(r.get('file'))}" for r in meta.get("references", []) if isinstance(r, dict)]
    refs = "\n".join(lines) or "- keine"
    wf = (meta.get("workflow") or {}).get("id") if isinstance(meta.get("workflow"), dict) else meta.get("workflow")
    where = " / ".join(x for x in (source["project"], source.get("date"), source["name"]) if x)
    return (f"Szene: {where}\n"
            f"Format: {meta.get('format') or '-'}   Seed: {meta.get('seed')}   Workflow: {wf or '-'}   Engine: {meta.get('engine') or '-'}\n\n"
            f"Prompt:\n{meta.get('prompt') or '(kein Prompt gespeichert)'}\n\nReferenzen:\n{refs}\n")


# --- Trockenlauf ----------------------------------------------------------------------------------

class _Hashes:
    """Hash je Quelldatei, im Lauf zwischengespeichert (Pfad, Groesse, Zeit)."""

    def __init__(self):
        self._c = {}

    def get(self, p: Path) -> str:
        st = p.stat()
        k = (str(p), st.st_size, st.st_mtime_ns)
        if k not in self._c:
            self._c[k] = sha256_file(p)
        return self._c[k]


def _free_dest(sd: Path, rel: Path, sha: str, taken: dict | None = None) -> tuple[str, Path]:
    """('copy'|'skip'|'conflict', Ziel relativ zu sd). Ueberschreibt nie. `taken`: schon im Plan belegte Ziele (Ziel -> Hash)."""
    base = rel
    taken = taken if taken is not None else {}
    for i in range(1, 100):
        cand = base if i == 1 else base.with_name(f"{base.stem}_{i}{base.suffix}")
        if cand.as_posix() in taken:
            if taken[cand.as_posix()] == sha:
                return "skip", cand
            continue
        full = sd / cand
        if full.is_symlink():
            raise StudioError(f"{cand} im Produktionsprojekt ist ein Link. Abgebrochen.")
        if not full.exists():
            return ("copy" if i == 1 else "conflict"), cand
        if full.is_file() and sha256_file(full) == sha:
            return "skip", cand
    raise StudioError(f"Zu viele gleichnamige Dateien fuer {base.name}.")


def build_plan(pp: dict, items: list[dict], *, include_meta: bool = True, include_references: bool = True,
               include_real_photos: bool = False, origin_of=None) -> dict:
    """Trockenlauf: was wuerde kopiert. `items`: je freigegebenem Ergebnis
    {rel, path, status, meta, review, sidecar, video, project, date, name, fmt}. Schreibt nichts."""
    if not items or len(items) > MAX_ITEMS:
        raise StudioError("Keine oder zu viele Bilder ausgewaehlt.")
    sd = studio_path(pp)
    if not (sd / MANIFEST).is_file():
        raise StudioError("Das Produktionsprojekt ist noch nicht verbunden (Ordner reference_studio fehlt).")
    hashes = _Hashes()
    actions, skipped_items, notes = [], [], []
    seen, taken = {}, {}   # seen: (Ziel, Hash) schon geplant; taken: Ziel -> Hash, damit zwei verschiedene Dateien nie dasselbe Ziel bekommen

    def add(kind, src: Path, rel: Path, source: dict, status=None, content: bytes | None = None):
        sha = hashlib.sha256(content).hexdigest() if content is not None else hashes.get(src)
        key = (str(rel), sha)
        if key in seen:
            return
        act, dest = _free_dest(sd, rel, sha, taken)
        taken[dest.as_posix()] = sha
        seen[key] = dest
        actions.append({"kind": kind, "src": str(src) if content is None else None, "content": content.decode("utf-8") if content is not None else None,
                        "dest": dest.as_posix(), "sha256": sha, "size": len(content) if content is not None else src.stat().st_size,
                        "action": act, "source": source, **({"status": status} if status else {})})

    for it in items:
        if it["status"] != "approved":
            skipped_items.append({"path": it["rel"], "reason": f"Status {it['status']} (nur freigegebene Bilder werden bereitgestellt)"})
            continue
        p = Path(it["path"])
        if not p.is_file():
            skipped_items.append({"path": it["rel"], "reason": "Bilddatei nicht gefunden"})
            continue
        # Flacher Ergebnisordner (<Projekt>/<Name>.png): der Elternordner ist das Projekt selbst, kein Datum. Sonst steht der Name doppelt im Dateinamen.
        day = "" if it["date"] == it["project"] else it["date"]
        stem = _clean("_".join(x for x in (it["project"], day, it["name"]) if x))
        source = {"project": it["project"], "date": day, "name": it["name"], "path": it["rel"]}
        fdir = Path("approved") / format_dir(it.get("fmt"))
        add("approved", p, fdir / (stem + p.suffix.lower()), source, "approved")
        if it.get("video") and Path(it["video"]).is_file():
            add("approved", Path(it["video"]), fdir / (stem + Path(it["video"]).suffix.lower()), source, "approved")
        if include_meta:
            meta = sanitize_meta(it.get("meta") or {})
            add("meta", Path(it["sidecar"]), fdir / (stem + ".json"), source, content=json.dumps(meta, indent=1, ensure_ascii=False).encode("utf-8"))
            rev = {k: (it.get("review") or {}).get(k) for k in ("status", "note") if (it.get("review") or {}).get(k) is not None}
            add("meta", Path(it["sidecar"]), fdir / (stem + ".review.json"), source, content=json.dumps(rev, indent=1, ensure_ascii=False).encode("utf-8"))
            add("scene", p, Path("scenes") / (stem + ".txt"), source, content=scene_text(it.get("meta") or {}, source).encode("utf-8"))
        if include_references:
            for r in (it.get("meta") or {}).get("references", []):
                if not isinstance(r, dict) or not r.get("file"):
                    continue
                rp = Path(r["file"])
                role = _clean(r.get("role") or "unbekannt")
                label = _clean(r.get("name") or rp.stem)
                if not rp.is_file():
                    notes.append(f"Referenz nicht gefunden und nicht kopiert: {rp.name} ({it['name']})")
                    continue
                if r.get("role") == "character" and not include_real_photos and (origin_of is None or origin_of(rp) != "fictional"):
                    notes.append(f"Charakter-Referenz {rp.name} nicht kopiert (Foto einer realen Person oder Herkunft unbekannt); nur mit eigener Bestaetigung.")
                    continue
                sha = hashes.get(rp)
                add("reference", rp, Path("references") / role / f"{label}__{sha[:8]}{rp.suffix.lower()}", {**source, "reference": rp.name})
    plan = {"project": pp["id"], "actions": actions, "skipped_items": skipped_items, "notes": sorted(set(notes))}
    plan["counts"] = {a: sum(1 for x in actions if x["action"] == a) for a in ("copy", "skip", "conflict")}
    plan["plan_id"] = hashlib.sha256(json.dumps([(a["dest"], a["sha256"], a["action"]) for a in actions], sort_keys=True).encode()).hexdigest()[:16]
    return plan


def public_plan(plan: dict) -> dict:
    """Plan ohne Dateiinhalte und ohne lokale Quellpfade fuer die Oberflaeche."""
    return {**plan, "actions": [{k: v for k, v in a.items() if k not in ("src", "content")} for a in plan["actions"]]}


# --- Schreiben ------------------------------------------------------------------------------------

def apply_plan(pp: dict, plan: dict, expected_id: str) -> dict:
    """Fuehrt einen Plan aus. Der Plan muss dem zuvor angezeigten entsprechen (`expected_id`)."""
    if plan["plan_id"] != expected_id:
        raise StudioError("Der Stand hat sich seit der Vorschau geaendert. Bitte die Vorschau neu erstellen.")
    sd = studio_path(pp)
    manifest = _read_manifest(sd)
    entries = {e["file"]: e for e in manifest.get("entries", [])}
    done, failed = [], []
    now = datetime.now().isoformat(timespec="seconds")
    try:
        for a in plan["actions"]:
            dest = sd / a["dest"]
            if a["action"] == "skip":
                done.append(a)
                continue
            if not _is_within(dest.parent if dest.parent.exists() else sd, sd):
                failed.append({"dest": a["dest"], "reason": "Ziel ausserhalb des Studio-Ordners"})
                continue
            if dest.exists() or dest.is_symlink():   # kurz vor dem Schreiben erneut: nie ueberschreiben
                failed.append({"dest": a["dest"], "reason": "Datei ist inzwischen vorhanden, nichts ueberschrieben"})
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".part")
            try:
                if a["content"] is not None:
                    tmp.write_bytes(a["content"].encode("utf-8"))
                else:
                    shutil.copyfile(a["src"], tmp)
                if sha256_file(tmp) != a["sha256"]:
                    tmp.unlink(missing_ok=True)
                    failed.append({"dest": a["dest"], "reason": "Pruefsumme nach dem Kopieren abweichend (Quelle hat sich geaendert?)"})
                    continue
                if dest.exists():
                    tmp.unlink(missing_ok=True)
                    failed.append({"dest": a["dest"], "reason": "Datei ist inzwischen vorhanden, nichts ueberschrieben"})
                    continue
                os.replace(tmp, dest)
            except OSError as e:
                tmp.unlink(missing_ok=True)
                failed.append({"dest": a["dest"], "reason": f"Kopieren fehlgeschlagen: {e}"})
                continue
            done.append(a)
    finally:
        for a in done:
            entries[a["dest"]] = {"file": a["dest"], "kind": a["kind"], "sha256": a["sha256"], "size": a["size"],
                                  "status": a.get("status", "-"), "source": a["source"], "at": entries.get(a["dest"], {}).get("at", now)}
        manifest.update(version=1, project=pp["id"], entries=sorted(entries.values(), key=lambda e: e["file"]))
        if sd.is_dir():
            _write_manifest(sd, manifest)
    return {"copied": sum(1 for a in done if a["action"] != "skip"), "skipped": sum(1 for a in done if a["action"] == "skip"),
            "conflicts": sum(1 for a in done if a["action"] == "conflict"), "failed": failed,
            "done": [{"dest": a["dest"], "kind": a["kind"], "sha256": a["sha256"], "action": a["action"], "source": a["source"]} for a in done]}


# --- Archiv ---------------------------------------------------------------------------------------

def archive(pp: dict, name: str) -> dict:
    """ZIP aller bereitgestellten, freigegebenen Bilder (mit Begleitdaten und Liste) nach `exports/`. Nichts wird geloescht oder veraendert."""
    sd = studio_path(pp)
    manifest = _read_manifest(sd)
    files = [e for e in manifest.get("entries", []) if e.get("kind") in ("approved", "meta", "scene")]
    if not any(e["kind"] == "approved" for e in files):
        raise StudioError("Es wurde noch nichts bereitgestellt, das archiviert werden koennte.")
    stem = f"{date.today():%Y-%m-%d}_{_clean(name or 'archiv')}"
    out = sd / "exports" / f"{stem}.zip"
    n = 1
    while out.exists():
        n += 1
        out = sd / "exports" / f"{stem}_{n}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    included, changed = [], []
    tmp = out.with_name(out.name + ".part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for e in files:
            f = sd / e["file"]
            if not f.is_file():
                changed.append({"file": e["file"], "reason": "fehlt im Produktionsprojekt"})
                continue
            if sha256_file(f) != e["sha256"]:
                changed.append({"file": e["file"], "reason": "wurde nach dem Bereitstellen veraendert (Pruefsumme weicht ab)"})
                continue
            z.write(f, e["file"])
            included.append(e)
        lines = [f"# Archiv {stem}", "", f"Produktionsprojekt: {pp['name']}", f"Erstellt: {datetime.now():%Y-%m-%d %H:%M}", "",
                 "| Datei | Art | SHA-256 | Quelle (Studio) |", "|---|---|---|---|"]
        lines += [f"| {e['file']} | {e['kind']} | {e['sha256'][:16]}... | {e['source'].get('project')}/{e['source'].get('date')}/{e['source'].get('name')} |" for e in included]
        if changed:
            lines += ["", "## Nicht aufgenommen", ""] + [f"- {c['file']}: {c['reason']}" for c in changed]
        z.writestr("liste.md", "\n".join(lines) + "\n")
        z.writestr("manifest.json", json.dumps({**manifest, "entries": included}, indent=1, ensure_ascii=False))
    os.replace(tmp, out)
    sha = sha256_file(out)
    entries = {e["file"]: e for e in manifest.get("entries", [])}
    rel = out.relative_to(sd).as_posix()
    entries[rel] = {"file": rel, "kind": "archive", "sha256": sha, "size": out.stat().st_size, "status": "-",
                    "source": {"files": len(included)}, "at": datetime.now().isoformat(timespec="seconds")}
    manifest["entries"] = sorted(entries.values(), key=lambda e: e["file"])
    _write_manifest(sd, manifest)
    return {"zip": rel, "files": len(included), "not_included": changed, "sha256": sha}
