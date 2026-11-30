"""Modul System: Einstellungen und ComfyUI-Steuerung (immer aktiv, gehoert keinem fachlichen Modul)."""
MODULE = {
    "id": "system", "title": "System", "status": "active", "order": 90, "version": "1.0", "policy": {"content": "mixed"},
    "description": "Einstellungen, ComfyUI, Modelle und Aufraeumen.",
    "pages": [
        {"id": "einstellungen", "title": "Einstellungen", "icon": "settings"},
        {"id": "system", "title": "System", "icon": "system"},
    ],
}
