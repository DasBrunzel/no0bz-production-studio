# NO0BZ Reference Studio
## Projektkonzept und technische Implementierungsspezifikation

**Projektname:** NO0BZ Reference Studio  
**Hersteller/Branding:** no0bz  
**Projektart:** Lokales KI-Bildproduktions- und Multi-Reference-Management-System  
**Engine:** ComfyUI  
**Betriebsart:** Vollständig lokal, soweit technisch möglich  
**Ziel:** Ein eigenständiges Studio zur kontrollierten Erstellung und Bearbeitung von Bildern mithilfe mehrerer Referenzbilder.

---

# 1. Projektvision

NO0BZ Reference Studio soll eine zentrale Oberfläche zur Erstellung konsistenter KI-Bilder werden.

Der wichtigste Anwendungsfall ist die Kombination mehrerer unabhängiger Referenzbilder zu einer gemeinsamen Szene.

Beispiel:

- Referenz 1: Ein Raum mit einer bestimmten Couch.
- Referenz 2: Ein Fernseher, der in diesem Raum platziert werden soll.
- Referenz 3: Eine Person, die auf der Couch sitzen soll.
- Referenz 4: Die Kleidung, welche die Person tragen soll.
- Referenz 5: Ein bestimmter Gegenstand, der auf dem Tisch liegen soll.
- Referenz 6: Eine bestimmte Lichtstimmung oder Kameraperspektive.

Das System soll diese Referenzen nicht nur als allgemeine Inspiration verwenden. Es soll ihre jeweiligen Eigenschaften möglichst gezielt erhalten.

Dabei müssen folgende Aspekte unterschieden werden:

- Identität einer Person
- Gesicht und Frisur
- Körperbau und charakteristische Merkmale
- Kleidung und Accessoires
- Architektur und Raumaufteilung
- Möbel und Gegenstände
- Perspektive und Bildkomposition
- Beleuchtung und Farbgestaltung

Das Studio soll einen kontrollierbaren Produktionsprozess ermöglichen, bei dem Referenzen, Szenen, Prompts, Generationen und freigegebene Ergebnisse nachvollziehbar miteinander verbunden sind.

**Wichtig:** Absolute Identitätstreue oder pixelgenaue Übernahme darf nicht versprochen werden. Das System soll stattdessen mehrere technische Verfahren kombinieren, um die Referenztreue möglichst hoch zu halten.

# 2. Verbindliche Projektentscheidungen

Diese Entscheidungen sind bereits getroffen und dürfen nicht eigenständig geändert werden.

| Bereich | Entscheidung |
|---|---|
| Fehlerkorrektur | Semi-automatisch |
| Speicherung | Studio und Produktionsprojekt |
| Ausgabeformate | 16:9 und 9:16 |
| KI-Engine | Bestehende ComfyUI-Installation bevorzugt |
| Betrieb | Lokal |
| Bedienung | Eigenständige Studio-Oberfläche |
| Qualität | Referenztreue vor Geschwindigkeit |
| Produktionsfreigabe | Durch den Benutzer |

## 2.1 Semi-automatische Fehlerkorrektur

Das System soll generierte Bilder auf mögliche Abweichungen prüfen.

Beispiele:

- Gesicht stimmt nicht mit der Charakterreferenz überein.
- Kleidung wurde verändert.
- Fernseher fehlt oder hat eine falsche Form.
- Raumaufteilung weicht von der Location-Referenz ab.
- Gegenstände wurden falsch positioniert.
- Hände oder Körperteile sind fehlerhaft.
- Bildkomposition ist für das gewünschte Ausgabeformat ungeeignet.

Das Studio soll anschließend konkrete Korrekturvorschläge präsentieren.

Der Benutzer entscheidet, welche Korrekturen durchgeführt werden.

Keine eigenständigen, unbegrenzten Generationsschleifen ohne Benutzerfreigabe.

# 3. Zwingende erste Aufgabe: System- und Umgebungsanalyse

Bevor Dateien erstellt, Abhängigkeiten installiert oder Workflows verändert werden, muss der Coding Agent eine vollständige Bestandsaufnahme durchführen.

