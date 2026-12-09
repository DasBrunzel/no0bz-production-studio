"""Modul Text zu Bild: freier T2I-Generator mit Modell- und LoRA-Wahl (ohne Referenzen)."""
MODULE = {
    "id": "t2i", "title": "Text zu Bild", "status": "active", "order": 32, "version": "1.0",
    "policy": {"content": "mixed"},
    "default_format": "16:9", "default_engine": "flux2_9b",
    "description": "Ein Bild aus einer Beschreibung erzeugen: Modell wählen, optional bis zu drei passende LoRAs.",
    "pages": [{"id": "text-zu-bild", "title": "Text zu Bild", "icon": "create"}],
}
