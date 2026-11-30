"""Modul-Register: das Studio besteht aus Modulen (Reference, spaeter Character, Video).

Ein Modul ist eine Datei `modules/<name>.py` mit
- `MODULE`: Beschreibung (id, title, description, status, order, pages=[{id, title, icon}])
- `policy`: Inhaltsrichtlinie `{"content": "mixed" | "adult" | "sfw_only"}` (siehe `content_policy.py`). `sfw_only` = Erwachsenen-Inhalt dauerhaft
  gesperrt, nur Workflows mit `youth_safe: true` im Manifest, nur erfundene Figuren; Auftraege tragen das Modul im Feld `module`.
- optional `register(app, ctx)`: haengt eigene API-Routen ein (Praefix `/api/<id>/`), `ctx` enthaelt Einstellungen und Stores.
Die Oberflaeche baut Navigation und Seiten aus `GET /api/modules`; ein Modul mit `status: "coming"` zeigt nur einen Platzhalter.
Module koennen in `config/local.toml` unter `[modules] disabled = ["id"]` abgeschaltet werden.
"""
import importlib
import pkgutil

from ..content_policy import CONTENT_POLICIES

REQUIRED = ("id", "title", "status")
STATUSES = ("active", "coming")


def discover(disabled=()) -> list[dict]:
    """Findet alle Module im Paket, prueft die Beschreibung und liefert sie nach `order` sortiert."""
    out = []
    for info in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{info.name}")
        d = getattr(mod, "MODULE", None)
        if not isinstance(d, dict) or any(k not in d for k in REQUIRED) or d["status"] not in STATUSES:
            continue  # kaputte Beschreibung: Modul ueberspringen statt das Studio zu blockieren
        policy = d.get("policy") or {"content": "mixed"}
        if policy.get("content") not in CONTENT_POLICIES:
            continue  # unbekannte Inhaltsrichtlinie: Modul nicht laden (lieber fehlt es, als dass es ungeschuetzt laeuft)
        d = {**d, "policy": policy}
        d = {**d, "pages": list(d.get("pages", [])), "order": d.get("order", 100), "enabled": d["id"] not in set(disabled)}
        d["_register"] = getattr(mod, "register", None)
        out.append(d)
    return sorted(out, key=lambda m: (m["order"], m["id"]))


def register_all(app, ctx, modules: list[dict]) -> None:
    for m in modules:
        if m["enabled"] and m["status"] == "active" and callable(m.get("_register")):
            m["_register"](app, ctx)


def public(modules: list[dict]) -> list[dict]:
    return [{k: v for k, v in m.items() if not k.startswith("_")} for m in modules]
