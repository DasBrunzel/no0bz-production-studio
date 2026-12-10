"""Kommandozeile: python -m no0bz_production_studio.cli status | workflows | generate ..."""
import argparse
import sys

from .comfy_client import ComfyClient
from .config import ROOT, load_settings
from .engine import Engine, GenerationRequest
from .errors import StudioError
from .formats import RATIOS
from .results import ResultStore
from .roles import ROLES, Reference
from .workflows import WorkflowRegistry


def _parse_ref(s: str) -> Reference:
    # ROLLE:PFAD[:NAME]
    parts = s.split(":", 2)
    if len(parts) < 2:
        raise StudioError(f"--ref erwartet ROLLE:PFAD[:NAME], erhalten: {s}")
    return Reference(path=parts[1], role=parts[0], name=parts[2] if len(parts) > 2 else "")


def _copy_models(a, s) -> int:
    import time
    from pathlib import Path

    from .model_copy import CopyManager, scan
    target = Path(a.target).expanduser() if a.target else s.comfy_dir
    plan = scan(a.source, target)
    items = [i for i in plan["items"] if not a.folder or i["folder"] in a.folder]
    new = [i for i in items if i["status"] == "new"]
    print(f"Quelle: {plan['source']}"+chr(10)+f"Ziel:   {plan['target']}")
    for i in items:
        mark = {"new": "NEU   ", "exists": "da    ", "differs": "ANDERS"}[i["status"]]
        print(f"  {mark} {i['folder']}/{i['rel']}  {i['size'] / 2**20:,.0f} MB")
    gb = sum(i["size"] for i in new) / 2**30
    print(f"{len(new)} Datei(en) zu kopieren ({gb:.1f} GB); vorhandene Dateien werden nie ueberschrieben (Status ANDERS bleibt unveraendert).")
    if a.dry_run or not new:
        return 0
    if not a.yes and input("Jetzt kopieren? (ja/nein) ").strip().lower() not in ("j", "ja", "y", "yes"):
        print("Abgebrochen, nichts kopiert.")
        return 1
    cm = CopyManager()
    cm.start({**plan, "items": items}, [{"folder": i["folder"], "rel": i["rel"]} for i in new], verify=not a.no_verify)
    try:
        while cm.busy():
            st = cm.state
            print(f"{chr(13)}[{st['index']}/{st['files']}] {st['file'][:60]:60} {st['done'] / 2**30:6.1f}/{st['total'] / 2**30:.1f} GB "
                  f"{st['speed_mb_s']} MB/s{' (prueft)' if st['phase'] == 'verify' else ''}", end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        cm.cancel()
        while cm.busy():
            time.sleep(0.2)
    st = cm.state
    print()
    for f in st["failed"]:
        print(f"FEHLER {f['folder']}/{f['file']}: {f['error']}")
    print(f"{len(st['copied'])} Datei(en) kopiert{' und geprueft' if not a.no_verify else ''}; Status: {st['state']}")
    return 0 if st["state"] == "done" else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="no0bz_production_studio")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("workflows")
    sub.add_parser("set-password", help="Passwort fuer den Netzzugriff setzen (wird nur als Hash in config/auth.json gespeichert)")
    cm = sub.add_parser("copy-models", help="Modelle aus einer anderen ComfyUI-Installation in die eigene kopieren (echte Kopie, nichts wird ueberschrieben)")
    cm.add_argument("source", help="ComfyUI-Ordner (oder dessen models-Ordner) der Quelle, wird nur gelesen")
    cm.add_argument("--target", help="Ziel-ComfyUI-Ordner (Standard: comfy_dir aus config/local.toml)")
    cm.add_argument("--folder", action="append", default=[], help="nur diesen Modell-Ordner (z. B. loras), mehrfach moeglich")
    cm.add_argument("--dry-run", action="store_true", help="nur anzeigen, was kopiert wuerde")
    cm.add_argument("--yes", action="store_true", help="ohne Rueckfrage kopieren")
    cm.add_argument("--no-verify", action="store_true", help="Pruefsumme der Kopie nicht nachpruefen (schneller)")
    q = sub.add_parser("qc-face", help="Gesichtsaehnlichkeit Ergebnis vs. Referenzen (braucht requirements-qc.txt)")
    q.add_argument("generated")
    q.add_argument("--ref", action="append", required=True)
    q.add_argument("--any-face", action="store_true", help="bestes Gesicht aller Personen im Ergebnis (Mehrpersonen-Szenen)")
    qk = sub.add_parser("qc-check", help="Format, Schaerfe, Belichtung und Referenzvergleiche (Ort, Licht, Stil; Objekt/Kleidung nur Wert)")
    qk.add_argument("generated")
    qk.add_argument("--ref", action="append", default=[], help="ROLLE:PFAD[:NAME]")
    qk.add_argument("--format", dest="qc_format", help="z. B. 16:9 oder 9:16")
    g = sub.add_parser("generate")
    g.add_argument("scene")
    g.add_argument("--ref", action="append", default=[], help=f"ROLLE:PFAD[:NAME], Rollen: {', '.join(ROLES)}")
    g.add_argument("--format", default="16:9", choices=list(RATIOS))
    g.add_argument("--quality", default="standard")
    g.add_argument("--engine", default="qwen", choices=["qwen", "flux2", "flux2_9b", "h3image", "krea2", "krea2_raw", "krea2_anime", "sdxl", "qwen21", "seedvr2", "pose"])
    g.add_argument("--mode", default="generate")
    g.add_argument("--workflow")
    g.add_argument("--project", default="default")
    g.add_argument("--name", default="scene")
    g.add_argument("--seed", type=int)
    g.add_argument("--count", type=int, default=1)
    g.add_argument("--var", action="append", default=[], help="KEY=WERT")
    g.add_argument("--audio", help="Audio-Referenz (wav/mp3/flac/ogg/m4a) fuer Workflows mit _a (<Audio 1> im Prompt)")
    g.add_argument("--video", action="append", default=[], help="Video-Referenz (<Video n>, bis 3, mp4/mov/...), wird auf 24 fps und --video-secs aufbereitet")
    g.add_argument("--video-secs", type=float, default=12.0, help="Video-Referenzen auf diese Laenge kuerzen (Standard 12, hoechstens 15)")
    g.add_argument("--single-subject", action="store_true")
    g.add_argument("--raw-prompt", action="store_true")
    g.add_argument("--realism", action="store_true", help="Anti-Filter-Text anhaengen (natuerlicherer Foto-Look)")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "set-password":
            import getpass

            from .netsec import AuthStore
            pw = getpass.getpass("Neues Passwort (mind. 10 Zeichen): ")
            if pw != getpass.getpass("Wiederholen: "):
                raise StudioError("Die Eingaben stimmen nicht ueberein.")
            AuthStore().set_password(pw)
            print("Passwort gespeichert (config/auth.json). Bestehende Anmeldungen sind ungueltig.")
            return 0
        s = load_settings()
        if a.cmd == "copy-models":
            return _copy_models(a, s)
        client = ComfyClient(s.comfy_url)
        reg = WorkflowRegistry(s.workflows_dir)
        if a.cmd == "qc-check":
            from .qc.checks import quality_check
            from .classify import Classifier, models_ready
            refs = []
            for x in a.ref:
                role, _, rest = x.partition(":")
                path, _, name = rest.partition(":")
                refs.append({"role": role, "path": path, "name": name or None})
            r = quality_check(a.generated, refs, Classifier() if models_ready() else None, fmt=a.qc_format)
            print(f"QUALITY CHECK: {r['overall']}")
            for c in r["checks"]:
                extra = c.get("name") or ""
                vals = {k: c[k] for k in ("similarity", "distance", "value", "size") if k in c}
                print(f"  {c['area']:14} {c['status']:14} {extra} {vals} {c['hint']}")
            for sug in r["suggestions"]:
                print(f"VORSCHLAG: {sug}")
            return 0
        if a.cmd == "qc-face":
            from .qc.face import FaceEngine, verdict
            r = FaceEngine().compare(a.generated, a.ref, any_face=a.any_face)
            print(f"Gesichter im Ergebnis: {r['faces_in_generated']} (groesstes: {r['largest_face_px']} px, "
                  f"verglichen: {r['face_px']} px, Erkennungswert {r['face_det']})")
            if r.get("hint"):
                print(f"HINWEIS: {r['hint']}")
            for e in r["references"]:
                print(f"  {e['similarity']}  {verdict(e['similarity'])}  <- {e['reference']}")
            return 0
        if a.cmd == "workflows":
            for w in reg.specs:
                print(f"{w.id:24} {w.engine:6} {w.mode:9} refs={w.n_refs} tested={w.data['tested']}")
            return 0
        if a.cmd == "status":
            d = client.status()
            dev = d["devices"][0]
            print(f"ComfyUI {d['system']['comfyui_version']} | {dev['name']} | VRAM frei {dev['vram_free'] // 2**20} MiB")
            return 0
        req = GenerationRequest(
            scene=a.scene, refs=[_parse_ref(r) for r in a.ref], fmt=a.format, quality=a.quality,
            engine=a.engine, mode=a.mode, workflow_id=a.workflow, project=a.project, name=a.name,
            seed=a.seed, count=a.count, vars=dict(v.split("=", 1) for v in a.var), audio=a.audio, videos=a.video, video_secs=a.video_secs,
            single_subject=a.single_subject, raw_prompt=a.raw_prompt, realism=a.realism)
        for r in Engine(client, reg, ResultStore(s.data_dir), comfy_dir=s.comfy_dir, hash_cache=ROOT / ".cache" / "model_hashes.json").generate(req):
            print(f"OK {r['path']} (Seed {r['seed']}, {r['workflow']})")
            for w in r["warnings"]:
                print(f"HINWEIS: {w}")
        return 0
    except StudioError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
