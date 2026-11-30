"""Ein Job gleichzeitig, kein automatisches Wiederholen, keine Warteschlange ohne Benutzer."""
import threading
import time
import uuid

from .errors import StudioError


class JobManager:
    def __init__(self, run):
        """run(request, on_progress, on_result) -> list[dict]"""
        self._run, self._lock = run, threading.Lock()
        self.current: dict | None = None

    def busy(self) -> bool:
        return bool(self.current and self.current["state"] == "running")

    def start(self, request, summary: dict) -> dict:
        with self._lock:
            if self.busy():
                raise StudioError("Es laeuft bereits ein Auftrag. Bitte warten, bis er fertig ist.")
            job = {"id": uuid.uuid4().hex[:8], "state": "running", "started": time.time(), "elapsed": 0,
                   "summary": summary, "results": [], "error": None}
            self.current = job
        threading.Thread(target=self._worker, args=(job, request), daemon=True).start()
        return job

    def _worker(self, job, request):
        def prog(sec):
            job["elapsed"] = round(sec)
        try:
            self._run(request, prog, lambda r: job["results"].append(r))
            job["state"] = "done"
        except Exception as e:  # Fehler dem Benutzer zeigen, nicht wiederholen
            job["state"], job["error"] = "error", str(e)
        job["elapsed"] = round(time.time() - job["started"])
