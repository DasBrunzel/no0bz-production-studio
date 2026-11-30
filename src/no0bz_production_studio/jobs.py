"""Ein Job gleichzeitig, kein automatisches Wiederholen, keine Warteschlange ohne Benutzer."""
import threading
import time
import uuid

from .errors import StudioError


class JobManager:
    def __init__(self, run, progress_factory=None):
        """run(request, on_progress, on_result) -> list[dict];
        progress_factory(on_event) -> Objekt mit start()/stop() (Live-Fortschritt, optional)."""
        self._run, self._lock, self._pf = run, threading.Lock(), progress_factory
        self.current: dict | None = None

    def busy(self) -> bool:
        return bool(self.current and self.current["state"] == "running")

    def start(self, request, summary: dict) -> dict:
        with self._lock:
            if self.busy():
                raise StudioError("Es laeuft bereits ein Auftrag. Bitte warten, bis er fertig ist.")
            job = {"id": uuid.uuid4().hex[:8], "state": "running", "started": time.time(), "elapsed": 0,
                   "summary": summary, "results": [], "error": None, "phase": "queued", "step": 0, "max_steps": 0,
                   "eta_s": None, "index": 1, "preview": None, "preview_v": 0, "preview_mime": "image/jpeg",
                   "_t_step0": None}
            self.current = job
        threading.Thread(target=self._worker, args=(job, request), daemon=True).start()
        return job

    def _event(self, job, ev):
        t = ev.get("type")
        if t == "progress":
            now = time.time()
            if ev["value"] <= 1 or job["_t_step0"] is None:
                job["_t_step0"] = now
            job.update(phase="sampling", step=ev["value"], max_steps=ev["max"])
            if ev["value"] > 1:
                job["eta_s"] = round((now - job["_t_step0"]) / (ev["value"] - 1) * (ev["max"] - ev["value"]))
            elif ev["value"] >= ev["max"]:
                job["eta_s"] = 0
        elif t == "phase":
            ph = ev["phase"]
            job["phase"] = ph
            if ph == "loading":
                job["step"], job["max_steps"], job["eta_s"], job["_t_step0"] = 0, 0, None, None
        elif t == "preview":
            job["preview"], job["preview_mime"] = ev["data"], ev.get("mime", "image/jpeg")
            job["preview_v"] += 1

    def _worker(self, job, request):
        def prog(sec):
            job["elapsed"] = round(sec)

        def res(r):
            job["results"].append(r)
            job["index"] = min(len(job["results"]) + 1, job["summary"].get("count", 1))
            job["preview"], job["step"], job["eta_s"] = None, 0, None
        listener = None
        try:
            if self._pf:
                try:
                    listener = self._pf(lambda ev: self._event(job, ev))
                    listener.start()
                except Exception:
                    listener = None
            self._run(request, prog, res)
            job["state"], job["phase"] = "done", "idle"
        except Exception as e:  # Fehler dem Benutzer zeigen, nicht wiederholen
            job["state"], job["error"], job["phase"] = "error", str(e), "idle"
        finally:
            if listener:
                listener.stop()
        job["elapsed"] = round(time.time() - job["started"])
