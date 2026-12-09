# Neue Oberfläche (Aufbau und Prüfstand)

> **Stand 2026-12-09, nach der Entfernung der alten Oberfläche:** Die neue Oberfläche liegt jetzt in `ui/frontend/` (Build `ui/static/`). Wo unten noch `frontend-next`, `static-next`, `/next/` oder „bisherige Oberfläche“ steht, ist das der Stand vor der Umbenennung und bleibt als Verlauf erhalten.

Stand 2026-12-09 (CachyOS). Die bisherige Oberfläche (`ui/frontend/`, `ui/static/`) bleibt unverändert die Standardansicht unter `/`. Die neue entsteht daneben und läuft unter **`/next/`** (gleicher Server, gleiche API, gleiche Daten).

## Warum daneben statt umbauen
- Fehler im Neubau betreffen den laufenden Betrieb nicht; man kann jederzeit zurück.
- Beide Fassungen lassen sich nebeneinander öffnen und vergleichen.
- Umgeschaltet wird erst nach Abnahme durch den Benutzer. Die alte Fassung wird nie ohne Freigabe entfernt.

## Aufbau
- Quellcode: `src/no0bz_production_studio/ui/frontend-next/`, Build: `ui/static-next/` (mitversioniert, wie `static/`; nicht von Hand ändern).
- **Technik:** Svelte 5, Vite 8, **Tailwind CSS 4** (Tokens als CSS-Variablen in `src/app.css`, per `@theme` als Klassen verfügbar). Keine UI-Bibliothek.
- **Logik wird mitbenutzt, nicht kopiert:** `@lib` zeigt auf `frontend/src/lib` (API-Client, Store, Router, Modulliste, Tastenkürzel), `@old` auf `frontend/src`. So verhalten sich beide Fassungen gleich; nur Darstellung und Bedienung sind neu. Folge: Wer `frontend/src/lib` ändert, ändert beide Fassungen.
- Design-Tokens: dieselben Farben wie bisher als Ausgangspunkt (Bernstein-Akzent, Dunkel/Hell, gleicher Speicherschlüssel `studio-theme`), dazu größere Radien, weiche Schatten, leichter Farbschleier, Seitenwechsel-Animation (`prefers-reduced-motion` wird beachtet).
- Bausteine in `src/ui/` (Button, Card, Badge, Meter, Skeleton, Toasts, Confirm, Login), Rahmen in `src/shell/` (Seitenleiste, Befehlspalette, Darstellungsschalter), Seiten in `src/pages/`.
- Seiten melden sich in `src/modules/index.js` an (`registerPage`, wie bisher). **Seiten ohne neue Fassung zeigen einen Hinweis mit Link zur bisherigen Oberfläche.**

## Bauen und Entwickeln
```bash
cd src/no0bz_production_studio/ui/frontend-next
npm ci --ignore-scripts   # einmalig
npm run build             # schreibt nach ../static-next
npm run dev               # nur 127.0.0.1:5174, leitet /api an Port 8765 (STUDIO_API ändert das Ziel)
```
Der Dev-Server arbeitet wie bei der bisherigen Oberfläche mit den echten Daten des Studios. `STUDIO_UI_OUT=<Ordner>` baut anderswohin. Der Server liefert `/next/` nur aus, wenn `static-next/` existiert.

## Schon vorhanden (Fundament)
- Navigation: schwebende Seitenleiste (Desktop), Symbolleiste (Tablet), obere und untere Leiste (Handy), Auftragsfortschritt und ComfyUI-Status darin.
- Befehlspalette (Strg+K oder `/`): Seiten finden, Darstellung wechseln, zur bisherigen Oberfläche. **Bewusst ohne Freigeben/Ablehnen** (nur per Klick, siehe Projektregel).
- Seite **Start** neu gebaut (Auftrag, Kennzahlen, letzte Bilder und Karteien, Systemauslastung mit Balken, Lade-Platzhalter).
- Anmeldung für Netzzugriff, Meldungen, Rückfragen (native `<dialog>`).