**Der Agent darf nicht voraussetzen, dass das Projekt unter Windows erstellt wird.**

Er muss das tatsächlich verwendete System erkennen.

## 3.1 Betriebssystem erkennen

Mindestens folgende Informationen erfassen:

- Betriebssystem und Version
- Kernel-Version
- Architektur (x64, ARM64 usw.)
- Benutzerrechte
- Aktuelles Arbeitsverzeichnis
- Verfügbare Laufwerke und Speicherorte
- Freier Speicherplatz
- Verfügbare Shells und Interpreter

Unterstützte Zielsysteme:

- Windows 10/11
- Linux, insbesondere CachyOS und andere Arch-basierte Distributionen
- Weitere Linux-Distributionen, sofern die benötigten Abhängigkeiten verfügbar sind

macOS kann später ergänzt werden, muss aber nicht Bestandteil der ersten Implementierung sein.

## 3.2 Hardware erkennen

Folgende Komponenten erfassen:

- CPU-Modell
- Anzahl der CPU-Kerne und Threads
- Gesamter RAM
- GPU-Modell
- GPU-Speicher
- Treiberversion
- CUDA-Verfügbarkeit
- Vulkan-Verfügbarkeit, falls relevant
- Installierte Frameworks und deren Versionen

Insbesondere NVIDIA-GPUs müssen zuverlässig erkannt werden.

Die Software darf nicht allein aufgrund einer erkannten GPU davon ausgehen, dass CUDA oder PyTorch korrekt funktionieren.

## 3.3 Python- und Entwicklungsumgebung erkennen

Ermitteln:

- Installierte Python-Versionen
- Conda-/Miniconda-Installationen
- Vorhandene virtuelle Umgebungen
- PyTorch-Versionen
- CUDA-Build von PyTorch
- Installierte relevante Python-Pakete
- Node.js und npm, falls das Frontend diese benötigt

Vorhandene Umgebungen dürfen nicht verändert werden, nur um die Analyse durchzuführen.

## 3.4 Vorhandene ComfyUI-Installationen finden

Der Agent muss aktiv nach bestehenden ComfyUI-Installationen suchen.

Dabei berücksichtigen:

- Windows-Laufwerke
- Linux-Home-Verzeichnisse
- Bekannte Projektverzeichnisse
- Conda-Umgebungen
- Python-Virtual-Environments
- Startskripte
- ComfyUI-Konfigurationsdateien
- Custom Nodes
- Modellverzeichnisse
- Netzwerkfreigaben, sofern erreichbar

Für jede gefundene Installation erfassen:

- Installationspfad
- ComfyUI-Version und Git-Commit
- Python-Version
- Python-Umgebung
- PyTorch-Version
- CUDA-Version
- Startparameter
- API-Adresse und Port
- Custom Nodes
- Modellverzeichnisse
- Tatsächlich vorhandene Modelle
- Verfügbare VRAM- und Offloading-Konfiguration

Die vorhandene ComfyUI-Installation soll bevorzugt weiterverwendet werden.

**Keine zweite ComfyUI-Installation anlegen, bevor geprüft wurde, ob die bestehende Installation geeignet ist.**

## 3.5 ComfyUI-Kompatibilität prüfen

Der Agent muss feststellen, ob die vorhandene Installation für das Projekt geeignet ist.

Dazu gehören:

1. ComfyUI startet korrekt.
2. Die API ist erreichbar.
3. Der Status-Endpunkt liefert eine gültige Antwort.
4. Die verfügbaren Nodes können abgefragt werden.
5. Die benötigten Modelltypen werden unterstützt.
6. Die erforderlichen Custom Nodes sind vorhanden oder können sauber ergänzt werden.
7. Ein einfacher Test-Workflow kann ausgeführt werden.

Keine bestehenden Workflows oder Nodes überschreiben.

## 3.6 Analysebericht erstellen

Vor der eigentlichen Entwicklung muss ein Bericht erzeugt werden:

`reports/system_audit.md`

Zusätzlich eine maschinenlesbare Datei:

`reports/system_audit.json`

Der Bericht muss enthalten:

