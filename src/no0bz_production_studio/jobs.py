"""Auftraege: einer laeuft, weitere warten in einer vom Benutzer gefuellten Liste.

Regeln: keine automatischen Wiederholungen, keine automatisch erzeugten Auftraege, Obergrenze fuer die Liste,
Abbrechen und Entfernen jederzeit moeglich.
"""
import threading
import time
import uuid
from collections import deque

from .errors import ComfyConnectionError, StudioError

MAX_QUEUE = 20
HISTORY = 30
MAX_TEST_ITEMS = 24  # Testmodus: hoechstens so viele Modell-Laeufe in einem Sammelauftrag (je Modell bis ca. 5 Minuten)


class TestBatch:
    """Sammelauftrag des Testmodus: derselbe Prompt mit mehreren Modellen. Zaehlt in der Warteschlange als EIN Auftrag."""
    __test__ = False  # kein pytest-Testfall

    def __init__(self, items: list):
        self.items = list(items)   # GenerationRequest, je Modell einer
        self.kind = "test"
        self.log: list[dict] = []  # Ergebnis je Modell (wird vom Ausfuehrenden gefuellt)

    def sort(self):
        """Nach Modell sortieren, damit ComfyUI das Modell nicht pro Auftrag wechselt (stabil: Reihenfolge der Eingabe bleibt je Modell)."""
        self.items.sort(key=lambda r: (r.engine, r.workflow_id or ""))