## Paritäts-Checkliste (umgeschaltet wird erst, wenn alles abgehakt ist)
Seiten: [x] Start · [x] Erzeugen (mit Abweichungen, siehe unten) · [x] Warteschlange · [x] Galerie · [x] Kartei · [x] Referenzen · [x] Charakter · [x] Video · [x] Requisit · [x] Ort · [x] Einstellungen · [x] System
Overlays: [x] Ergebnis (mit Abweichungen, siehe unten) · [x] Karte · [x] Vergleich (mit Abweichungen, siehe unten) · [x] Referenz · [x] Gesicht korrigieren · [x] Tastenhilfe
Querschnitt: [x] Hilfe „?“ und Bildtasten (`lib/keys.js`) · [x] Korrektur-Meldungen (`lib/facefix.svelte.js`, in `App.svelte` eingebunden) · [x] Konsole (`system/Console.svelte`) · [x] ungespeicherte Eingaben (`unsaved`/`mayLeave` in Karte, Bildinfo, Ergebnis, Gesichter, Pfade)

## Seite Erzeugen (2026-12-09)
Neu gebaut in `src/pages/Generate.svelte` mit `src/generate/` (Referenzauswahl, Szene-Werkzeuge, LoRA-Auswahl, Größenwahl, Auftragsanzeige) und neuen Formular-Bausteinen in `src/ui/` (Field, Input, Select, Textarea, Checkbox, Segmented, Note, Dialog). Alle Funktionen der bisherigen Seite sind übernommen: Referenzen wählen, ordnen, Rolle und Name, Pose-Quelle, Szene mit Übersetzen/Verbessern, vier Optionen, Prompt-Vorschau (mit „veraltet“-Hinweis), Engine/Workflow, gesperrte Workflows, Workflow-Variablen, LoRAs, Testmodus, Größe, Anzahl, Seed, Projekt/Name, Warteschlange/Starten, Auftragsanzeige mit Zwischenbild und Abbruch. Zustand und Start-Logik bleiben die des bisherigen Frontends (`lib/store.svelte.js`).
**Abweichungen (bewusst, später nachziehen):**
- Detailansichten Karte und Referenz fehlen noch: Sie öffnen einen Dialog mit Link zur selben Ansicht in der bisherigen Oberfläche (`ui/OverlayFallback.svelte`). Die Ansicht Ergebnis ist inzwischen gebaut (siehe unten).
- Szene-Werkzeuge: Ist der Übersetzer nicht eingerichtet, gibt es nur einen Hinweis mit Link zu Einstellungen statt der Einrichtung im Block (`ModelSetup`).
- Gesichtskorrektur-Ergebnis in der Auftragsanzeige: nur ein Hinweis statt der Messwert-Tabelle (`FixValues`).

## Ansicht Ergebnis (2026-12-09)
Neu in `src/result/ResultView.svelte` (mit `FaceMarks`, `FacePanel`, `QcCheck`, `FaceFixInfo`, `FixValues`) und den Bausteinen `ui/Viewer`, `ui/Stage`, `ui/ShortcutHelp`, `ui/Facts`, `ui/Section`, `ui/Mark`; `ui/Dialog` kennt jetzt `full` (Vollbild) und Tasten. Übernommen: Bühne mit Einpassen/Originalgröße, Blättern (Pfeile, Leertaste, „?“, Esc), Freigeben/Ablehnen/Zurück auf ungeprüft **nur per Klick** (feste Leiste unten), Notiz, Gesichtsmetrik, Gesichter markieren, zuordnen und vergleichen, Qualitätsprüfung mit Korrekturvorbereitung, Prompt, Referenzen, Technik, Produktion, „Als Referenz ablegen“, Papierkorb. Zustand und Logik bleiben die der bisherigen Oberfläche.
**Abweichungen der Ansicht Ergebnis:** der Dialog „Gesicht korrigieren …“ ist inzwischen gebaut (`result/FaceFixDialog.svelte`), aber nicht im Browser geöffnet (kein Gesichtsmodell in der Testkopie); „Mit Original vergleichen“ öffnet inzwischen die neue Vergleichsansicht; Gesichtsmarkierungen und Einzelwerte sind übernommen, aber nicht mit echten Gesichtsmodellen geprüft.