- Betriebssystem
- Hardware
- Python-Umgebungen
- ComfyUI-Installationen
- Modellverzeichnisse
- erkannte Modelle
- API-Status
- vorhandene Custom Nodes
- Kompatibilitätsprobleme
- fehlende Abhängigkeiten
- empfohlene technische Konfiguration

Am Ende muss eine klare Entscheidung stehen:

**A. Bestehende ComfyUI-Installation verwendbar**

**B. Bestehende Installation verwendbar, benötigt aber gezielte Ergänzungen**

**C. Bestehende Installation ungeeignet – separate Umgebung erforderlich**

Die Entscheidung muss nachvollziehbar begründet werden.

# 4. Technische Architektur

NO0BZ Reference Studio besteht aus einer eigenständigen Anwendung und einer separat betriebenen ComfyUI-Engine.

## 4.1 Grundprinzip

```text
NO0BZ Reference Studio
        |
        v
Studio Backend
        |
        +---- Reference Manager
        |
        +---- Character Manager
        |
        +---- Location Manager
        |
        +---- Object Manager
        |
        +---- Scene Builder
        |
        +---- Prompt Builder
        |
        +---- Quality Control
        |
        +---- Project Manager
        |
        v
ComfyUI API
        |
        v
KI-Modelle und Custom Nodes
        |
        v
Generierte Bilder
        |
        v
Quality Control
        |
        v
Freigabe durch Benutzer
```

## 4.2 Grundlegende Anforderungen

- ComfyUI bleibt eigenständig nutzbar.
- Das Studio kommuniziert über die offizielle ComfyUI-API.
- ComfyUI darf nicht fest in das Frontend eingebaut werden.
- Workflows werden als eigenständige JSON-Dateien verwaltet.
- Das Backend muss mehrere ComfyUI-Installationen unterstützen können.
- Die ComfyUI-Verbindung muss konfigurierbar sein.
- Verbindungsfehler müssen verständlich angezeigt werden.
- Das Studio darf ComfyUI nicht ungefragt beenden oder aktualisieren.

Das Studio soll auch dann geöffnet werden können, wenn ComfyUI momentan nicht läuft. In diesem Fall werden die Funktionen der Generierung als nicht verfügbar angezeigt.

# 5. Benutzeroberfläche – NO0BZ Reference Studio

Die Oberfläche soll modern, dunkel und übersichtlich sein.

## Design

- Dunkles Nightmare-Mode-Design
- Violette Akzentfarbe
- Klare Seitenleiste
- Große Referenzbild-Vorschauen
- Drag-and-drop
- Fortschrittsanzeigen
- Statusanzeigen für ComfyUI und Modelle
- Klare Trennung zwischen Projekten, Referenzen und Generationen

## Hauptnavigation

1. Dashboard
2. Projekte
3. Reference Manager
4. Character Manager
5. Location Manager
6. Object Manager
7. Scene Builder
8. Prompt Builder
9. Generation Manager
10. Quality Control
11. Version Manager
12. Einstellungen

## Dashboard

Anzeigen:

- Aktives Projekt
- ComfyUI-Verbindungsstatus
- erkannte GPU
- VRAM-Auslastung, sofern verfügbar
- verfügbare Modelle
- Anzahl der Referenzen
- laufende Generierungen
- letzte Ergebnisse
- offene Qualitätsprüfungen

# 6. Reference Manager

Der Reference Manager ist eine der wichtigsten Komponenten.

Er verwaltet sämtliche Referenzbilder unabhängig vom jeweiligen Workflow.

Jede Referenz erhält eine eindeutige ID.

Beispiele:

- LOC-001 – Wohnzimmer
- CHAR-001 – Hauptcharakter
- OUTFIT-001 – Kleidung
- OBJ-001 – Fernseher
- PROP-001 – Accessoire
- LIGHT-001 – Lichtstimmung

## 6.1 Referenzinformationen

Jede Referenz soll folgende Informationen besitzen:

- ID
- Name
- Kategorie
- Bilddatei
- Beschreibung
- Tags
- Erstellungsdatum
- Zugeordnete Projekte
- Zugeordnete Szenen
- Referenzgewicht bzw. Priorität
- Benutzerdefinierte Notizen

