"""Modul Character Youth: Kinder-/Jugend-Charaktere (SFW), getrennt vom Erwachsenen-Modul. Siehe docs/IDEEN_SAMMLUNG.md Idee 1c.

Technische Trennung: Richtlinie `sfw_only` (kein NSFW, kein Schalter), nur `youth_safe`-Workflows, nur erfundene Figuren.
"""
MODULE = {
    "id": "character_youth", "title": "Character (Kinder/Jugend)", "status": "active", "generates": False, "nav_hidden": True,  # erscheint im Menue unter "Charakter"
    "order": 21, "version": "0",
    "policy": {"content": "sfw_only", "age_range": [0, 17]},
    "description": "Kinder- und Jugend-Charaktere (erfundene Figuren, Illustrationsstil) fuer Familiengeschichten, Maerchen und Animation. NSFW dauerhaft aus, kein Schalter.",
    "pages": [],
}
