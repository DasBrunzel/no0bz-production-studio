# Produktionsprojekte anbinden (Phase 5)

Kurzanleitung und Regeln. Entwurf und Begründungen: `docs/PHASE5_ENTWURF.md`. Code: `src/no0bz_production_studio/production.py`.

## Ablauf
1. **Eintragen** (Einstellungen, Produktion): Kurzname, Anzeigename, Ordner des Produktionsprojekts. Es wird nur ein Eintrag gespeichert (`config/production_projects.json`, lokal, nicht versioniert).
2. **Verbinden:** nach ausdrücklicher Bestätigung legt das Studio `<Projektordner>/reference_studio/` mit `references/`, `scenes/`, `generations/`, `approved/`, `exports/` und `manifest.json` an. Sonst wird im Projekt nichts verändert.
3. **Bereitstellen** (Galerie, Knopf „Bereitstellen“ oder bei markierten Bildern): Vorschau (Trockenlauf, schreibt nichts), dann „Jetzt kopieren“. Nur **freigegebene** Bilder werden kopiert.
4. **Archiv** (Einstellungen, Produktion, „Archiv erstellen“): ZIP aller bereitgestellten Bilder mit Begleitdaten, Szenenbeschreibung und `liste.md` nach `exports/`. Referenzbilder sind nicht im ZIP (sie liegen unter `references/`).

## Regeln (im Code erzwungen und getestet)
- Das Studio schreibt nur unter `<root>/reference_studio/`. Der Projektordner darf kein Studio-Ordner, kein Elternordner davon, kein Benutzerordner und keine Laufwerkswurzel sein; ein Link als Studio-Unterordner wird abgelehnt.
- **Nur kopieren:** nie löschen, nie überschreiben, nie zurückholen. Jede Datei wird mit SHA-256 geprüft (nach dem Kopieren erneut).
- Gleicher Name und gleicher Inhalt: übersprungen („schon vorhanden“). Gleicher Name, anderer Inhalt: Konflikt, die neue Datei bekommt einen Zähler (`_2`), die vorhandene bleibt unverändert.
- Kopiert wird nur, wenn der Stand der Vorschau entspricht (Kennung). Ändert sich etwas dazwischen, muss die Vorschau neu erstellt werden; taucht ein Ziel erst kurz vor dem Schreiben auf, wird es nicht überschrieben.
- Begleitdaten enthalten **keine lokalen Pfade** (Referenzen nur mit Rolle, Name, Hash und Dateiname). Auf Wunsch ohne Begleitdaten, Szenen und Freigabe-Notiz.
- Referenzen werden nur für bereitgestellte Bilder mitkopiert. **Fotos realer Personen** (Herkunft nicht „erfunden“ oder unbekannt) nur, wenn du das Häkchen setzt.
- Ungeprüfte oder abgelehnte Bilder werden nicht bereitgestellt (`generations/` bleibt leer).
- Wird ein bereitgestelltes Bild im Studio später abgelehnt oder gelöscht, bleibt die Kopie im Projekt. Galerie und Ergebnis-Dialog warnen („nicht mehr freigegeben“); du entscheidest von Hand.
- Auslöser ist immer ein Klick. Es gibt keine Automatik.

## Zuordnung zu beiden Speicherorten
- Im **Projekt:** `manifest.json` (Datei, Art, SHA-256, Größe, Status, Quelle im Studio: Projekt, Datum, Name, Pfad relativ, Zeitpunkt).
- Im **Studio:** `.review.json` des Bildes, Feld `production` (Projekt, Zeitpunkt, Dateien mit Hash); in der Galerie das Etikett „in Produktion“.
- Struktur: `approved/<Format>/` mit `16x9`, `9x16` oder dem Verhältnis des Bildes (`3x4` …), sonst `sonstige`. Dateiname: `<Projekt>_<Datum>_<Name>_vNN`.

## Abweichungen vom Entwurf
- Die Registrierung liegt in `config/production_projects.json` statt in `config/local.toml`: Der Konfigurationseditor schreibt `local.toml` neu und kennt keine Tabellen-Arrays, Einträge gingen verloren.
- Szenenbeschreibung und Begleitdaten gehören zusammen (eine Option „Begleitdaten“).

## Grenzen / nicht geprüft
- Echter Lauf am 2026-12-06 mit dem lokalen Ordner `~/Produktion/static-halo-07` (3 freigegebene Bilder, 15 Dateien, Hashes geprüft); zuvor Wegwerf-Ordner in der Oberfläche (20 Tests). Windows-Pfade und SMB-/NAS-Ziele sind nicht getestet (Entscheidung F1: lokal).
- Videoclips (`.mp4` neben dem Vorschaubild) werden mitkopiert; im Browser geprüft am 2026-12-09 (Wegwerf-Projekt, Hash des Clips identisch). Der Dialog wählt kein Zielprojekt mehr vorab (geändert 2026-12-09, Auswahl „Bitte Projekt wählen …“, Vorschau gesperrt bis zur Wahl). Bei flachen Ergebnisordnern (`<Projekt>/<Name>.png`, ohne Datumsordner) entfällt das Datum im Dateinamen und in der Szenendatei (vorher stand der Ordnername doppelt; behoben 2026-12-09, `source.date` ist dann leer).
- Kein automatisches Aufräumen, kein Rückkanal, keine Zusammenführung mehrerer Rechner.