## 6.2 Referenzrollen

Eine Referenz muss eine klare Aufgabe im Bild erhalten.

Beispiele:

| Referenz | Rolle |
|---|---|
| Wohnzimmer | Location und Architektur |
| Fernseher | Objekt und Form |
| Person | Charakteridentität |
| Kleidungsbild | Outfit |
| Lampe | Requisite |
| Lichtreferenz | Beleuchtung |

Das System darf die Referenzen nicht einfach unstrukturiert an das Modell weiterreichen.

Es muss ein Konzept für die jeweilige Bildkomposition erzeugen.

## 6.3 Referenzschutz

Das System soll für jede Referenz definieren können, welche Eigenschaften erhalten bleiben sollen.

Beispiele:

**Charakter:**
- Gesicht
- Frisur
- Identität
- Körpermerkmale

**Kleidung:**
- Schnitt
- Farbe
- Muster
- Material
- Accessoires

**Location:**
- Architektur
- Möbel
- Raumaufteilung
- Perspektive

**Objekt:**
- Form
- Proportionen
- Farbe
- Details

Diese Vorgaben werden als Reference Locks bezeichnet.

Reference Locks sind technische Kontrollvorgaben, keine Garantie. Wo erforderlich, müssen Masken, Inpainting und gezielte Korrekturen eingesetzt werden.

# 7. Character Manager

Charaktere müssen unabhängig von einzelnen Szenen verwaltet werden.

Ein Charakter kann mehrere Outfits besitzen.

Beispiel:

```text
CHAR-001
  |
  +-- Identität
  |     +-- Gesicht
  |     +-- Frisur
  |     +-- Körpermerkmale
  |
  +-- OUTFIT-001
  |
  +-- OUTFIT-002
  |
  +-- OUTFIT-003
```

Jeder Charakter soll mehrere Referenzbilder besitzen können.

Das Studio soll später Charakter-LoRAs unterstützen können.

LoRAs dürfen allerdings nicht Voraussetzung für die erste funktionsfähige Version sein.

# 8. Location Manager

Locations werden ebenfalls unabhängig von Szenen verwaltet.

Jede Location kann enthalten:

- Master-Referenz
- weitere Perspektiven
- Detailaufnahmen
- Möbel
- Beleuchtungsreferenzen
- Raumaufteilung
- Beschreibung
- Tags

Das System soll erkennen können, wenn mehrere Szenen dieselbe Location verwenden.

Ziel ist eine möglichst hohe visuelle Kontinuität.

# 9. Object Manager

Objekte und Requisiten erhalten eigene Referenzdatensätze.

Beispiele:

- Fernseher
- Sofa
- Tisch
- Fahrzeug
- Werkzeug
- Tasche
- Musikinstrument

Ein Objekt soll in mehreren Szenen wiederverwendbar sein.

Dabei sollen Form, Farbe und charakteristische Details möglichst erhalten bleiben.

# 10. Scene Builder

Der Scene Builder verbindet die Referenzen zu einer konkreten Szene.

Der Benutzer wählt:

- Location
- Charaktere
- Outfits
- Objekte
- Requisiten
- Lichtstimmung
- Kameraperspektive
- Bildkomposition
- Ausgabeformat

Anschließend erstellt das System eine strukturierte Szenenbeschreibung.

Beispiel:

```text
SCENE-001

LOCATION:
LOC-001

CHARACTERS:
CHAR-001

OUTFIT:
OUTFIT-001

OBJECTS:
OBJ-001

PROPS:
PROP-001

COMPOSITION:
Person sitzt mittig auf der Couch.
Fernseher steht rechts im Raum.

CAMERA:
Eye-level, medium-wide shot.

LIGHTING:
Soft cinematic indoor lighting.

OUTPUT:
16:9 und 9:16
```

Die Szenenbeschreibung muss unabhängig vom verwendeten KI-Modell gespeichert werden.

# 11. Prompt Builder

Der Prompt Builder übersetzt die Szenenbeschreibung in modellspezifische Eingaben.

Er soll nicht einfach einen einzigen langen Prompt generieren.

