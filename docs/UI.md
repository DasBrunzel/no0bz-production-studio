# Studio-Oberflaeche (Phase 3)

## Technik und Begruendung
- **FastAPI + Uvicorn** liefern die fertig gebauten Dateien aus `src/no0bz_production_studio/ui/static/` aus. Das Build-Ergebnis ist mitversioniert: Der Betrieb braucht unter CachyOS und Windows 11 kein Node und kein Internet. Abhaengigkeiten: `requirements-ui.txt` (fastapi, uvicorn, pillow; httpx nur fuer Tests). Der Kern `no0bz_production_studio` bleibt abhaengigkeitsfrei.
- Start: `scripts/linux/start.sh` bzw. `scripts/windows/start.ps1` (Port aus `config/local.toml` `[ui] port`, Standard 8765). Bindet nur an `127.0.0.1`; zusaetzlich lehnt die App fremde `Host`-/`Origin`-Header ab (Schutz gegen DNS-Rebinding/CSRF aus dem Browser).
- Die UI startet/beendet ComfyUI nicht, sie nutzt nur dessen HTTP-API ueber den vorhandenen `ComfyClient`.

## Frontend (seit 2026-11-30: Svelte 5 + Vite)
- **Begruendung:** Svelte wird beim Bauen zu kleinem JavaScript (ca. 136 kB, 47 kB gzip) und braucht keine Laufzeitbibliothek vom CDN. Kein Tailwind, keine UI-Bibliothek, eigenes CSS. Pakete: `vite`, `svelte`, `@sveltejs/vite-plugin-svelte`, `@fontsource-variable/inter` (exakte Versionen in `package.json`/`package-lock.json`). Inter liegt lokal im Build (SIL OFL, `Inter-LICENSE.txt`).
- **Quellcode:** `src/no0bz_production_studio/ui/frontend/` (`src/lib` Zustand, API, Adressen; `src/components` Bausteine; `src/pages` Seiten; `src/overlays` Detailansichten und Dialoge; `src/app.css` Farben, Schrift, Grundelemente). Dateien in `static/` **nie von Hand aendern**: Der Build leert den Ordner vorher.
- **Bauen:** `scripts/linux/build_ui.sh` bzw. `scripts/windows/build_ui.ps1` (Node 20.19+, 22.12+ oder ab 24, entwickelt mit Node 26; `npm ci --ignore-scripts` laedt die festgelegten Pakete nur nach `frontend/node_modules`). Danach Seite neu laden (kein Neustart des Servers noetig) und `frontend/` und `static/` zusammen einchecken.
- **Entwickeln:** Studio normal starten, dann im Ordner `frontend/` `npm run dev` (nur 127.0.0.1:5173, leitet `/api` an Port 8765 weiter). Anderer Port: Umgebungsvariable `STUDIO_API=http://127.0.0.1:<Port>`. **Achtung:** Der Dev-Server arbeitet mit den echten Daten des verbundenen Studios. Zum Testen mit Schreibzugriff ein Studio mit kopierten Daten und eigener Config verwenden. `STUDIO_UI_OUT=<Ordner>` baut in einen anderen Ordner.
- **Gestaltung:** neutrales Anthrazit (Standard) oder Hellgrau, ohne Farbstich neben den Bildern; Auswahl Dunkel/Hell/System unter Einstellungen, je Browser gespeichert. Bernstein nur fuer Hauptaktion und Auswahl. Status und Ampel immer mit Symbol und Text (auf Galeriekacheln Symbol mit Beschriftung fuer Screenreader). Raster und Bildansicht zeigen das ganze Bild, nur die Kartei schneidet auf 4:5 zu.
- **Bedienung:** Seitenleiste (schmal: Leiste unten) mit ComfyUI-Status und laufendem Auftrag auf jeder Seite. Adressen `#/erzeugen|warteschlange|galerie|kartei|referenzen|einstellungen|system`, Detailansichten als Parameter (`?ergebnis=`, `?karte=&bild=`, `?ansicht=`), dadurch funktionieren Zurueck und Neuladen. Pfeiltasten blaettern nur, Esc schliesst. **Fuer Freigeben/Ablehnen gibt es bewusst keine Tastenkuerzel.** Vor dem Verwerfen ungespeicherter Eingaben sowie vor Verschieben und Papierkorb wird gefragt.

