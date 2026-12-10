"""Modul Requisiten: Gegenstaende erzeugen (ohne Personen) und als Referenz ablegen."""
MODULE = {
    "id": "props", "title": "Requisiten", "status": "active", "order": 30, "version": "1.0",
    "policy": {"content": "mixed"}, "no_persons": True,
    "prompt_template": ("A single {scene}, isolated object centered on a plain neutral light-grey background, even soft lighting, "
                        "sharp focus, product photo, no people, no hands, minimalist plain design with smooth unprinted blank surfaces."),
    # mit aktiver Stil-LoRA: ohne Foto-Begriffe, sonst wirkt der Stil nicht (docs/knowledge/modelltests.md, 2026-12-10)
    "style_prompt_template": ("A single {scene}, stylized illustration, isolated object centered on a plain light-grey background, "
                              "no people, no hands, minimalist plain design with smooth unprinted blank surfaces."),
    "default_format": "1:1", "default_engine": "flux2_9b", "category": "Requisit",
    "description": "Einen Gegenstand beschreiben, Bilder erzeugen, das beste als Requisit in die Kartei legen.",
    "pages": [{"id": "requisit-erzeugen", "title": "Requisit", "icon": "prop"}],
}