Stattdessen werden getrennte Informationen verwaltet:

- Szenenbeschreibung
- Referenzzuordnungen
- Charakterbeschreibung
- Objektbeschreibung
- Kamerabeschreibung
- Lichtbeschreibung
- Komposition
- Negative Constraints
- Modellparameter

Die eigentliche Übersetzung erfolgt über modellspezifische Workflow-Templates.

Dadurch kann später zwischen FLUX.2, Qwen-Image-Edit und weiteren Modellen gewechselt werden, ohne das gesamte Projekt neu entwickeln zu müssen.

# 12. KI-Modelle und Workflows

Die Modellintegration muss modular aufgebaut sein.

## 12.1 Erstes Zielmodell: FLUX.2 Klein 4B

Dieses Modell soll als erster technischer Einstieg geprüft werden.

Begründung:

- Bereits vorhandene lokale Modellbasis prüfen.
- Vergleichsweise kompakter als größere Edit-Modelle.
- Eignet sich für erste Multi-Reference- und Editing-Tests.
- Gute Grundlage für einen funktionierenden Prototyp.

Vorhandene Modellgewichte müssen wiederverwendet werden, sofern sie kompatibel sind.

## 12.2 Qualitätsmodell: Qwen-Image-Edit-2511

Dieses Modell soll als mögliche zweite Engine untersucht werden.

Ziel:

- komplexere Bildbearbeitung
- stärkere Referenzverarbeitung
- gezielte Bildänderungen
- hochwertige Editierprozesse

Die tatsächliche Nutzbarkeit hängt von GPU, VRAM, Offloading und ComfyUI-Unterstützung ab.

Der Agent muss die Anforderungen vor einer Installation überprüfen.

## 12.3 Workflow-System

Workflows werden getrennt gespeichert:

```text
workflows/
  flux2/
    multi_reference.json
    inpainting.json
    refinement.json

  qwen/
    multi_reference.json
    image_edit.json
    refinement.json
```

Die Namen sind zunächst Zielstruktur. Der Agent muss die tatsächliche technische Umsetzbarkeit überprüfen und darf keine nicht existierenden Nodes oder Workflow-Dateien voraussetzen.

Jeder Workflow benötigt:

- eindeutige ID
- Modellzuordnung
- Versionsnummer
- benötigte Nodes
- benötigte Modelle
- Eingabeparameter
- Ausgabeparameter
- Fehlerbehandlung

# 13. Generation Manager

Der Generation Manager verwaltet sämtliche Generierungen.

Anforderungen:

- Generierungsauftrag erstellen
- Referenzen übergeben
- Workflow auswählen
- Fortschritt anzeigen
- ComfyUI-Job-ID speichern
- Ergebnisse automatisch registrieren
- Fehler protokollieren
- Wiederholungen ermöglichen
- Generationen vergleichen
- Versionen verwalten

Eine Generation darf nicht verloren gehen, wenn die Studio-Oberfläche geschlossen wird.

Der Backend-Prozess muss den Status laufender Jobs nachvollziehbar speichern.

# 14. Quality Control

Nach jeder Generierung soll eine Qualitätsprüfung erfolgen.

## Prüfbereiche

1. Charakteridentität
2. Gesicht
3. Frisur
4. Kleidung
5. Location
6. Objekte
7. Bildkomposition
8. Bildfehler
9. Ausgabeformat

Das System soll erkannte Probleme mit der jeweiligen Referenz vergleichen.

Beispiel:

```text
QUALITY CHECK

CHAR-001
Status: Abweichung erkannt

OUTFIT-001
Status: Vermutlich korrekt

LOC-001
Status: Abweichung erkannt

OBJ-001
Status: Korrekt

Vorschlag:
Location durch gezieltes Inpainting korrigieren.
Charakterbereich unverändert lassen.
```

## Semi-automatischer Korrekturprozess

1. Bild wird generiert.
2. Quality Control analysiert das Ergebnis.
3. Probleme werden angezeigt.
4. Das System schlägt konkrete Korrekturen vor.
5. Benutzer bestätigt oder verwirft den Vorschlag.
6. Korrekturworkflow wird ausgeführt.
7. Neues Ergebnis wird mit der vorherigen Version verglichen.

