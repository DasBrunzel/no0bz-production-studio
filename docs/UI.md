# Studio-Oberflaeche (Phase 3)

## Technik und Begruendung
- **FastAPI + Uvicorn**, Frontend als statische Dateien (`src/no0bz_studio/ui/static/`) ohne Build-Schritt: laeuft unter CachyOS und Windows 11 gleich, keine Node-Toolchain. Abhaengigkeiten: `requirements-ui.txt` (fastapi, uvicorn, pillow; httpx nur fuer Tests). Der Kern `no0bz_studio` bleibt abhaengigkeitsfrei.
- Start: `scripts/linux/start.sh` bzw. `scripts/windows/start.ps1` (Port aus `config/local.toml` `[ui] port`, Standard 8765). Bindet nur an `127.0.0.1`; zusaetzlich lehnt die App fremde `Host`-/`Origin`-Header ab (Schutz gegen DNS-Rebinding/CSRF aus dem Browser).
- Die UI startet/beendet ComfyUI nicht, sie nutzt nur dessen HTTP-API ueber den vorhandenen `ComfyClient`.

## Seiten
1. **Erzeugen:** Referenzen (Rolle, Name, Reihenfolge), Szene, Engine, Workflow (automatisch nach Referenzzahl oder manuell, inkl. Variablen wie `SEGMENT`), Format 16:9/9:16, Qualitaet, Anzahl (max. 4), Seed, Realismus, Prompt-Vorschau mit Filter-Wort-Warnungen und Leitfaden-Hinweisen.
2. **Galerie / Freigabe:** Raster mit Filtern (Status, Projekt, Engine); Detail mit Prompt, Referenzen, Warnungen, Gesichtsmetrik (Ampel nach `docs/QC_FACE.md`), Freigeben / Ablehnen / Zurueck auf ungeprueft mit Notiz.
3. **Referenzen:** Upload mehrerer Bilder in einen Ordner (Leerzeichen im Namen werden zu Bindestrichen: „Jessy Fraser“ -> `Jessy-Fraser`, Anzeige wieder mit Leerzeichen; nie ueberschreibend, nur png/jpg/webp bis 50 MB, Bildpruefung). Bibliothek der in `config/local.toml` (`[paths] reference_dirs`, `kade_dirs`) eingetragenen Ordner, nur lesend.
4. **System:** ComfyUI-Status, Workflow-Liste mit Pruefung fehlender Nodes.

5. **Kartei (Charakterkarten):** Jeder Unterordner eines Referenzordners (z. B. `ref/Kade-Vance`) hat eine Karte; Modell-Unterordner wie `orte/flux2_klein_9b` zaehlen nicht. Uebersicht als scrollbares Raster mit Hauptbild (Filter Kategorie, Suche), Klick oeffnet die Karte: alle Bilder des Ordners, Felder Name, Kategorie (Charakter/Ort/Requisit/Sonstiges), Rolle, Alter, Beschreibung, Aussehen, Outfit, Besonderheiten, Tags, Notizen, Hauptbild. Pro Bild die Erstellungsinfos (Modell/Workflow, LoRAs, Dauer, Seed, Prompt, Erstellt, Quelle), automatisch aus dem Engine-Sidecar (`duration_s` und `models` werden seit 2026-11-30 mitgeschrieben; aeltere Sidecars haben sie nicht), eigene Eintraege ueberschreiben die Anzeige. Klick auf ein Bild im Tab Referenzen oeffnet die Karte seines Ordners.
   Speicherung: `<ordner>/card.json` und `<bild>.info.json`; Bilder und Engine-Sidecars werden nur gelesen. Hochgeladene Bilder ohne Sidecar zeigen "Upload / unbekannt" bis Angaben eingetragen werden.

   **Kategorie = Ablageort:** Die Kategorie ergibt sich aus dem Referenzordner (`orte` -> Ort, `requ...` -> Requisit, sonst Charakter). Eine andere Kategorie waehlen verschiebt: fuer den ganzen Ordner (Karte bearbeiten) oder nur fuer ein Bild ("Kategorie dieses Bildes"); Begleitdateien wandern mit, nichts wird ueberschrieben (Konflikt -> Fehlermeldung).
   **Gruppen (Unterkategorien, z. B. Instrumente):** reine Beschriftung, die Dateien bleiben wo sie sind. Pro Bild `group` in `.info.json`, als Vorgabe fuer den ganzen Ordner `group` in `card.json`. In der Referenzen-Galerie Bilder per Haken auswaehlen und "Gruppe fuer Auswahl setzen" (`POST /api/refs-group`); Filter Kategorie und Gruppe in Galerie und Kartei.
   **Gruppen in der Kartei:** Ist ein Gruppen-Filter gesetzt, zeigt die Kartei eine Kachel je Bild der Gruppe (auch aus mehreren Ordnern, z. B. alle Instrumente); Klick oeffnet die Karte des Ordners mit diesem Bild. Modell-Unterordner (`flux2_klein_9b` ...) erscheinen in der Kartei nur, wenn Bilder darin einer Gruppe zugeordnet sind.
   **Verwalten (Fehler korrigieren):** in der Karte unter "Bild verwalten": Datei umbenennen, in anderen/neuen Ordner verschieben (Begleitdateien `.json`/`.info.json` wandern mit), Bild in den Papierkorb (`<Referenzordner>/_papierkorb/<Ordner>/`, nie hartes Loeschen, nie ueberschreiben), Ordner/Karte umbenennen. Ordnernamen: Leerzeichen -> Bindestrich. Der Papierkorb ist in Kartei und Bibliothek ausgeblendet; Wiederherstellen per Dateimanager.

