"""Live-Fortschritt und Vorschaubild aus der ComfyUI-WebSocket-Schnittstelle (/ws)."""
import json
import threading
import time


class ProgressListener:
    """Verbindet sich mit ComfyUI /ws und meldet Fortschritt an `on_event(dict)`.

    Ereignisse: {"type": "progress", "value", "max"}, {"type": "phase", "phase"}, {"type": "preview", "data": bytes}.
    Faellt still aus, wenn `websockets` fehlt oder die Verbindung nicht klappt (der Auftrag laeuft trotzdem).
    """

    def __init__(self, base_url: str, client_id: str, on_event):
        self.url = base_url.replace("http://", "ws://").replace("https://", "wss://").rstrip("/") + f"/ws?clientId={client_id}"
        self.on_event = on_event
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)

    def _run(self):
        try:
            from websockets.sync.client import connect
        except ImportError:
            return
        try:
            with connect(self.url, open_timeout=5, max_size=64 * 1024 * 1024) as ws:
                while not self._stop.is_set():
                    try:
                        msg = ws.recv(timeout=0.5)
                    except TimeoutError:
                        continue
                    self._handle(msg)
        except Exception:
            return

    def _handle(self, msg):
        if isinstance(msg, bytes):
            if len(msg) > 8 and int.from_bytes(msg[:4], "big") == 1:  # PREVIEW_IMAGE: Typ, Format(1=JPEG,2=PNG), Daten
                self.on_event({"type": "preview", "data": msg[8:], "mime": "image/png" if int.from_bytes(msg[4:8], "big") == 2 else "image/jpeg"})
            return
        try:
            d = json.loads(msg)
        except ValueError:
            return
        t, data = d.get("type"), d.get("data", {})
        if t == "progress":
            self.on_event({"type": "progress", "value": data.get("value", 0), "max": data.get("max", 0), "node": data.get("node")})
        elif t == "execution_start":
            self.on_event({"type": "phase", "phase": "loading"})
        elif t == "executing":
            self.on_event({"type": "phase", "phase": "saving" if data.get("node") is None else "loading", "node": data.get("node")})
        elif t in ("execution_error", "execution_interrupted"):
            self.on_event({"type": "phase", "phase": "idle"})
