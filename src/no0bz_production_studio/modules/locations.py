"""Modul Orte: leere Orte erzeugen (ohne Personen) und als Referenz ablegen."""
MODULE = {
    "id": "locations", "title": "Orte", "status": "active", "order": 31, "version": "1.0",
    "policy": {"content": "mixed"}, "no_persons": True,
    "prompt_template": "{scene}. Empty location with nobody in it, no people, no figures, wide establishing photograph, natural light, no text.",
    "default_format": "16:9", "default_engine": "flux2_9b", "category": "Ort",
    "description": "Einen Ort beschreiben, Bilder erzeugen, das beste als Ort in die Kartei legen.",
    "pages": [{"id": "ort-erzeugen", "title": "Ort", "icon": "location"}],
}