## Seiten
1. **Erzeugen:** Referenzen (Rolle, Name, Reihenfolge), Szene, Engine, Workflow (automatisch nach Referenzzahl oder manuell, inkl. Variablen wie `SEGMENT`), Seitenverhaeltnis und Aufloesung aus `/api/formats` oder eigene Groesse (auf Schritte gerundet, Megapixel-Grenze wird vorab geprueft), Anzahl bis `max_count`, Seed, Realismus, Prompt-Vorschau mit Filter-Wort-Warnungen und Leitfaden-Hinweisen (wird als veraltet markiert, sobald sich relevante Eingaben aendern; laesst sich einklappen und schliessen). Referenzen direkt auf der Seite auswaehlbar Laufender Auftrag: Phase, Schritt, Laufzeit, Restzeit, entstehendes Bild und fertige Bilder (`/api/queue` alle 700 ms, nur solange ein Auftrag laeuft oder der naechste gleich startet). Neben "Erzeugen" legt "In Warteschlange legen" Auftraege an; beide nutzen `POST /api/generate`, das Formular bleibt stehen. "Erzeugen" ist nur aktiv, wenn der Auftrag sofort starten kann.
   **Warteschlange:** laufender Auftrag, wartende Auftraege (als Naechstes, hoch, runter, entfernen), Pausieren, Leeren, Verlauf der letzten 30 mit Fehlertext. Zaehler und Pause-Zeichen im Menue. Bei offener Ansicht ohne laufenden Auftrag wird alle 3 s abgefragt. Beendete Auftraege werden am Verlauf erkannt, nicht am Statuswechsel, weil der naechste zwischen zwei Abfragen starten kann. Vor dem Abbrechen wird nach der Rueckfrage erneut geprueft, ob noch derselbe Auftrag laeuft. Auf schmalen Bildschirmen liegen die Einstellungen oben rechts.
2. **Galerie / Freigabe:** Raster mit Filtern (Status, Projekt, Engine); Detail mit Prompt, Referenzen, Warnungen, Gesichtsmetrik (Ampel nach `docs/QC_FACE.md`), Freigeben / Ablehnen / Zurueck auf ungeprueft mit Notiz.
3. **Referenzen:** Upload mehrerer Bilder (Dateiauswahl oder Ziehen auf die Seite; Fehlgeschlagenes bleibt mit Fehlertext in der Liste) in einen Ordner (Leerzeichen im Namen werden zu Bindestrichen: „Jessy Fraser“ -> `Jessy-Fraser`, Anzeige wieder mit Leerzeichen; nie ueberschreibend, nur png/jpg/webp bis 50 MB, Bildpruefung). Bibliothek der in `config/local.toml` (`[paths] reference_dirs`, `kade_dirs`) eingetragenen Ordner, nur lesend.
4. **System:** ComfyUI starten und beenden (extern gestartetes ComfyUI und laufende Auftraege sperren "Beenden"), Konsole (max. 2000 Zeilen, ANSI-Farben, Warnungen orange, Fehler rot; folgt dem Ende, bis man hochscrollt; Pause sammelt neue Zeilen, Leeren betrifft nur die Anzeige), Workflow-Liste mit Pruefung fehlender Nodes.
   **Einstellungen:** Experten-Modus, erkannte Grafikkarte und eigener VRAM-Wert, Startparameter fuer ComfyUI, Darstellung. Im Experten-Modus zeigt "Erzeugen" die Workflows aller Engines.
   Kennt ein noch nicht neu gestarteter Server die neuen Endpunkte nicht (404), erscheinen ein Hinweis zum Neustart und die bisherige Formatauswahl.

