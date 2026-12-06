# Phase 5 – Produktionsintegration: Entwurf (2026-12-06, zur Freigabe)

**Status: freigegeben (Empfehlungen F1 bis F7 übernommen) und umgesetzt, siehe `docs/PRODUKTION.md`.** Abweichung: Registrierung in `config/production_projects.json` statt `local.toml`. Grundlage: Übergabedokument Abschnitte 16 und 21, Autonomie-Dokument (Änderungen an bestehenden Produktionsprojekten brauchen Freigabe) und der Ist-Stand im Code. Zu den markierten Fragen (**F1** bis **F7**) steht jeweils meine Empfehlung; Abschnitt „Entscheidungen“ unten.

## Ziele laut Übergabedokument
Verbindung mit Produktionsprojekten, zentrale Referenzverwaltung, Synchronisation, Freigabeordner, 16:9 und 9:16, Export und Archivierung. Abnahme: Produktionsprojekte können verbunden werden; Ergebnisse werden **beiden** Speicherorten zugeordnet; bestehende Produktionsdateien werden nicht überschrieben.

## Ist-Stand
- Ergebnisse: `<data_dir>/<projekt>/<datum>/<name>_vNN.png` + `.json` (Engine-Protokoll) + `.review.json` (Freigabe, Notiz, QC). Freigabe nur per Klick.
- Referenzen: in `reference_dirs` (Kartei), werden nie überschrieben.
- Export: `POST /api/export` kopiert freigegebene Bilder nach `<data_dir>/_export/<Datum>_<Name>/` (Bild, Protokoll, Freigabe; optional ohne Begleitdaten). Das ist **kein** Produktionsprojekt, nur ein lokaler Ordner.
- Keine Registrierung von Zielordnern, keine Prüfsummen-Zuordnung, keine Rückverfolgung „welches Bild liegt wo“.

## Vorschlag

### 1. Produktionsprojekt registrieren (Zielordner)
- Eintrag in `config/local.toml` (nicht versioniert), verwaltbar in den Einstellungen (vorhandene Konfigurations-Bearbeitung):
  ```toml
  [[production_projects]]
  id = "static-halo-07"          # Kurzname, nur a-z 0-9 -
  name = "Static Halo, Video 07"
  root = "<Pfad>"                # Ordner des Produktionsprojekts
  studio_dir = "reference_studio"
  ```
- Das Studio schreibt **nur** unter `<root>/<studio_dir>/`. Beim ersten Verbinden wird nur dieser Unterordner angelegt (nach ausdrücklicher Bestätigung in der Oberfläche, mit Anzeige des Pfads). Alle anderen Dateien des Produktionsprojekts bleiben unangetastet und werden nicht gelesen, außer zur Pfadprüfung.
- Struktur konfigurierbar, Vorgabe aus dem Übergabedokument:
  ```text
  <root>/reference_studio/
    references/   Referenzbilder, die für bereitgestellte Ergebnisse benutzt wurden
    scenes/       Szenenbeschreibung je Ergebnis (Prompt, Format, Referenzen) als Textdatei
    generations/  optional: alle (auch ungeprüfte) Ergebnisse, Vorgabe aus
    approved/     freigegebene Ergebnisse, getrennt nach Format: 16x9/, 9x16/, sonstige
    exports/      Pakete (z. B. ZIP mit Liste) zur Archivierung
    manifest.json Liste aller bereitgestellten Dateien mit SHA-256, Quelle, Zeitpunkt
  ```
- Zuordnung Studio-Projekt zu Produktionsprojekt: Feld `production` im Studio-Projekt (Ordner `<data_dir>/<projekt>/project.json`, neu), nicht im Ziel.

### 2. Synchronisation (bewusst einseitig: Studio → Produktion)
- **Nur Kopieren, nie löschen, nie überschreiben, nie zurückholen.**
- Je Datei SHA-256. Fall A: Zielname frei → kopieren. Fall B: gleicher Name, gleicher Hash → überspringen („schon synchron“). Fall C: gleicher Name, anderer Hash → **nicht überschreiben**, neue Datei mit Zähler (`_2`), im Bericht als Konflikt ausweisen.
- Wird ein bereitgestelltes Ergebnis im Studio später abgelehnt oder gelöscht, bleibt die Kopie im Ziel; die Oberfläche warnt („im Produktionsprojekt vorhanden, im Studio inzwischen abgelehnt“), der Benutzer entscheidet von Hand.
- Zuordnung zu **beiden** Speicherorten: im Studio steht in der `.review.json` unter `production` je Ziel Pfad (relativ), Hash und Zeitpunkt; im Ziel das `manifest.json` mit Quelle (Studio-Projekt, Datum, Name, Version) und Hash. Freigegebene Bilder sind eindeutig durch ihren Ordner `approved/` und den Manifest-Status `approved` markiert; in der Galerie erscheint ein Etikett „in Produktion: <Name>“.