## Seite Galerie (2026-12-09)
Neu in `src/pages/Gallery.svelte` mit `gallery/ExportDialog.svelte`, `gallery/ProductionDialog.svelte` und `ui/FilterSelect.svelte`. Übernommen: Raster mit Statusmarke, Filter (Status, Projekt, Engine), Mehrfachauswahl mit schwebender Leiste (Vergleichen bei genau 2, Bereitstellen, Exportieren, Papierkorb), „Gesicht korrigiert“/„in Produktion“/Gesichtswert, Weitere anzeigen, Neu laden, Lade-Platzhalter. Vergleichen öffnet die neue Vergleichsansicht.

## Seite Warteschlange (2026-12-09)
Neu in `src/pages/Queue.svelte` (nutzt `generate/JobPanel.svelte` für den laufenden Auftrag). Übernommen: Pausieren/Fortsetzen, Leeren, Alle abbrechen, Markieren und mehrere entfernen, Verschieben (als Nächstes, hoch, runter), einzelnes Entfernen (jeweils mit Rückfrage), Verlauf mit Fehlern und Modelltest-Protokoll, Link „Projekt in der Galerie“, Hinweise bei Pause und fehlendem ComfyUI. Keine Abweichungen bekannt.

## Seite Kartei (2026-12-09)
Neu in `src/pages/Kartei.svelte` mit `kartei/NewCardDialog.svelte`, `kartei/TrashCards.svelte` und dem Baustein `ui/TypedConfirm.svelte` (zweistufige Rückfrage mit eingetipptem Text). Übernommen: Kategorie-Reiter mit Trefferzahlen, Suche, Gruppenfilter, Kartenraster (Karten zuerst, dann Bilder nach Gruppen), Mehrfachauswahl, „Neue Karte“, Karten in den Papierkorb, „Weitere anzeigen“. Die Detailansicht einer Karte (`?karte=…`) und einer Referenz öffnet vorerst den Ersatzdialog mit Link zur bisherigen Oberfläche (Karte und Referenz fehlen noch).

## Ansichten Karte und Referenz (2026-12-09)
Neu in `src/kartei/`: `CardView`, `CardEdit`, `ImageInfo`, `UploadDialog`, `RefView` (mit `TrashCards`/`NewCardDialog` der Seite Kartei); `ui/Stage` kennt jetzt eine Bildleiste (`strip`). Übernommen: Bildbühne mit Vorschauleiste und Blättern, Kartenangaben, Karte bearbeiten (inkl. Alters-/Herkunftsregeln und Kategorie-Wechsel), Bilder hochladen, „Bild für diese Karte erzeugen“, Zur Szene, Hauptbild, Kategorie/Datei/Ordner ändern, Bild verschieben, Bild und Karte in den Papierkorb, Bildinfos eintragen; RefView für Bilder ohne Kartenordner. Keine Abweichungen bekannt. In `App.svelte` zeigt nur noch ein unvollständiger Vergleich den Ersatzdialog.

