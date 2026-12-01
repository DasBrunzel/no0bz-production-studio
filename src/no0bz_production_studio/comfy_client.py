"""Schlanker Client fuer die offizielle ComfyUI-HTTP-API (nur Standardbibliothek)."""
import json
import mimetypes
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from .errors import ComfyConnectionError, ComfyError


def _default_http(method, url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
        raise ComfyConnectionError(
            f"ComfyUI ist unter {url.split('/', 3)[0]}//{url.split('/', 3)[2]} nicht erreichbar ({e}). "
            "Bitte ComfyUI starten (scripts/linux/start_comfyui.sh) und die Adresse in config/local.toml pruefen."
        ) from e


class ComfyClient:
    def __init__(self, base_url="http://127.0.0.1:8188", http=_default_http, sleep=time.sleep):
        self.base = base_url.rstrip("/")
        self.client_id = uuid.uuid4().hex  # fuer Fortschrittsmeldungen (/ws)
        self.last_prompt_id = None
        self._http = http
        self._sleep = sleep

    def _json(self, method, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        headers = {"Content-Type": "application/json"} if data else {}
        status, body = self._http(method, self.base + path, data, headers)
        try:
            parsed = json.loads(body) if body else {}
        except ValueError:
            parsed = {"raw": body[:300].decode("utf-8", "replace")}
        return status, parsed

    def status(self) -> dict:
        """System-/GPU-Status (/system_stats)."""
        code, d = self._json("GET", "/system_stats")
        if code != 200:
            raise ComfyError(f"ComfyUI antwortete mit Status {code} auf /system_stats.")
        return d

    def object_info(self) -> dict:
        code, d = self._json("GET", "/object_info")
        if code != 200:
            raise ComfyError(f"/object_info nicht lesbar (Status {code}).")
        return d

    def available_nodes(self) -> set[str]:
        code, d = self._json("GET", "/object_info")
        if code != 200:
            raise ComfyError(f"/object_info nicht lesbar (Status {code}).")
        return set(d)

    def upload_image(self, path: str) -> str:
        p = Path(path)
        if not p.is_file():
            raise ComfyError(f"Referenzbild nicht gefunden: {p}")
        b = uuid.uuid4().hex
        body = (f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{p.name}"\r\n'
                f"Content-Type: {mimetypes.guess_type(p.name)[0] or 'image/png'}\r\n\r\n").encode()
        body += p.read_bytes()
        body += f'\r\n--{b}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{b}--\r\n'.encode()
        code, body_r = self._http("POST", self.base + "/upload/image", body,
                                  {"Content-Type": f"multipart/form-data; boundary={b}"})
        if code != 200:
            raise ComfyError(f"Upload von {p.name} fehlgeschlagen (Status {code}).")
        return json.loads(body_r)["name"]

    def interrupt(self) -> None:
        """Bricht die gerade laufende Ausfuehrung in ComfyUI ab."""
        self._json("POST", "/interrupt", {"prompt_id": self.last_prompt_id} if self.last_prompt_id else {})

    def free_memory(self) -> None:
        """Bittet ComfyUI, geladene Modelle und Zwischenspeicher freizugeben (gegen Speicherfehler nach Modellwechseln auf 8 GB)."""
        self._json("POST", "/free", {"unload_models": True, "free_memory": True})

    def queue(self, workflow: dict) -> str:
        code, d = self._json("POST", "/prompt", {"prompt": workflow, "client_id": self.client_id})
        if code != 200:
            raise ComfyError("ComfyUI hat den Workflow abgelehnt: " + self._explain(d))
        self.last_prompt_id = d["prompt_id"]
        return d["prompt_id"]

    @staticmethod
    def _explain(d: dict) -> str:
        msgs = []
        for nid, ne in (d.get("node_errors") or {}).items():
            for e in ne.get("errors", []):
                msgs.append(f"Node {nid} ({ne.get('class_type', '?')}): {e.get('message')} {e.get('details', '')}".strip())
        err = d.get("error", {})
        return "; ".join(msgs) or err.get("message") or str(d)[:300]

    def wait(self, prompt_id: str, timeout: float = 1800, poll: float = 2.0, on_progress=None) -> list[dict]:
        """Wartet auf das Ergebnis, gibt die Bildliste zurueck. Kein automatisches Wiederholen."""
        start = time.time()
        while time.time() - start < timeout:
            code, h = self._json("GET", f"/history/{prompt_id}")
            if code == 200 and prompt_id in h:
                st = h[prompt_id].get("status", {})
                if st.get("status_str") != "success":
                    raise ComfyError("Ausfuehrung fehlgeschlagen: " + json.dumps(st)[:1500])
                return [im for node in h[prompt_id]["outputs"].values() for im in node.get("images", [])]
            if on_progress:
                on_progress(time.time() - start)
            self._sleep(poll)
        raise ComfyError(f"Zeitueberschreitung nach {int(timeout)} s. Der Auftrag laeuft evtl. noch in ComfyUI.")

    def fetch_image(self, image: dict) -> bytes:
        q = urllib.parse.urlencode({k: image.get(k, "") for k in ("filename", "subfolder", "type")})
        code, data = self._http("GET", f"{self.base}/view?{q}")
        if code != 200:
            raise ComfyError(f"Bild {image.get('filename')} nicht abrufbar (Status {code}).")
        return data
