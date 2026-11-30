# Inhaltsregeln (NSFW, Altersmodi, Herkunft)

Umsetzung: `src/no0bz_production_studio/content_policy.py` (eine Stelle), Karten-Felder in `cards.py`, Modul-Richtlinien in `modules/`.
Entscheidungen des Benutzers vom 2026-11-30: `docs/IDEEN_SAMMLUNG.md` (Hinweise Phase 3, Idee 1b, Idee 1c).

## Zwei getrennte Modi, der Alter bestimmt den Modus
| | Erwachsenen-Modus | Kinder-/Jugend-Modus |
|---|---|---|
| Alter der Karte | ab 18 (ohne Angabe: wie Erwachsene) | unter 18, Woerter wie Kind/Jugendlicher/Teenager |
| NSFW | moeglich | **dauerhaft aus, kein Schalter** (auch bei `nsfw_real_photos = true`) |
| Herkunft | erfundene Figur oder Foto einer realen Person | **nur erfundene Figur** (wird automatisch gesetzt; `real_photo` wird abgelehnt) |
| Workflows | alle | nur mit `"youth_safe": true` im Manifest (aktuell **kein** Workflow freigegeben) |

Es gibt keinen fliessenden Uebergang von Kind zu Erwachsen mit NSFW, und keinen Geheimmodus.

## Regeln im Erzeugungsauftrag (`content_policy.check_request`)
1. Sobald eine Personen-Referenz (Rolle `character`) eine Kinder-/Jugend-Karte ist **oder** das Modul die Richtlinie `sfw_only` hat:
   Haken `nsfw` oder Woerter der NSFW-Liste im Szenentext -> abgelehnt; Referenz ohne `origin = fictional` -> abgelehnt;
   in `sfw_only`-Modulen zusaetzlich nur `youth_safe`-Workflows und keine Foto-Referenzen.
2. Erwachsenen-Modus: NSFW mit Foto-Referenz einer realen Person nur, wenn `[content] nsfw_real_photos = true` in `config/local.toml`
   (Standard **aus**, in der Oberflaeche nicht umschaltbar). Erfundene Figuren und Orte sind nie betroffen.
3. Im Modul mit Richtlinie `adult`: NSFW nur, wenn jede Personen-Karte ein Alter ab 18 hat.
4. Ohne Angabe gilt die Herkunft vorsichtshalber als `real_photo`; "Als Referenz ablegen" vererbt sie vom Quellbild.

## Grenzen
- Die Wortliste (`NSFW_WORDS`) ist ein einfaches Netz, keine Bilderkennung; sie ersetzt keine Pruefung des Ergebnisses.
- Nur Karten mit Altersangabe bestimmen den Altersmodus; ohne Angabe gilt "unspecified" wie Erwachsener, aber NSFW im `adult`-Modul braucht ein Alter.
- Nicht gebaut (Entscheidung): Live-Verifikation des Eigentuemer-Profils (erst vor einem Release).