## Geprüft (2026-12-09)
Build ohne Fehler, `pytest tests/unit/test_ui.py` 51 ok (neuer Test: `/next/` neben `/`). Im Browser-Pane mit echten Daten (nur lesende Abrufe, ComfyUI nicht gestartet): Start dunkel und hell, Befehlspalette (Suche, Eingabetaste, Darstellungswechsel), 375 px ohne Überlauf, Platzhalterseite, bisherige Oberfläche unter `/` unverändert erreichbar, keine Konsolenfehler.
**Erzeugen (2026-12-09, Browser-Pane, echte Daten, ComfyUI aus, kein Auftrag gestartet):** Referenzauswahl (zwei Bilder gewählt, Nummern, Fertig), Reihenfolge-Karten, Szene eintragen, Prompt-Vorschau (qwen.multiref.2, 1280 × 720), zweispaltig bei 1440 px mit fester Einstellungsleiste, 375 px ohne Überlauf mit fester Aktionsleiste über der Navigation, Ersatzdialog für Detailansichten. **Nicht geprüft:** tatsächliches Erzeugen und Einreihen (kein ComfyUI), Testmodus, LoRA-Auswahl, Pose-Quelle, Übersetzen/Verbessern, Auftragsanzeige mit laufendem Auftrag, Experten-Modus.
**Ergebnis (2026-12-09, Browser-Pane, **isolierte Datenkopie** mit drei Bildern, ComfyUI und InsightFace nicht benutzt):** Öffnen aus Start und per Adresse, Bühne, Originalgröße per Leertaste, Blättern mit Pfeiltaste (2 von 3), Tastenhilfe über den Knopf „?“, Esc schließt Hilfe und Ansicht, **Freigeben per Klick** (Meldung, Status „freigegeben“), 375 px ohne Überlauf mit fester Entscheidungsleiste, keine Fehler. **Nicht geprüft:** Ablehnen, „Zurück auf ungeprüft“, Notiz speichern, Messen, Gesichter markieren/vergleichen, Qualitätsprüfung, Korrekturvorbereitung, Referenz ablegen, Papierkorb, Videoclips, korrigierte Bilder (`FaceFixInfo`), Taste „?“ (der Knopf geht), Hellmodus der Ansicht.
**Galerie (2026-12-09, Browser-Pane, isolierte Datenkopie mit drei Bildern):** Raster, Auswahl von zwei Bildern mit Leiste, Export-Dialog mit echtem Export (1 kopiert, 1 übersprungen, nur in der Kopie), Vergleichen → Ersatzdialog, Statusfilter (1 von 3), 375 px ohne Überlauf. **Nicht geprüft:** Bereitstellen (Produktionsprojekt), Papierkorb, Projekt-/Engine-Filter, „Weitere anzeigen“ (nur 3 Bilder), große Bestände (Leistung), Hellmodus.
**Warteschlange (2026-12-09, Browser-Pane, isolierte Datenkopie, Warteschlange pausiert, ComfyUI aus):** drei wartende Aufträge angezeigt, Verschieben nach unten und „als Nächstes“, Markieren und Entfernen mit Rückfrage und Meldung, 375 px ohne Überlauf, keine Fehler. **Nicht geprüft:** laufender Auftrag und Verlauf (dafür müsste ComfyUI laufen), Pausieren/Fortsetzen per Klick, Leeren, Alle abbrechen, Testauftrag-Anzeige, Hellmodus.
**Kartei (2026-12-09, Browser-Pane, nur lesend):** Die Referenzordner liegen **nicht** in der isolierten Datenkopie, deshalb wurde nichts angelegt und nichts gelöscht. Geprüft: Reiter (Charaktere/Orte/Requisiten), Gruppenfilter (7 Bilder), Suche („pose“ → 1 Karte), Auswahl mit Leiste, Löschdialog bis zur Rückfrage (Angaben stimmen, abgebrochen), Dialog „Neue Karte“ (Anlegen gesperrt ohne Name, abgebrochen), Karte öffnen → Ersatzdialog, 375 px ohne Überlauf, keine Fehler. **Nicht geprüft:** Karte tatsächlich anlegen oder in den Papierkorb verschieben, die zweite Stufe mit eingetipptem Text (ab 4 Karten), Alters-/Herkunftslogik im Dialog, „Weitere anzeigen“, Hellmodus.
**Karte und Referenz (2026-12-09, Browser-Pane, nur lesend, echte Referenzordner):** Karte öffnen (Jessy Fraser, 6 Bilder), Vorschauleiste, Blättern per Knopf und Pfeiltaste, „Karte bearbeiten“ öffnen und abbrechen, „Dateien verwalten“ aufklappen, Upload-Dialog öffnen und abbrechen (Esc/Abbrechen schließt nur den obersten Dialog), Referenzansicht für ein loses Bild, 375 px ohne Überlauf, keine Fehler. **Nicht geprüft (bewusst, würde echte Referenzdaten ändern):** Speichern, Hochladen, Verschieben, Umbenennen, Hauptbild setzen, Papierkorb, Bildinfos speichern, Kategorie-Wechsel, „Bild für diese Karte erzeugen“, Hellmodus.
**Nicht geprüft (Fundament):** Anmeldung (Netzzugriff), Rückfrage-Dialog, Meldungen, Tastaturbedienung der Palette über Pfeile, Screenreader, Windows.