Keine automatische Freigabe.

Keine unkontrollierten Korrekturschleifen.

# 15. Ausgabeformate

Jede Szene soll sowohl im Format 16:9 als auch 9:16 produziert werden können.

Wichtig:

Die Hochkantversion darf nicht einfach aus der Querformatversion herausgeschnitten werden, wenn dadurch wichtige Bildinformationen verloren gehen.

Das System soll für jedes Format eine eigene Kompositionsplanung ermöglichen.

Beispiel:

**16:9**
- breitere Raumdarstellung
- mehr Umgebung
- horizontale Bildkomposition

**9:16**
- vertikale Bildkomposition
- Charakter und Hauptobjekt im relevanten Bildbereich
- angepasste Kamera- und Objektpositionierung

Beide Varianten müssen dieselben Charaktere, Outfits, Locations und Objekte verwenden.

# 16. Projekt- und Speicherverwaltung

Die Speicherung erfolgt sowohl zentral im Reference Studio als auch im jeweiligen Produktionsprojekt.

## Zentrale Studio-Verwaltung

Vorgesehene Struktur:

```text
NO0BZ_Reference_Studio/
  app/
    backend/
    frontend/

  core/
    system_detection/
    comfyui_connector/
    reference_manager/
    character_manager/
    location_manager/
    object_manager/
    scene_builder/
    prompt_builder/
    generation_manager/
    quality_control/
    project_manager/

  workflows/
    flux2/
    qwen/

  models/
    model_inventory.json

  projects/
    PROJECT-001/
      project.json
      references/
      scenes/
      generations/
      approved/
      exports/

  reports/
    system_audit.md
    system_audit.json

  logs/
  config/
  scripts/
```

Der tatsächliche Speicherort wird erst nach der Systemanalyse festgelegt.

## Produktionsprojekt-Integration

Wenn ein Produktionsprojekt mit dem Studio verbunden wird, muss es als Zielordner registriert werden können.

Beispiel:

```text
Produktionsprojekt/
  reference_studio/
    references/
    scenes/
    generations/
    approved/
    exports/
```

Die genaue Unterordnerstruktur muss konfigurierbar sein.

Das Studio soll nicht ungefragt bestehende Dateien überschreiben.

## Synchronisation

- Referenzen werden zentral verwaltet.
- Produktionsprojekte erhalten die zugehörigen Daten.
- Generierte Bilder werden beiden Systemen zugeordnet.
- Freigegebene Bilder werden eindeutig markiert.
- Jede Datei erhält nachvollziehbare Metadaten.
- Doppelte Dateien sollen möglichst vermieden werden.

Bevorzugt werden sichere Kopier- oder Verknüpfungsstrategien mit Prüfsummen und nachvollziehbaren Pfaden.

# 17. Technische Qualitätsanforderungen

Die Anwendung soll modular, wartbar und erweiterbar entwickelt werden.

Verbindliche Anforderungen:

- Klare Trennung zwischen Frontend und Backend.
- Keine fest codierten Installationspfade.
- Keine fest codierten GPU-Modelle.
- Keine fest codierten ComfyUI-Ports.
- Keine unnötigen Abhängigkeiten.
- Konfigurationsdateien für Systempfade.
- Fehlerprotokollierung.
- Wiederherstellbare Projektzustände.
- Sichere Speicherung von Projektinformationen.
- Keine ungefragten Systemänderungen.
- Keine stillen Downloads.
- Keine versteckten Installationsprozesse.

Das Projekt muss auf dem tatsächlich erkannten Betriebssystem laufen können.

# 18. Start-, Update- und Diagnosefunktionen

Der Benutzer möchte jederzeit erkennen können, was das System gerade macht.

Deshalb müssen alle Start- und Updatevorgänge sichtbar sein.

Es dürfen keine stillen Hintergrundinstallationen stattfinden.

## Benötigte Skripte

Windows:

- `start_studio.bat`
- `stop_studio.bat`
- `update_studio.bat`
- `diagnose_studio.bat`

