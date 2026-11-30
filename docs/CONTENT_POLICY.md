# Inhaltsregeln (NSFW, Altersmodi, Herkunft)

Umsetzung: `src/no0bz_production_studio/content_policy.py` (eine Stelle), Karten-Felder in `cards.py`, Modul-Richtlinien in `modules/`.
Entscheidungen des Benutzers vom 2026-11-30: `docs/IDEEN_SAMMLUNG.md` (Hinweise Phase 3, Idee 1b, Idee 1c).
Stand der Haertung: 2026-11-30, nach Rueckmeldung der Frontend-Sitzung (Luecken beim Schutz Minderjaehriger).

## Grundsatz
Sexuelle Inhalte mit Minderjaehrigen sind **nie** moeglich. Erwachsenen-Inhalt gibt es nur lokal und nur fuer ausdruecklich erwachsene,
erfundene Figuren (oder, nur mit bewusstem Schalter in `config/local.toml`, mit Foto-Referenzen realer Erwachsener).
Wortlisten sind nur ein Netz, keine Erkennung; deshalb haengen die Sperren zusaetzlich an Karten-Angaben und an freigegebenen Workflows.

## Regeln (`content_policy.check_request`, gilt fuer Erzeugen UND Gesichts-Korrektur)
1. **Sexuelle Begriffe zusammen mit Hinweisen auf Kinder/Jugendliche** im Text (Kind, Jugend, Teen, child, schoolgirl, loli, minor, Maedchen, ...):
   immer gesperrt, in jedem Modul, ohne Ausnahme, auch mit `nsfw_real_photos = true`.
2. **Kinder-/Jugend-Karten** (Alter unter 18 oder Woerter wie Kind/Jugendlicher/Teenager) und Module mit Richtlinie `sfw_only`:
   - Erwachsenen-Inhalt (Haken oder Wortliste) -> gesperrt, kein Schalter.
   - Herkunft muss **ausdruecklich** `fictional` gesetzt sein (kein Automatismus); `real_photo` wird beim Speichern abgelehnt, nicht gesetzte Herkunft sperrt den Auftrag.
   - Nur Workflows mit `"youth_safe": true` im Manifest. **Aktuell ist kein Workflow freigegeben**, d. h. mit Kinder-/Jugend-Karten wird derzeit nichts erzeugt.
   - Gesichts-Korrektur fuer solche Karten ist gesperrt.
3. **Erwachsenen-Inhalt** (Haken `nsfw` oder Wortliste) nur, wenn **alle** Personen-Referenzen eine Karte mit eingetragenem Alter **ab 18** haben
   und mindestens eine Personen-Referenz vorhanden ist. Ohne Alter, ohne Personen-Referenz (reiner Text) oder mit Ort/Objekt allein: gesperrt.
4. **Foto-Referenzen realer Personen** zusaetzlich nur mit `[content] nsfw_real_photos = true` (Standard **aus**, nur in `config/local.toml`).
   Ohne Herkunftsangabe gilt eine Karte vorsichtshalber als `real_photo`; "Als Referenz ablegen" vererbt die Herkunft vom Quellbild.
5. Das Modul eines Auftrags (`module`) bestimmt die Richtlinie; nicht verfuegbare/unbekannte Module werden abgelehnt.

## Offene Grenzen (ehrlich)
- Ob eine **Figur im Bild** kindlich wirkt, wird nicht erkannt. Gesperrt wird ueber Karten-Alter, Herkunft, Wortlisten und Workflow-Freigabe.
- Die Herkunft `fictional` beruht auf der Angabe des Benutzers; echte Kinderfotos als "erfunden" einzutragen ist verboten und nicht technisch pruefbar.
- Die Wortliste kennt nicht jede Umschreibung oder Sprache.
- Ein Workflow wird erst `youth_safe`, wenn er bewusst geprueft und im Manifest freigegeben wird (Editor noch nicht gebaut).
- Nicht gebaut (Entscheidung): Live-Verifikation des Eigentuemer-Profils (erst vor einem Release). Der Schalter `nsfw_real_photos` bleibt eine
  Entscheidung des Benutzers; die Frontend-Sitzung empfiehlt, ihn zu entfernen.