## Overlay Vergleich (2026-12-09)
Neu in `src/result/CompareView.svelte` (Dialog `full`, Bausteine `Segmented`, `Button`, `Facts`, `Mark`, `Note`), eingehängt in `App.svelte` für `#/<seite>?vergleich=<pfad>&mit=<pfad>` (Karte und Referenz behalten den Ersatzdialog). Übernommen: Nebeneinander und Übereinander (Trennlinie per Maus/Finger ziehen, Regler für die Tastatur), „A und B tauschen“, je Seite Status, Freigeben/Ablehnen/Zurück auf ungeprüft **nur per Klick** (Notiz bleibt erhalten), Engine, Workflow, Seed, Format, Gesichtsmetrik, Modelle, Prompt. „Mit Original vergleichen“ (`result/FaceFixInfo.svelte`) und die Galerie öffnen die neue Ansicht.
**Abweichungen:** Tasten (Blättern, Originalgröße) gibt es wie in der bisherigen Ansicht nicht; Fehlt `mit`, zeigt die Adresse weiter den Ersatzdialog.
**Prüfstand (Browser-Pane, isolierte Datenkopie mit drei Bildern, ComfyUI nicht gestartet):** Öffnen per Adresse, Nebeneinander, Übereinander mit Regler, Tauschen (Adresse aktualisiert), **Freigeben per Klick** (Meldung, Marke), 375 px ohne Überlauf, Konsole ohne Fehler; Build und 51 UI-Tests ok. **Nicht geprüft:** Ablehnen, „Zurück auf ungeprüft“, Ziehen der Trennlinie mit der Maus (nur Regler gesehen), Vergleich über Galerie-Auswahl und über „Mit Original vergleichen“ (kein korrigiertes Bild in der Kopie), Hellmodus, Schließen/Zurück-Verhalten.

## Seiten Referenzen, Charakter, Requisit, Ort (2026-12-09)
`pages/References.svelte` mit `references/ClassifyDialog.svelte` und `system/ModelSetup.svelte`; `pages/CharacterHub.svelte` mit `character/CharacterBuilder.svelte` und `CharacterEditor.svelte`; `pages/Maker.svelte` als gemeinsame Grundlage für `PropMaker` und `LocationMaker`; Baustein `ui/Page.svelte`. Logik und Zustand kommen aus dem bisherigen Frontend (`@lib`). Im Browser nur lesend geprüft (Seiten rendern, Klassifizieren-Dialog öffnet, nichts angewendet, keine Konsolenfehler). **Nicht geprüft:** Erzeugen, Anwenden von Vorschlägen, Speichern im Charakter-Editor.

## Seite Video (2026-12-09)
`pages/VideoMaker.svelte`: Referenzbilder (verschieben/entfernen, `generate/RefPicker`), Audio- und Video-Referenzen mit Upload, Beschreibung mit Gerüst und Hinweis auf fehlende Tags, Einstellungen, LTX-Ingredients mit Kartenvorschlag, Stil-Clip, Clip-Nachbearbeitung, Auftragsanzeige. Geprüft: Seite rendert alle acht Abschnitte, Referenzwahl öffnet, keine Konsolenfehler. **Nicht geprüft:** jeder Start (ComfyUI aus), Uploads, Kartenvorschlag.