class JobManager:
    def __init__(self, run, progress_factory=None, interrupt=None, max_queue: int = MAX_QUEUE, on_finish=None):
        """run(request, on_progress, on_result, cancelled) -> None;
        progress_factory(on_event) -> Objekt mit start()/stop() (Live-Fortschritt, optional);
        interrupt() bricht den laufenden ComfyUI-Auftrag ab (optional)."""
        self._run, self._lock, self._pf, self._interrupt = run, threading.Lock(), progress_factory, interrupt
        self._on_finish = on_finish
        self.max_queue = max_queue
        self.current: dict | None = None
        self.queue: deque = deque()
        self.history: list[dict] = []
        self.paused = False

    def busy(self) -> bool:
        return bool(self.current and self.current["state"] == "running")

    # --- Warteschlange ---
    def start(self, request, summary: dict) -> dict:
        """Neuer Auftrag: startet sofort, wenn nichts laeuft (und nicht pausiert), sonst Eintrag in die Liste."""
        with self._lock:
            entry = {"id": uuid.uuid4().hex[:8], "request": request, "summary": summary, "queued_at": time.time()}
            if self.busy() or self.paused or self.queue:
                if len(self.queue) >= self.max_queue:
                    raise StudioError(f"Die Warteschlange ist voll (hoechstens {self.max_queue} Auftraege).")
                self.queue.append(entry)
                return {"id": entry["id"], "state": "queued", "position": len(self.queue)}
            return self._launch(entry)

    def start_test(self, items: list, summary: dict) -> dict:
        """Testauftrag: wartet schon ein Testauftrag in der Liste, werden die Modell-Laeufe dort eingeordnet (nach Modell sortiert)."""
        with self._lock:
            for e in self.queue:
                if isinstance(e["request"], TestBatch):
                    b = e["request"]
                    if len(b.items) + len(items) > MAX_TEST_ITEMS:
                        raise StudioError(f"Ein Testauftrag fasst hoechstens {MAX_TEST_ITEMS} Modell-Laeufe.")
                    b.items += items
                    b.sort()
                    e["summary"] = {**e["summary"], "count": len(b.items), "items": [r.workflow_id for r in b.items],
                                    "scene": e["summary"]["scene"] + " | " + summary["scene"] if summary["scene"] not in e["summary"]["scene"] else e["summary"]["scene"],
                                    "merged": e["summary"].get("merged", 1) + 1,
                                    "cards": sorted(set(e["summary"].get("cards", [])) | set(summary.get("cards", [])))}
                    return {"id": e["id"], "state": "queued", "position": list(self.queue).index(e) + 1, "merged": True}
            batch = TestBatch(items)
            batch.sort()
            summary = {**summary, "count": len(batch.items), "items": [r.workflow_id for r in batch.items]}
            entry = {"id": uuid.uuid4().hex[:8], "request": batch, "summary": summary, "queued_at": time.time()}
            if self.busy() or self.paused or self.queue:
                if len(self.queue) >= self.max_queue:
                    raise StudioError(f"Die Warteschlange ist voll (hoechstens {self.max_queue} Auftraege).")
                self.queue.append(entry)
                return {"id": entry["id"], "state": "queued", "position": len(self.queue)}
            return self._launch(entry)

    def _launch(self, entry) -> dict:
        job = {"id": entry["id"], "state": "running", "started": time.time(), "elapsed": 0,
               "summary": entry["summary"], "results": [], "error": None, "phase": "queued", "step": 0,
               "max_steps": 0, "eta_s": None, "index": 1, "preview": None, "preview_v": 0,
               "preview_mime": "image/jpeg", "_t_step0": None, "cancel": False}
        self.current = job
        threading.Thread(target=self._worker, args=(job, entry["request"]), daemon=True).start()
        return job

    def _next(self):
        with self._lock:
            if self.busy() or self.paused or not self.queue:
                return
            self._launch(self.queue.popleft())

    def listing(self) -> dict:
        with self._lock:
            return {"paused": self.paused, "max": self.max_queue,
                    "queued": [{"id": e["id"], "position": i + 1, "summary": e["summary"]}
                               for i, e in enumerate(self.queue)],
                    "history": list(self.history)}

    def remove(self, job_id: str) -> bool:
        with self._lock:
            for e in list(self.queue):
                if e["id"] == job_id:
                    self.queue.remove(e)
                    return True
        return False

    def remove_many(self, ids) -> int:
        """Mehrere wartende Auftraege entfernen; unbekannte Nummern werden uebergangen. Der laufende Auftrag bleibt."""
        ids = set(ids)
        with self._lock:
            keep = [e for e in self.queue if e["id"] not in ids]
            n = len(self.queue) - len(keep)
            self.queue = deque(keep)
            return n

    def cancel_all(self) -> dict:
        """Alle wartenden Auftraege entfernen und den laufenden abbrechen."""
        removed = self.clear()
        return {"removed": removed, "cancelled": self.cancel()}

    def clear(self) -> int:
        with self._lock:
            n = len(self.queue)
            self.queue.clear()
            return n

    def move(self, job_id: str, position: int) -> bool:
        with self._lock:
            items = list(self.queue)
            for e in items:
                if e["id"] == job_id:
                    items.remove(e)
                    items.insert(max(0, min(position - 1, len(items))), e)
                    self.queue = deque(items)
                    return True
        return False

    def set_paused(self, paused: bool):
        self.paused = bool(paused)
        if not self.paused:
            self._next()

    def cancel(self, job_id: str | None = None) -> bool:
        """Bricht den laufenden Auftrag ab (bei mehreren Bildern auch die restlichen). Liste bleibt unveraendert."""
        j = self.current
        if not j or j["state"] != "running" or (job_id and job_id != j["id"]):
            return False
        j["cancel"] = True
        if self._interrupt:
            try:
                self._interrupt()
            except Exception:
                pass
        return True

    # --- Ausfuehrung ---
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
            self._run(request, prog, res, lambda: job["cancel"])
            job["state"], job["phase"] = ("cancelled" if job["cancel"] else "done"), "idle"
        except Exception as e:  # Fehler dem Benutzer zeigen, nicht wiederholen
            job["state"], job["phase"] = ("cancelled" if job["cancel"] else "error"), "idle"
            job["error"] = None if job["cancel"] else str(e)
            if isinstance(e, ComfyConnectionError) and self.queue:
                self.paused = True  # sonst scheitern alle wartenden Auftraege nacheinander
                job["error"] += " Die Warteschlange wurde pausiert; ComfyUI starten und fortsetzen."
        finally:
            if listener:
                listener.stop()
        job["elapsed"] = round(time.time() - job["started"])
        with self._lock:
            item_log = list(getattr(request, "log", []))
            entry = {"id": job["id"], "state": job["state"], "summary": job["summary"], "elapsed": job["elapsed"],
                     "error": job["error"], "n_results": len(job["results"]),
                     "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                     "result_paths": [r.get("path") for r in job["results"]]}
            if item_log:
                entry["item_log"] = item_log
            self.history.append(entry)
            del self.history[:-HISTORY]
        if self._on_finish:
            try:
                self._on_finish(entry)
            except Exception:
                pass  # Protokoll darf nie einen Auftrag stoeren
        self._next()