### 3. Ablauf in der Oberfläche
1. Einstellungen → „Produktionsprojekt verbinden“ (Pfad, Name, Bestätigung für das Anlegen von `reference_studio/`).
2. Galerie → Auswahl oder Filter „freigegeben“ → **„Bereitstellen“**. Zuerst eine **Vorschau (Trockenlauf)**: was wird kopiert, was ist schon da, welche Konflikte. Erst nach Klick auf „Jetzt kopieren“ wird geschrieben.
3. Ergebnis: Bericht (kopiert, übersprungen, Konflikte), `manifest.json` aktualisiert, Etiketten in der Galerie.
4. Export/Archiv: bestehender Export bekommt das Ziel „Produktionsprojekt / exports“ (ZIP mit Liste), später.

### 4. Sicherheit
- Alle Zielpfade werden gegen das registrierte `root` geprüft (kein `..`, keine Symlinks aus dem Ordner heraus, kein Schreiben außerhalb von `studio_dir`); Laufwerkswurzel und Benutzerordner als `root` werden abgelehnt (wie beim Aufräumen).
- Dateinamen aus Projekt-/Szenennamen werden bereinigt; keine Namen mit Pfadtrennern.
- Vorschau vor jedem Schreiben; kein stilles Kopieren; keine Automatik ohne ausdrückliche Einstellung.
- Begleitdaten: Prompts, Notizen und lokale Pfade sind sensibel. Vorgabe: Protokoll mit Referenznamen und Hashes, **ohne** absolute Pfade; Schalter „ohne Begleitdaten“ wie beim Export.
- Tests nur mit temporären Ordnern; ein echtes Produktionsprojekt wird erst nach deiner Freigabe und Pfadangabe angefasst.

### 5. Umsetzungsschritte (jeweils mit Tests)
| Schritt | Inhalt |
|---|---|
| 5.1 | Konfiguration `[[production_projects]]`, Pfadprüfung, `project.json`, Anlegen von `reference_studio/` nach Bestätigung (Backend, Unit-Tests mit temporären Ordnern) |
| 5.2 | Trockenlauf und Bereitstellen mit Hashes, Konfliktregeln, `manifest.json`, Vermerk in `.review.json` (Backend, Tests: Konflikt, Wiederholung, Abbruch, Pfad-Ausbruch, Format-Ordner) |
| 5.3 | Oberfläche: Verbinden, Bereitstellen-Dialog mit Vorschau, Etikett in der Galerie, Warnung bei später abgelehnten Bildern |
| 5.4 | Referenzen und Szenenbeschreibung mitkopieren (`references/`, `scenes/`) |
| 5.5 | Export/Archiv als ZIP mit Liste |
| 5.6 | Echter Test an einem Wegwerf-Ordner, dann (nach Freigabe) am echten Projekt; Doku, Abnahmetabelle |

## Entscheidungen (mit Empfehlung)
- **F1 Wo liegen die Produktionsprojekte?** Lokal auf diesem Rechner oder auf dem NAS (z. B. `KI_Projekte/...`)? Bisher gilt: das NAS wird **nur gelesen**. Liegt das Ziel auf dem NAS, müsste diese Regel für `reference_studio/` ausdrücklich gelockert werden (Schreibzugriff, SMB). *Empfehlung:* lokaler Ordner, das NAS bleibt Quelle; ein Abgleich NAS ↔ lokal bleibt dir überlassen.
- **F2 Kopieren oder verknüpfen?** *Empfehlung:* **Kopieren** mit SHA-256. Symlinks sind unter Windows und auf SMB-Freigaben unzuverlässig, Hardlinks gehen nicht über Laufwerke; ein Verknüpfen würde zudem Studio-Dateien mit Produktionsdateien koppeln.
- **F3 Auslöser:** *Empfehlung:* **manuell** („Bereitstellen“ mit Vorschau). Die Freigabe selbst bleibt ein Klick (siehe deine Regel); automatisches Kopieren bei Freigabe wäre ein zusätzlicher Schreibvorgang in ein Produktionsprojekt. Eine Option „bei Freigabe automatisch“ kann später pro Projekt kommen, standardmäßig aus.
- **F4 Struktur:** Vorgabe wie im Übergabedokument, Unterordner nach Format (`16x9/`, `9x16/`). Passt das, oder hat dein Projekt eine feste eigene Struktur (dann Vorlage nach deinen Namen)?
- **F5 Referenzen mitkopieren?** *Empfehlung:* ja, nur die für bereitgestellte Ergebnisse benutzten, nach Rolle und Name sortiert (Rückverfolgbarkeit). Fotos realer Personen: nur mit eigener Rückfrage.
- **F6 Generierungen (ungeprüft)?** *Empfehlung:* nicht bereitstellen (Vorgabe aus); nur freigegebene Bilder.
- **F7 Archivierung:** ZIP mit Liste im Ordner `exports/` genügt? Oder auch ein Verschieben/Löschen im Studio nach dem Archivieren? *Empfehlung:* nur ZIP, nichts löschen.

## Nicht Teil von Phase 5
Rückkanal Produktion → Studio, Zusammenführen mehrerer Rechner, Cloud-Sync, automatisches Löschen oder Umbenennen im Ziel.