## Seiten Einstellungen und System (2026-12-09)
`pages/Settings.svelte` mit `system/{ConfigSettings, LlmSettings, ProductionSettings, HfToken, ModelCatalog, ModelCopy, ModelUrlDownload, DownloadDialog, ModelsCheck, Cleanup}.svelte` und Baustein `ui/Switch.svelte`; `pages/System.svelte` mit `system/{ComfyControl, Console}.svelte`. Abschnittsleiste mit Sprung (`?abschnitt=`), Experten-Modus, Grafikkarte, Startparameter, Schutzregeln, Pfade und Ports mit Neustart, Produktionsprojekte, Modelle (Prüfung, Token, Katalog, Adresse, Kopieren), Übersetzer/Sprachmodell/Bilderkennung/Gesichtsvergleich, Darstellung, Aufräumen mit zweistufiger Rückfrage. Neustart öffnet nach Portwechsel `/next/#/einstellungen`. Geprüft: beide Seiten rendern mit Daten (94 Workflow-Zeilen), 375 px ohne Überlauf, keine Konsolenfehler. **Nicht geprüft (bewusst):** alle Schreibaktionen (Speichern von Konfiguration, Neustart, Downloads, Kopieren, Produktionsprojekte, Aufräumen/Papierkorb leeren, ComfyUI starten/beenden).

## Stand der Parität
Alle Seiten und Overlays der bisherigen Oberfläche sind in `/next/` nachgebaut; die Checkliste oben ist vollständig. Offen ist die **Abnahme durch den Benutzer** und danach die Entscheidung, wann `/next/` zum Standard unter `/` wird. Windows ist ungetestet.

## Umstellung auf Standard (2026-12-09)
Auf Wunsch des Benutzers nach der Abnahme: die neue Oberfläche (`static-next/`) wird jetzt unter **`/`** ausgeliefert, die bisherige (`static/`) bleibt als Rückfall unter **`/alt/`**; `/next/` leitet auf `/` um (alte Lesezeichen). Beide nutzen dieselbe API. Angepasst: Mounts in `ui/app.py`, Links „Bisherige Oberfläche öffnen“ (zeigen auf `alt/`), Neustart-Weiterleitung nach Portwechsel (neu: `/`, alt: `/alt/`), Test `test_new_frontend_is_default_old_is_fallback`. Quellordner und Build-Ziele sind unverändert (`frontend-next` → `static-next`, `frontend` → `static`). Geprüft: `/` zeigt die neue, `/alt/` die alte Oberfläche, `/next/` leitet um, 51 UI-Tests ok. Die alte Oberfläche kann später entfernt werden, wenn kein Rückfall mehr gebraucht wird.

## Entfernung der alten Oberfläche (2026-12-09)
Auf Wunsch des Benutzers nach der Umstellung auf Standard entfernt: der gesamte alte Code (`frontend/src` mit App, Seiten, Overlays, Bausteinen, Styles) und ihr Build (`static/`). **Behalten und verschoben**, weil die neue Oberfläche sie benutzt: `lib/` (API-Client, Store, Router, Modulliste, Hilfen) nach `src/lib/` und `Icon.svelte` nach `src/ui/Icon.svelte` (Aliasse `@lib`, `@ui`; `@old` entfällt). Danach `frontend-next` → `frontend` und `static-next` → `static`, damit `build_ui.sh`/`build_ui.ps1` unverändert gelten. `/next/` und `/alt/` leiten auf `/` um; Platzhalter-Seite und Ersatzdialog ohne Link zur alten Oberfläche. Wiederherstellbar aus der Git-Historie (Commit vor `Entferne bisherige Oberfläche`). Geprüft: Build ok, 51 UI-Tests ok, `/` lädt, `/alt/` leitet um.