Linux:

- `start_studio.sh`
- `stop_studio.sh`
- `update_studio.sh`
- `diagnose_studio.sh`

Die Skripte müssen vom erkannten Betriebssystem abhängig erstellt werden.

Sie müssen:

- verständliche Statusmeldungen ausgeben
- Fehler sichtbar anzeigen
- Exit-Codes korrekt behandeln
- keine bestehende ComfyUI-Installation ungefragt starten oder stoppen
- das Studio in einer eigenen Umgebung betreiben
- bei fehlenden Voraussetzungen verständliche Hinweise liefern

ComfyUI muss separat startbar bleiben.

# 19. Entwicklungsphasen

Die Entwicklung erfolgt in klar definierten Phasen.

## Phase 1 – Systemanalyse und Bestandsaufnahme

Ziele:

- Betriebssystem erkennen
- Hardware erfassen
- Python-Umgebungen erkennen
- vorhandene ComfyUI-Installationen finden
- Modellverzeichnisse untersuchen
- Custom Nodes erfassen
- API-Verfügbarkeit prüfen
- Kompatibilität bewerten
- technische Architektur festlegen

Ergebnisse:

- system_audit.md
- system_audit.json
- model_inventory.json
- comfyui_inventory.json
- architecture.md
- Implementierungsempfehlung

**Keine Installation und keine Änderungen an bestehenden Umgebungen ohne Freigabe.**

## Phase 2 – Multi-Reference Engine

Ziele:

- ComfyUI-Anbindung
- erste funktionierende Multi-Reference-Workflows
- Referenzübergabe
- Bildgenerierung
- Inpainting
- Refinement
- Ergebnisverwaltung

Ergebnis:

Ein technisch funktionierender Prototyp, der mehrere Referenzen kontrolliert in einer Szene verwenden kann.

## Phase 3 – Reference Studio Oberfläche

Ziele:

- Dashboard
- Reference Manager
- Character Manager
- Location Manager
- Object Manager
- Scene Builder
- Prompt Builder
- Generation Manager

Ergebnis:

Eine bedienbare lokale Studio-Anwendung.

## Phase 4 – Quality Control

Ziele:

- Referenzvergleiche
- Abweichungserkennung
- Korrekturvorschläge
- manuelle Freigabe
- gezielte Korrekturworkflows
- Versionsvergleich

Ergebnis:

Ein kontrollierter Produktionsprozess mit semi-automatischer Fehlerkorrektur.

## Phase 5 – Produktionsintegration

Ziele:

- Verbindung mit NO0BZ-Produktionsprojekten
- zentrale Referenzverwaltung
- Synchronisation
- Freigabeordner
- 16:9- und 9:16-Ausgabe
- Export und Archivierung

Ergebnis:

NO0BZ Reference Studio ist in den Produktionsworkflow integriert.

## Phase 6 – Erweiterungen

Mögliche spätere Funktionen:

- Charakter-LoRAs
- automatische Charaktererkennung
- Gesichtseinbettungen und Ähnlichkeitsprüfung
- zusätzliche Bildmodelle
- erweiterte Maskierungsfunktionen
- automatische Szenenvarianten
- Batch-Generierung
- Integration in NO0BZ Production Studio

# 20. Arbeitsregeln für den Coding Agenten

Diese Regeln sind verbindlich.

1. Beginne immer mit der Analyse des tatsächlich verwendeten Systems.
2. Erfinde keine Pfade, Versionen oder vorhandenen Modelle.
3. Suche aktiv nach vorhandenen ComfyUI-Installationen.
4. Prüfe, ob die vorhandene Installation wiederverwendet werden kann.
5. Erstelle keine unnötige zweite ComfyUI-Installation.
6. Verändere keine bestehenden Python- oder Conda-Umgebungen ohne Freigabe.
7. Führe keine ungefragten Updates durch.
8. Lade keine bereits vorhandenen Modelle erneut herunter.
9. Verwende vorhandene Modellordner, wenn sie kompatibel sind.
10. Halte die bestehende ComfyUI-Installation unabhängig nutzbar.
11. Erstelle vollständige Dateien statt unvollständiger Codefragmente.
12. Erkläre vor jeder größeren Änderung, was geändert wird und warum.
13. Dokumentiere alle Installationen und Änderungen.
14. Führe nach jedem Entwicklungsschritt einen Funktionstest durch.
15. Arbeite phasenweise und überspringe keine Abnahmekriterien.
16. Erstelle sichtbare Start-, Update- und Diagnoseskripte.
17. Bevorzuge Stabilität und Bildqualität vor Geschwindigkeit.
18. Keine unbegrenzten automatischen Generierungs- oder Korrekturschleifen.
19. Keine automatische Freigabe generierter Bilder.
20. Behandle Referenzbilder und Produktionsdateien als wertvolle Originaldaten.

