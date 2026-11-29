#!/usr/bin/env python3
"""Fuehrt einen ComfyUI-Workflow (API-Format) aus und speichert die Ausgabe.

Platzhalter im Workflow: {{REF1}}, {{REF2}}, ... werden durch hochgeladene Bilder ersetzt,
{{PROMPT}}, {{SEED}}, {{WIDTH}}, {{HEIGHT}} durch Werte. Nur Standardbibliothek.
Aufruf: run_comfy_workflow.py WORKFLOW.json OUTDIR --ref a.png --ref b.png --prompt "..."
Server: --server http://127.0.0.1:8188 (oder COMFYUI_URL).
"""
import argparse, json, mimetypes, os, sys, time, urllib.parse, urllib.request, uuid
from pathlib import Path


def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def upload(server, path):
    b = uuid.uuid4().hex
    name = Path(path).name
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
            f"Content-Type: {mimetypes.guess_type(name)[0] or 'image/png'}\r\n\r\n").encode()
    body += Path(path).read_bytes() + f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{b}--\r\n".encode()
    r = json.loads(http(f"{server}/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={b}"}))
    return r["name"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow"); ap.add_argument("outdir")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--prompt", default="")
    ap.add_argument("--var", action="append", default=[], help="Platzhalter KEY=WERT, ersetzt {{KEY}}")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--width", type=int, default=1024); ap.add_argument("--height", type=int, default=1024)
    ap.add_argument("--server", default=os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188"))
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args()

    text = Path(a.workflow).read_text(encoding="utf-8")
    subs = {"{{PROMPT}}": json.dumps(a.prompt)[1:-1], "{{SEED}}": str(a.seed),
            "{{WIDTH}}": str(a.width), "{{HEIGHT}}": str(a.height)}
    for kv in a.var:
        k, _, v = kv.partition("=")
        subs["{{%s}}" % k] = json.dumps(v)[1:-1]
    for i, ref in enumerate(a.ref, 1):
        subs[f"{{{{REF{i}}}}}"] = upload(a.server, ref)
    for k, v in subs.items():
        text = text.replace(k, v)
    if "{{" in text:
        sys.exit("Unersetzte Platzhalter im Workflow (fehlende --ref?)")
    wf = json.loads(text)
    t0 = time.time()
    try:
        r = json.loads(http(f"{a.server}/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"}))
    except urllib.error.HTTPError as e:
        sys.exit(f"Workflow abgelehnt: {e.read().decode()[:2000]}")
    pid = r["prompt_id"]
    while time.time() - t0 < a.timeout:
        h = json.loads(http(f"{a.server}/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            if st["status_str"] != "success":
                sys.exit(f"FEHLER: {json.dumps(st)[:3000]}")
            out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
            for node in h[pid]["outputs"].values():
                for im in node.get("images", []):
                    q = urllib.parse.urlencode({k: im[k] for k in ("filename", "subfolder", "type")})
                    dst = out / im["filename"]; dst.write_bytes(http(f"{a.server}/view?{q}"))
                    print(f"OK {dst} ({time.time()-t0:.1f}s)")
            return
        time.sleep(2)
    sys.exit("Timeout")


if __name__ == "__main__":
    main()