## Regeln, die im Code durchgesetzt werden
- **Keine Auto-Freigabe:** Neue Bilder haben den Status `unreviewed`. Nur `POST /api/review` (Klick des Benutzers) setzt `approved`/`rejected`.
- **Keine Schleifen:** ein Auftrag erzeugt hoechstens `count` <= 4 Bilder; es laeuft nur ein Auftrag gleichzeitig (`jobs.JobManager`, sonst Fehler), kein automatisches Wiederholen.
- **Originale bleiben:** Bilder und Sidecar-JSON werden nie veraendert; Freigabe und QC-Werte liegen in `<bild>.review.json`. Referenzordner werden nur gelesen; Bildzugriffe sind auf Daten- bzw. Referenzordner begrenzt (Pfad-Pruefung gegen `..`).
- **Kade-Modus:** nur Bilder aus `kade_dirs`, Dateinamen wie `Ref1`/`Ref2` werden abgelehnt (Entscheidung 2026-11-29).
- Nur 16:9 und 9:16 in der UI (die Engine kennt weitere Formate fuer Requisiten, CLI).

- **Als Referenz ablegen:** Galerie-Detail -> kopiert Bild + Sidecar nach `<reference_dir>/<modellname>/` (z. B. `orte/flux2_klein_9b/`), nie ueberschreibend. Das ist keine Freigabe; der Status des Ergebnisses bleibt wie er ist. Orte und Requisiten lassen sich so mit demselben Werkzeug (Text-zu-Bild, 0 Referenzen) erzeugen.

## Datenhaltung
Ergebnisse: `<data_dir>/<projekt>/<datum>/<name>_vNN.png` + `.json` (Engine) + `.review.json` (UI). Thumbnails: `.cache/thumbs/` (nicht versioniert). Keine Datenbank; die Galerie liest die Ordner. Ergebnisordner per `[paths] data_dir` oder `STUDIO_DATA_DIR`.

## API (lokal)
`GET /api/status|workflows|nodes|refs|ref-image|job|results|result|result-image`, `POST /api/preview|generate|review|qc`.

## Bekannte Grenzen
- Die Gesichtsmetrik braucht `requirements-qc.txt`; erster Aufruf laedt das Modell (ca. 2 s auf CPU nach dem Laden).
- Sidecars mit nicht mehr vorhandenen Referenzpfaden: Vergleichsreferenz aus der Bibliothek waehlen.
- Fortschritt zeigt nur Laufzeit und fertige Bilder (kein Schrittbalken).
- Stop-Funktion fuer laufende Auftraege fehlt (ComfyUI-Queue muss in ComfyUI abgebrochen werden).
