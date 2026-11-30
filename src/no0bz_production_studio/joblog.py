"""Auftragsprotokoll (SQLite im Datenordner, lokal) fuer die Statistiken der Startseite."""
import sqlite3
import threading
import time
from pathlib import Path


class JobLog:
    def __init__(self, file: Path):
        self.file = Path(file)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT, ts REAL, state TEXT, workflow TEXT, engine TEXT, project TEXT, module TEXT,
                elapsed REAL, n_results INTEGER, test INTEGER, cards TEXT)""")

    def _conn(self):
        return sqlite3.connect(self.file, timeout=5)

    def add(self, entry: dict) -> None:
        """entry: Verlaufseintrag des JobManagers (id, state, summary, elapsed, n_results)."""
        s = entry.get("summary") or {}
        items = s.get("items")
        with self._lock, self._conn() as c:
            if items and entry.get("item_log"):  # Testauftrag: pro Modell eine Zeile, damit Statistiken stimmen
                for it in entry["item_log"]:
                    c.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                        entry["id"], time.time(), it["state"], it["workflow"], it.get("engine", ""), s.get("project", ""),
                        s.get("module", ""), it.get("elapsed", 0), it.get("n_results", 0), 1, ",".join(s.get("cards", []))))
            else:
                c.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                    entry["id"], time.time(), entry["state"], s.get("workflow", ""), s.get("engine", ""), s.get("project", ""),
                    s.get("module", ""), entry.get("elapsed", 0), entry.get("n_results", 0), 0, ",".join(s.get("cards", []))))

    def stats(self) -> dict:
        with self._lock, self._conn() as c:
            total = c.execute("SELECT COUNT(*), COALESCE(SUM(n_results),0) FROM jobs").fetchone()
            ok = c.execute("SELECT workflow, COUNT(*) n, SUM(elapsed) e, SUM(n_results) r FROM jobs WHERE state='done' AND n_results>0 AND workflow!='' GROUP BY workflow").fetchall()
            cards: dict[str, int] = {}
            for (cs,) in c.execute("SELECT cards FROM jobs WHERE cards!=''"):
                for k in cs.split(","):
                    cards[k] = cards.get(k, 0) + 1
        per = [{"workflow": w, "jobs": n, "images": r, "avg_s_per_image": round(e / r, 1) if r else None} for w, n, e, r in ok]
        most = max(per, key=lambda x: x["jobs"], default=None)
        fast = min((x for x in per if x["avg_s_per_image"] is not None), key=lambda x: x["avg_s_per_image"], default=None)
        n_img = sum(x["images"] for x in per)
        secs = sum(e for _, _, e, _ in ok)
        top_card = max(cards.items(), key=lambda kv: kv[1], default=None)
        return {"jobs": total[0], "images": total[1], "most_used": most, "fastest": fast,
                "avg_s_per_image": round(secs / n_img, 1) if n_img else None,
                "top_card": {"key": top_card[0], "count": top_card[1]} if top_card else None, "per_workflow": per}