Der Agent soll nach jeder Phase einen kurzen Bericht mit folgenden Informationen erstellen:

- Was wurde untersucht oder implementiert?
- Welche Dateien wurden erstellt oder geändert?
- Welche Tests wurden durchgeführt?
- Was funktioniert?
- Welche Probleme bestehen?
- Welche Entscheidungen werden vom Benutzer benötigt?
- Was ist der nächste konkrete Schritt?

# 21. Abnahmekriterien

Das Projekt gilt nicht bereits dann als funktionsfähig, wenn lediglich eine Oberfläche angezeigt wird.

Die wichtigsten Abnahmekriterien sind:

**System**
- Betriebssystem und Hardware werden korrekt erkannt.
- Bestehende ComfyUI-Installationen werden gefunden.
- Die gewählte ComfyUI-API ist erreichbar.
- Bestehende Installationen bleiben unverändert.

**Referenzen**
- Mehrere Referenzbilder können importiert werden.
- Referenzen können Rollen zugewiesen werden.
- Charaktere, Locations und Objekte können separat verwaltet werden.
- Referenzen können mehreren Szenen zugeordnet werden.

**Generierung**
- Ein echter Multi-Reference-Workflow funktioniert.
- Die Ergebnisse werden automatisch gespeichert.
- Die verwendeten Referenzen und Workflow-Versionen sind nachvollziehbar.
- 16:9 und 9:16 können getrennt geplant und erzeugt werden.

**Quality Control**
- Ergebnisse können mit den Referenzen verglichen werden.
- Abweichungen werden angezeigt.
- Korrekturvorschläge können erstellt werden.
- Der Benutzer muss Korrekturen bestätigen.

**Speicherung**
- Zentrale Studio-Verwaltung funktioniert.
- Produktionsprojekte können verbunden werden.
- Ergebnisse werden beiden Speicherorten korrekt zugeordnet.
- Bestehende Produktionsdateien werden nicht überschrieben.

---

# 22. Erste konkrete Arbeitsanweisung

Beginne ausschließlich mit Phase 1.

Führe eine vollständige, nicht-invasive Bestandsaufnahme des aktuellen Systems durch.

Prüfe insbesondere:

1. Auf welchem Betriebssystem wird der Coding Agent ausgeführt?
2. Welche Hardware steht zur Verfügung?
3. Welche Python- und Conda-Umgebungen existieren?
4. Wo befinden sich vorhandene ComfyUI-Installationen?
5. Welche davon ist tatsächlich funktionsfähig?
6. Welche Modellverzeichnisse sind vorhanden?
7. Welche benötigten Modelle sind bereits verfügbar?
8. Welche Custom Nodes sind installiert?
9. Welche Multi-Reference-Workflows sind mit der vorhandenen Installation realistisch umsetzbar?
10. Welche Anpassungen sind notwendig?

Erstelle anschließend alle Phase-1-Berichte und eine konkrete technische Implementierungsempfehlung.

**Warte anschließend auf die Freigabe des Benutzers, bevor du Installationen, Updates, Modell-Downloads oder Änderungen an bestehenden Umgebungen durchführst.**

Das Ziel ist nicht, möglichst schnell eine neue Installation zu erzeugen. Das Ziel ist, auf Basis der tatsächlich vorhandenen Infrastruktur ein stabiles, hochwertiges und langfristig erweiterbares NO0BZ Reference Studio aufzubauen.