5. **Kartei (Charakterkarten):** Jeder Unterordner eines Referenzordners (z. B. `ref/Kade-Vance`) hat eine Karte; Modell-Unterordner wie `orte/flux2_klein_9b` zaehlen nicht. Uebersicht als scrollbares Raster mit Hauptbild (Filter Kategorie, Suche), Klick oeffnet die Karte: alle Bilder des Ordners, Felder Name, Kategorie (Charakter/Ort/Requisit/Sonstiges), Rolle, Alter, Beschreibung, Aussehen, Outfit, Besonderheiten, Tags, Notizen, Hauptbild. Pro Bild die Erstellungsinfos (Modell/Workflow, LoRAs, Dauer, Seed, Prompt, Erstellt, Quelle), automatisch aus dem Engine-Sidecar (`duration_s` und `models` werden seit 2026-11-30 mitgeschrieben; aeltere Sidecars haben sie nicht), eigene Eintraege ueberschreiben die Anzeige. Klick auf ein Bild im Tab Referenzen oeffnet die Karte seines Ordners.
   Speicherung: `<ordner>/card.json` und `<bild>.info.json`; Bilder und Engine-Sidecars werden nur gelesen. Hochgeladene Bilder ohne Sidecar zeigen "Upload / unbekannt" bis Angaben eingetragen werden.

   **Kategorie = Ablageort:** Die Kategorie ergibt sich aus dem Referenzordner (`orte` -> Ort, `requ...` -> Requisit, sonst Charakter). Eine andere Kategorie waehlen verschiebt: fuer den ganzen Ordner (Karte bearbeiten) oder nur fuer ein Bild ("Kategorie dieses Bildes"); beim Ordner wird erst die Karte gespeichert, dann verschoben; Begleitdateien wandern mit, nichts wird ueberschrieben (Konflikt -> Fehlermeldung).
   **Gruppen (Unterkategorien, z. B. Instrumente):** reine Beschriftung, die Dateien bleiben wo sie sind. Pro Bild `group` in `.info.json`, als Vorgabe fuer den ganzen Ordner `group` in `card.json`. In der Referenzen-Galerie Bilder per Haken auswaehlen und "Gruppe setzen" (`POST /api/refs-group`); Filter Kategorie und Gruppe in Galerie und Kartei.
   **Gruppen in der Kartei:** Ist ein Gruppen-Filter gesetzt, zeigt die Kartei eine Kachel je Bild der Gruppe (auch aus mehreren Ordnern, z. B. alle Instrumente); Klick oeffnet die Karte des Ordners mit diesem Bild. Modell-Unterordner (`flux2_klein_9b` ...) erscheinen in der Kartei nur, wenn Bilder darin einer Gruppe zugeordnet sind.
   **Verwalten (Fehler korrigieren):** in der Karte unter "Dateien verwalten": Datei umbenennen, in anderen/neuen Ordner verschieben (Begleitdateien `.json`/`.info.json` wandern mit), Bild in den Papierkorb (`<Referenzordner>/_papierkorb/<Ordner>/`, nie hartes Loeschen, nie ueberschreiben), Ordner/Karte umbenennen. Ordnernamen: Leerzeichen -> Bindestrich. Der Papierkorb ist in Kartei und Bibliothek ausgeblendet; Wiederherstellen per Dateimanager.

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
`GET /api/status|workflows|nodes|refs|ref-image|cards|card|card-image|job|results|result|result-image`, `POST /api/preview|generate|review|qc|promote|upload|refs-group|card-category|card-rename|card-image-rename|card-image-move|card-image-trash|card-image-category`, `PUT /api/card|card-image-info`.

## Bekannte Grenzen
- Die Gesichtsmetrik braucht `requirements-qc.txt`; erster Aufruf laedt das Modell (ca. 2 s auf CPU nach dem Laden).
- Sidecars mit nicht mehr vorhandenen Referenzpfaden: Vergleichsreferenz aus der Bibliothek waehlen.
- Stop-Funktion fuer laufende Auftraege fehlt (ComfyUI-Queue muss in ComfyUI abgebrochen werden).

## Wuensche an die API (nicht umgesetzt)
- Warteschlange bei nicht erreichbarem ComfyUI automatisch pausieren: Sonst schlagen alle wartenden Auftraege nacheinander fehl, und ihre Einstellungen gehen verloren.
- `POST /api/job/cancel` mit `{id}`: schliesst die verbleibende kleine Luecke zwischen Pruefung und Abbruch. Beim ComfyUI-Interrupt die `prompt_id` angeben, damit kein fremder Prompt abgebrochen wird, und wartende Prompts aus der ComfyUI-Warteschlange loeschen.
- Verlauf mit Ergebnispfaden und Uhrzeit.
- Groessere Vorschaubilder (z. B. `size=720`): 360 px wirken auf hochaufloesenden Bildschirmen weich.
- Notiz speichern, ohne einen Status zu setzen (`/api/review` schreibt immer auch einen Statuseintrag).
- `card-image-rename`: War das Bild als Hauptbild gesetzt, sollte `main_image` mitgeaendert werden; `upload` sollte die neue Referenz-ID zurueckgeben.
