# Ideen-Sammlung

Entstanden im Chat „Ideen Sammlung“ (CachyOS, 2026-11-29). Noch nichts davon ist umgesetzt oder verbindlich.
Verbindliche Projektentscheidungen stehen weiterhin im Übergabedokument und in `PROJECT_STATUS.md`.

## Hinweise für die Umsetzung in Phase 3 (für den Entwicklungs-Chat)
**Status: teilweise umgesetzt (2026-11-30):** Modulare Oberfläche (Modul-Register `modules/`, Navigation aus `GET /api/modules`, Commits 2026787, 4929a2f), Altersmodi technisch getrennt (`content_policy.py`, Commits 7657bad, 8f28556, 3ca11e4, Doku `docs/CONTENT_POLICY.md`), Alter/Herkunft in Karten, Hinweise im UI (4c87bd7). **Abweichung von der Vorgabe (Entscheidung des Benutzers, "mittlere Variante"):** Der NSFW-Schalter `nsfw_real_photos` wurde wieder entfernt; mit Foto-Referenzen realer Personen gibt es nie Erwachsenen-Inhalt, Erwachsenen-Inhalt nur für erfundene Erwachsene mit Karte. Nicht gebaut (wie vorgegeben): Live-Verifikation, Geheimmodus. Charakter-Editor selbst: noch nicht gebaut.
- Oberfläche modular bauen, damit das Charakter-Modul (Idee 1, 1b) später einhängbar ist.
- **~~NSFW-Schalter für Foto-Referenzen~~ verworfen (2026-11-30, Entscheidung des Benutzers):** Mit Fotos realer Personen gibt es nie Erwachsenen-Inhalt, nur mit KI-erstellten (erfundenen) Erwachsenen, niemals mit Kindern. Kein Schalter, keine Konfigurationsoption; Regeln in `docs/CONTENT_POLICY.md`.
- **Nicht bauen:** Live-Verifikation des Eigentümer-Profils (erst vor einem echten Release) und keinen Geheimmodus, der NSFW für beliebige reale Gesichter freischaltet.
- Charakter-Editor mit **zwei getrennten Modi** (Entscheidung 2026-11-30, Details bei Idee 1c):
  Erwachsenen-Modus (Mindestalter 18, NSFW möglich) und Kinder-/Jugend-Modus (eigener Altersbereich, NSFW dauerhaft aus).
  Alters-Regler im Erwachsenen-Modus: festes Mindestalter 18, nicht einstellbar.
- Slider-LoRAs, MiniMax-H3-Paket und alles Weitere in dieser Datei ist **ungetestet**: erst recherchieren/testen, Downloads nur mit Freigabe,
  Tests in `docs/knowledge/modelltests.md` eintragen.

## Pflege dieser Datei
- Umgesetzte Ideen **nicht löschen**, sondern markieren: Zeile `**Status: umgesetzt (JJJJ-MM-TT, Commit <hash>)**` direkt unter der Überschrift der Idee
  und kurz sagen, wo es im Code/in der Doku steht. Teilweise Umsetzung als `**Status: teilweise umgesetzt**` mit Angabe, was noch fehlt.
- Verworfene Ideen ebenso mit `**Status: verworfen (Datum, Grund)**` markieren.
- Neue Erkenntnisse aus Tests gehören in `docs/knowledge/modelltests.md`, nicht hierher; hier nur der Verweis.
- Umgesetzte Punkte zusätzlich in `PROJECT_STATUS.md` und `CHANGELOG.md` eintragen.

## Entscheidungen des Benutzers
**Status Umbenennung: umgesetzt (2026-11-30, Commits cdf2939, ac53805)** in Texten, Oberfläche, Repository `no0bz-production-studio` und Paket `no0bz_production_studio`; offen: lokaler Ordner und Website. **Downloads: Katalog umgesetzt** (Commit 9246ae3, `workflows/models_catalog.json`, Oberfläche Einstellungen → Modelle). **NSFW:** erwünscht nur für erfundene Erwachsene ("mittlere Variante", 2026-11-30); der Schalter für Fotos realer Personen wurde entfernt.
- Umbenennung des Projekts in **no0bz Production Studio** (Dach mit Modulen Reference, Character, später Video).
  Umsetzung (Repo, Doku, Website-Texte) erst nach ausdrücklicher Freigabe. Das Python-Paket `no0bz_studio` ist bereits neutral.
- Download zusätzlicher Modelle/LoRAs ist grundsätzlich erwünscht, wenn eine Funktion es braucht
  (weiterhin Freigabe für große Downloads gemäß CLAUDE.md, Ablage ohne Doppelungen).
- NSFW ist ausdrücklich gewünscht (lokal, nur erwachsene Charaktere).

## Idee 1: Charakter-Modul (Killer-Feature)
**Status: teilweise umgesetzt (2026-11-30):** Modul-Gerüst (`modules/character.py`, `character_youth.py`, Status "kommt"), Karten mit Alter und Herkunft, Gesichtsmetrik und Gesichts-Korrektur (Commit 03d4971). Fehlt: Editor mit Presets und Varianten-Runden, Slider-LoRAs, Referenzpaket für Ref2Video.
Zwei Einstiege:
1. Reale Personen als Referenz hochladen -> Vorschläge -> Auswahl.
2. Charakter-Editor im Stil von Videospielen (Nioh 2, Black Desert, Dragon's Dogma 2, Baldur's Gate 3, Cyberpunk 2077).

Ergebnis: automatisch ein Charakterbogen/Referenzpaket, optimiert für Ref2Video mit MiniMax H3.

Technische Einschätzung:
- Kein Echtzeit-Editor wie im Spiel; jede Änderung ist ein neuer Generierungslauf.
- Auswahlverfahren: 4–6 Varianten, Auswahl, daraus neue Varianten, bis der Charakter passt.
- Kategorien mit Presets und Stufen (Gesicht, Haare, Haut, Alter, Körperbau, Outfit, Make-up, Tattoos).
- Regler über **Slider-LoRAs** (LoRA-Stärke als Wert, z. B. Alter) mit fester Seed pro Auswahlrunde. Verfügbarkeit
  und Kompatibilität mit den eingesetzten Modellen (Qwen-Edit, Flux.2 Klein) muss erst recherchiert werden.
- Freigegebene Zwischenstände werden fixiert (Gesichtsmetrik aus `docs/QC_FACE.md`); Freigabe durch den Benutzer bleibt Pflicht.
- NSFW-Regel: Referenzen realer Personen und NSFW-Funktionen werden technisch getrennt (keine Kombination).
- Paketinhalt für MiniMax H3 (Frontal, Profil, Dreiviertel, Ganzkörper, Gesicht-Closeup, Outfit-Varianten, neutraler Hintergrund)
  erst festlegen, nachdem die Anforderungen von Ref2Video (Anzahl, Format, Auflösung) nachgelesen wurden.

### Idee 1b: „Ich als virtueller Charakter“ (Selbst-Avatar-Modus, 2026-11-30)
**Status: teilweise umgesetzt (2026-11-30):** Grundregeln über Karten (Herkunft, Alter) und `docs/CONTENT_POLICY.md`; NSFW mit Fotos realer Personen entfällt ganz (Entscheidung "mittlere Variante", der Schalter wurde entfernt, damit auch der Eigentümer-Profil-Weg). Fehlt: Eingabe-Modi Schnell/Genau, Ähnlichkeitswähler, Stilwahl, Foto-Anleitung.
Der Benutzer lädt eigene Fotos hoch und macht daraus einen virtuellen Charakter (Einstieg 1 des Charakter-Moduls, mit eigener Person als Referenz).
Gedanken dazu (noch nicht geprüft/getestet):
- Wähler „Ähnlichkeit“: von „inspiriert von mir“ (stilisiert, freier) bis „digitaler Zwilling“ (nah am Gesicht). Die vorhandene
  Gesichtsmetrik (`docs/QC_FACE.md`) kann dafür Zielbereiche liefern, z. B. als Anzeige im Editor.
- Stil wählbar: realistisch, Spielcharakter, Anime/Comic, Puppe (wie Reggae Puppets).
- Aufnahmehinweise für die Fotos (Frontal, Profil, Dreiviertel, Ganzkörper, gleichmäßiges Licht), da Qualität der Referenzen das Ergebnis bestimmt.
- Alles lokal, keine Cloud für die Fotos. Fotos des Benutzers sind Originaldaten, nie überschreiben.
- Entscheidung des Benutzers (2026-11-30): NSFW soll auch für den Selbst-Avatar möglich sein.
  Umsetzung nur als **Eigentümer-Profil** (Vorschlag, noch nicht umgesetzt): einmalige Einrichtung für den Benutzer selbst
  (Bestätigung „erwachsen, eigene Person“, Verifikation per Live-Aufnahme/Gesichtsvergleich gegen die hochgeladenen Fotos).
  NSFW ist nur für das verifizierte Eigentümer-Profil freigeschaltet, nicht für beliebige hochgeladene Gesichter.
  Fotos anderer realer Personen bleiben ohne NSFW. Alles lokal, keine Cloud.
- Verifikation des Eigentümer-Profils (Entwurf, nicht gebaut; Details der Gesichtsmetrik vorher in `docs/QC_FACE.md` prüfen):
  - Einrichtung einmalig: Bestätigung (erwachsen, eigene Person), Webcam-Live-Aufnahme mit zufälligen Aufgaben
    (z. B. Kopfdrehung, angezeigter Zahlencode), Gesichtsvergleich Live-Bilder gegen hochgeladene Fotos.
  - Gespeichert wird nur der Gesichts-Fingerabdruck, lokal und nicht versioniert (wie `config/local.toml`).
  - Betrieb: Bei jedem NSFW-Auftrag mit Foto-Referenz Vergleich mit dem Eigentümer-Profil; bei Abweichung bleibt NSFW gesperrt.
    Schwellenwerte an eigenen Fotos messen. Profiländerung nur mit erneuter Live-Aufnahme.
  - Grenzen: kein Schutz gegen gezielte Angriffe (Zugriff auf den Rechner, eingespieltes Fake-Video); Fehlalarme bei starker Stilisierung möglich;
    braucht Webcam und Oberfläche, also frühestens Phase 3 (davor nur einfache Kommandozeilen-Variante). Reine Klick-Bestätigung ohne Webcam wurde verworfen (zu schwach).
- **Überholt (2026-11-30, „mittlere Variante“):** Der Eigentümer-Profil-Weg und der Foto-Schalter in diesem Abschnitt entfallen; mit Fotos realer Personen (auch eigenen) gibt es nie Erwachsenen-Inhalt. Die folgenden Zeilen bleiben als Verlauf stehen.
- Entscheidung des Benutzers (2026-11-30): Die Live-Verifikation wird erst vor einem echten Release gebaut, nicht in der Testphase.
  Bis dahin gilt ein einfacher Schalter in `config/local.toml` (nicht versioniert): NSFW für Foto-Referenzen realer Personen
  ist **standardmäßig aus**; der Benutzer schaltet ihn auf seinem eigenen Rechner ein. In Testversionen für andere bleibt er aus.
  Erfundene Charaktere haben NSFW in jeder Version.
- Ein Cheat-/Geheimmodus, der NSFW für beliebige reale Gesichter freischaltet, wird nicht gebaut. Für erfundene Charaktere ist NSFW ohnehin frei; optional globaler Erwachsenen-Schalter dafür.
- Eingabe: ein einzelnes Gesichtsfoto genügt (Modus „Schnell“); Profil, Körper und weitere Ansichten werden erzeugt, der Körperbau
  wird über Auswahl/Slider festgelegt. Erwartung: Ähnlichkeit in Profilansicht und Körperbau geringer als mit vollständiger Foto-Anleitung (Modus „Genau“).
- Foto-Anleitung mit Beispielbildern für jede Pose/jedes Lichtbeispiel, erzeugt mit ComfyUI aus erfundenen Beispielpersonen (keine realen Personen).

### Idee 1c: Kinder-/Jugend-Charaktere (SFW) im Editor (2026-11-30)
**Status: teilweise umgesetzt (2026-11-30):** technische Trennung im Backend (Altersmodus aus der Karte, Richtlinie `sfw_only`, nur `youth_safe`-Workflows, Herkunft ausdrücklich "erfunden", Sperren gegen sexuelle Begriffe/Badebekleidung mit Hinweisen auf Minderjährige; Commits 7657bad, 8f28556, 3ca11e4). **Editor und vier geprüfte `youth_safe`-Workflows gebaut (2026-12-01, Illustration und Foto-Stil, siehe `docs/CHARAKTER_EDITOR.md`).**
Für Familiengeschichten, Märchen, Animation. Umgesetzt (Stand siehe oben).
- Zwei getrennte Modi; der **Altersbereich bestimmt den Modus**, nicht umgekehrt. Kein fließender Übergang von Kind zu Erwachsen mit NSFW.
- Im Kinder-/Jugend-Modus ist NSFW **dauerhaft aus** (kein Schalter): NSFW-Modelle und -LoRAs werden in diesen Workflows nicht geladen,
  Prompts werden zusätzlich gefiltert. Ein reiner Textauftrag an das Modell reicht als Schutz nicht.
- Nur erfundene Charaktere; keine Fotos realer Kinder als Referenz.
- Slider-LoRAs für Alter dürfen den Altersbereich des jeweiligen Modus nicht verlassen.

## Idee 2: Videoeditor (weite Zukunft)
Eingebauter KI-Videoeditor; Backend (Generierung, Clips) wäre teilweise vorhanden. Vormerken für Phase 6, nicht planen.

### Recherche OpenShot (2026-12-10, nur gelesen; Entscheidung: OpenShot-Anbindung verworfen)
- OpenShot 4.3 (openshot-qt, GPL-3) spricht einen ComfyUI-Server über HTTP und Websocket an (Einstellung „ComfyUI URL“, `src/classes/comfy_client.py`).
  25 feste API-Workflow-Vorlagen liegen in `src/comfyui/*.json`. OpenShot erkennt Ein- und Ausgabe-Nodes am Typ (LoadImage/LoadVideo/SaveVideo …),
  setzt die Datei und den Prompt ein und importiert das Ergebnis als neue Datei ins Projekt. Aufrufbar ist das über Kontextmenüs („Create with AI“, „Enhance with AI“).
- Modelle: SDXL Base und Refiner (txt2img/img2img), Wan 2.2 TI2V 5B und umt5-xxl fp8 (Text/Bild zu Video), Wan 2.1 VACE 1.3B (Video zu Video), SAM2.1
  (Objekte maskieren, weichzeichnen, hervorheben), RealESRGAN x4 (Upscale), RIFE 4.7 (Zwischenbilder), Whisper large-v3/medium (Untertitel als SRT), TransNetV2 (Szenenschnitte),
  Stable Audio Open und ACE-Step 1.5 (Audio/Musik), Depth/Lineart über controlnet_aux.
- Custom Nodes: controlnet_aux, Frame-Interpolation, VideoHelperSuite, Video-Segmentation, Whisper, OpenShot-ComfyUI. OpenShot empfiehlt mindestens 12 GB VRAM und 64 GB RAM;
  laut OpenShot-Doku reichen 8 GB VRAM nicht.
- Lokal vorhanden (Projekt-ComfyUI plus MiniMax-Modellordner): nur controlnet_aux, Frame-Interpolation (rife49 statt rife47) und RealESRGAN x2 statt x4. Alles andere fehlt.
- **Was davon für uns interessant ist** (alles nur Ideen, nichts geladen; vor Tests `docs/knowledge/modelltests.md` prüfen, Downloads freigabepflichtig):
  - **Untertitel per Whisper:** Aus der Tonspur eines Clips oder Songs eine SRT-Datei erzeugen, die mit an Resolve übergeben wird. Für Musikvideos auch als Liedtext mit Zeitstempeln
    für den Schnitt nutzbar. Läuft auch ohne ComfyUI (z. B. faster-whisper); medium reicht vermutlich auf 8 GB.
  - **Szenenschnitt-Erkennung (TransNetV2):** erkennt Schnitte in fertigen oder fremden Videos. Nutzen: lange Clips automatisch in Einzelszenen zerlegen,
    Referenzbilder aus Videos ziehen (je Szene ein Standbild als Location-/Charakter-Referenz).
  - **Zwischenbilder (RIFE):** Clips flüssiger machen oder verlangsamen (2x/4x), z. B. 16-fps-Videomodelle auf 32 fps. Haben wir schon (Frame-Interpolation mit rife49), also sofort testbar.
  - **Video-Upscale (RealESRGAN Bild für Bild):** einfacher als SeedVR2, dafür weniger zeitlich stabil. Wir haben RealESRGAN x2. Vergleich mit SeedVR2 an einem Testclip.
  - **Masken im Video (SAM2.1 mit Klickpunkten):** Objekt oder Person per Klick über den ganzen Clip verfolgen, dann weichzeichnen, hervorheben oder als Maske für
    Video-Korrekturen nutzen. Passt zu unserer Segment-Korrektur bei Bildern (dort schon per Klick). Braucht SAM2-Nodes und -Modelle (klein bis mittel).
  - **Tiefen-/Linienbilder aus Video (controlnet_aux):** als Steuerung für Video-zu-Video (Bewegung übernehmen, Stil ändern). controlnet_aux ist installiert.
  - **Video zu Video mit Wan 2.1 VACE 1.3B:** klein genug für 8 GB; Stil- oder Figurenwechsel in einem vorhandenen Clip. Zu prüfen gegen unsere vorhandene Video-Umgebung.
  - **Musik/Audio (ACE-Step 1.5, Stable Audio Open):** Platzhaltermusik oder Geräusche für Entwürfe. Niedrige Priorität.
  - **Bedienidee:** KI-Werkzeuge direkt im Rechtsklick-Menü einer Datei („Mit KI verbessern …“), passend nach Dateityp (Bild, Video, Audio) gefiltert. Ergebnis wird immer
    eine neue Datei mit fortlaufender Nummer, das Original bleibt unverändert. Das passt zu unseren Regeln (Originale nie überschreiben, alles behalten).
  - **Technik:** OpenShot erkennt Ein- und Ausgänge eines Workflows automatisch am Node-Typ, statt sie pro Workflow fest einzutragen. Könnte das Einbinden neuer Workflows
    in unsere Engine vereinfachen. Außerdem passt OpenShot die SAM2-Stapelgröße an Auflösung und Speicher an (gegen Speicherfehler bei langen Clips).

### Übergabe an DaVinci Resolve Studio (Idee, 2026-12-10)
**Entscheidung des Benutzers (2026-12-10):** Mit Weg A (Timeline-Datei) beginnen, Weg B (Scripting-API) später als Komfort-Knopf ergänzen.Statt eines eigenen Editors: Knopf „An Resolve übergeben“ für freigegebene Bilder und Clips einer Produktion. Lokal ist Resolve Studio 21.0.2 installiert (`/opt/resolve`).
- **Weg A, Timeline-Datei (bevorzugt, ohne laufendes Resolve):** Das Studio schreibt eine OpenTimelineIO-Datei (`.otio`) oder FCPXML mit Clips, Reihenfolge,
  Bildrate und Auflösung (16:9 oder 9:16), dazu Marker und Notizen (z. B. Prompt, Seed, Kartei). In Resolve geht das über „Datei → Importieren → Timeline“.
  Läuft auch unter Windows. Für OTIO gibt es eine Python-Bibliothek (neue Abhängigkeit, freigabepflichtig); FCPXML ginge auch ohne Abhängigkeit.
- **Weg B, Scripting-API (Komfort, nur Resolve Studio):** `DaVinciResolveScript` (Python) kann ein Projekt anlegen (`CreateProject`), Medien importieren (`ImportMedia`),
  eine Timeline bauen (`CreateTimelineFromClips`/`ImportTimelineFromFile`), Marker, Clipfarben und Metadaten setzen. Resolve muss dabei laufen, und externer Zugriff muss in den
  Resolve-Einstellungen erlaubt sein (Sicherheitsfrage, nur lokal). Pfade über `RESOLVE_SCRIPT_API`/`RESOLVE_SCRIPT_LIB`, also in `config/local.toml`.
- Originaldateien werden nur verlinkt, nicht kopiert oder verändert. Noch nichts gebaut oder getestet.

## Beobachtungen aus dem Ausprobieren (2026-11-30)
Alles noch nicht umgesetzt. Anmerkungen in Klammern sind Einschätzungen, keine Entscheidungen.

Oberfläche und Betrieb
- **Prompt-Verbesserung:** Haken bei der Übersetzung. (Original, Übersetzung und verbesserte Fassung anzeigen; nichts stillschweigend ersetzen. Braucht ein LLM, z. B. Ollama.)
- **Testmodus „alle Modelle“:** Ist er aktiv, läuft jeder Auftrag mit allen verfügbaren Modellen und zählt in der Warteschlange als **ein** Auftrag.
  Mehrere Testaufträge werden nach Modell sortiert abgearbeitet, damit das Modell nicht pro Auftrag gewechselt wird.
  (Laufzeit pro Modell bis ca. 5 Minuten; Modellauswahl/Teilmenge sinnvoll. Ergebnisse können direkt in `docs/knowledge/modelltests.md` einfließen.)
- **Warteschlange:** mehrere Aufträge markieren und abbrechen; Button „alle abbrechen“.
- **Startseite:** laufende Aufträge, zuletzt erstellte Bilder, zuletzt erstellte Karteien, Statistiken (meistgenutztes Modell, schnellstes Modell,
  durchschnittliche Renderzeit, meistgenutzte Kartei), Systemauslastung (CPU, RAM, GPU, CPU-/GPU-Temperatur, Festplatte Lesen/Schreiben).
  (Statistiken brauchen ein Auftragsprotokoll, z. B. SQLite. Temperaturen sind plattformabhängig; Linux und Windows getrennt prüfen.)
- **Netzwerkzugriff:** Zugriff aus dem ganzen Netzwerk und über Tailscale. (Vorher Anmeldung/Passwort nötig, da sonst jeder im Netz Zugriff auf alle Funktionen hat;
  keine festen Ports, keine privaten IPs im Repo, nur in `config/local.toml`.)
- **Ollama-Server:** Adresse eines Ollama-Servers im Netzwerk eintragbar, nicht nur lokal. (Adresse nur in `config/local.toml`.)

Module
- **Menüpunkt „Charakter“** mit Wahl Erwachsene/Kinder innerhalb des Moduls. (Die Trennung aus Idee 1c muss technisch bleiben, nicht nur ein Umschalter in der Oberfläche.)
- **Prop-Generator und Location-Generator** als weitere Module.
- **Charakter-Editor** soll gemeinsam mit dem Benutzer in einem eigenen Arbeitsschritt angegangen werden.

Figurentreue
- Zu jedem Charakter ein **großes Datenset** (so viele Winkel und Perspektiven wie möglich) für die Gesichtsverbesserung; Figuren sollen immer wie die erstellte Figur aussehen.
  (Widerspruch zur Entscheidung 2026-11-29 „kein LoRA-Training“ prüfen: als Referenzset für Multi-Ref und Gesichtskorrektur ohne Training möglich; Training wäre eine neue Entscheidung.)
- **Recherche** auf civitaiarchive.com, Hugging Face, civitai.com und civitai.red: Workflows, LoRAs usw. für Gesichtstreue, auch für den NSFW-Teil. Downloads nur mit Freigabe.

### Entscheidungen zu den Beobachtungen (Benutzer, 2026-11-30)
**Status (2026-11-30, nach Freigabe umgesetzt):** Prompt-Verbesserung (bestand), Prop- und Location-Generator (Module `props`, `locations`), Abbrechen mehrerer Auftraege + „Alle abbrechen“, Ollama-Server im Netz (`[ollama] url`), Testmodus mit Modellauswahl, Startseite (nur Linux), Menuepunkt „Charakter“ (Erwachsene/Kinder), Netzzugriff mit Anmeldung (`docs/NETWORK.md`). **Nicht umgesetzt:** der „NSFW-Schalter fuer Foto-Referenzen in `config/local.toml`“ aus den Punkten weiter unten; er wurde mit der Entscheidung „mittlere Variante“ (Fotos realer Personen: nie Erwachsenen-Inhalt) verworfen. Charakter-Editor weiter offen.
Zur Umsetzung freigegeben (Phase 3, Entwicklungs-Chat):
- Prompt-Verbesserung (Haken bei der Übersetzung; Original, Übersetzung und verbesserte Fassung sichtbar, nichts stillschweigend ersetzen).
- Prop-Generator und Location-Generator.
- Mehrere Aufträge in der Warteschlange markieren und abbrechen, Button „alle abbrechen“.
- Ollama-Server im Netzwerk eintragbar (Adresse nur in `config/local.toml`).
- Testmodus „alle Modelle“ **mit Modellauswahl**; ein Testauftrag zählt in der Warteschlange als ein Auftrag, Aufträge nach Modell sortiert.
- Startseite mit Statistiken und Systemauslastung **zunächst nur für Linux** (Windows später).
- Menüpunkt „Charakter“ mit Wahl Erwachsene/Kinder innerhalb des Moduls (Trennung bleibt technisch, siehe Idee 1c).
- Netzwerkzugriff (lokales Netz und Tailscale) **nur mit Anmeldung**, dann mit **allen** Funktionen, auch NSFW; Zugriff auf diese Netze hat nur der Benutzer.
  (Ein NSFW-Schalter für Foto-Referenzen existiert nicht mehr, siehe oben; Erwachsenen-Inhalt nur für erfundene Erwachsene.) Keine Freigabe von Tailscale-Geräten an Dritte.
  Ports/IPs nur in `config/local.toml`.
- Charakter-Editor wird gemeinsam mit dem Benutzer in einem eigenen Arbeitsschritt gebaut.
Klarstellung Datenset: Das große Datenset pro Charakter (viele Winkel/Perspektiven) entsteht ohnehin als Paket für MiniMax H3; es steht zusätzlich der
Gesichtskorrektur als Datenbasis zur Verfügung. Kein LoRA-Training, die Entscheidung vom 2026-11-29 gilt weiter.
Recherche (civitaiarchive.com, Hugging Face, civitai.com, civitai.red): nur lesen, Downloads nur mit Freigabe der konkreten Datei, Ergebnisse unten eintragen.
Anmeldung auf den Seiten macht der Benutzer selbst im Browser.

## Recherche-Ergebnisse (2026-11-29, Websuche, noch nichts heruntergeladen/getestet)
Slider-LoRAs:
- Flux.2 Klein 9B: Slider-Sets von NO8D (Gewicht, Alter, Größe; Teile nur für Unterstützer), Klein 4B nur Gewichts-Slider ohne Weiterentwicklung.
  https://huggingface.co/NO8D/BodyControl/blob/main/README.md
- Flux.2 Klein base 4B: Alters-Template von DiffSynth-Studio (Beispiele 20/50/80 Jahre).
  https://huggingface.co/DiffSynth-Studio/Template-KleinBase4B-Age/blob/main/README.md
- Flux.2 Klein 9B: Körperform-LoRAs auf Civitai (empfohlene Stärke ca. 0.7–1.0, darüber Anatomiefehler).
- Qwen-Image(-Edit): kein Alters-/Körper-Slider für 2511 gefunden; ein Gewichts-Slider für Qwen-Image 2512 existiert (Kompatibilität mit 2511 ungeprüft),
  dazu SliderEdit (Forschung, Flux Kontext + Qwen-Image-Edit) und Ostris Detail-Slider (Basis Qwen-Image).
- Eigene Slider sind trainierbar (Concept Sliders / ai-toolkit); im Widerspruch zur Entscheidung „kein LoRA-Training“ nur nach neuer Entscheidung.
- Lizenzen jeweils prüfen (vieles nicht-kommerziell). Alters-Slider im Erwachsenen-Modus auf Erwachsene begrenzen (Mindestalter fest, nicht einstellbar); Kinder-Modus siehe Idee 1c.

MiniMax H3 Ref2Video (Drittanbieter-Doku, widersprüchlich, offizielle MiniMax-Doku noch prüfen):
- Bis zu 9 Referenzbilder (Runway/ComfyUI), laut fal insgesamt max. 12 Dateien mit Video/Audio.
- Bildkante 256–5760 px, Seitenverhältnis 0.4–2.5; Ausgabe bis 2K, 5–15 s.
- Empfehlung der Anbieter: saubere, gut ausgeleuchtete Referenzen, ein Bild pro Subjekt.
- Folge für das Paket: höchstens 9 Bilder pro Charakter planen.

## Recherche Gesichtstreue (2026-11-30, Websuche, erste Runde; nichts heruntergeladen oder getestet)
Quellen sind Community-Seiten mit selbst berichteten Ergebnissen; vor Einsatz Modellvariante (4B/9B, Base/Distilled), Lizenz und Node-Version prüfen.
- Flux.2 Klein: Referenz-Latent-Workflows mit 1–3 Referenzbildern (wizdroid, https://huggingface.co/wizdroid/comfyui-workflows).
- Flux.2 Klein 9B: „Consistency“-LoRA plus Identity-Guidance-Patch; LoRA-Stärke ca. 0.35, höher macht Posen starr
  (https://huggingface.co/tritueviet/Flux2-Klein-9B-Consistency).
- Flux.2 Klein 9B: Face-Swap-LoRAs und Referenz-Workflow (Civitai-Modell 2677884, https://comfy.icu/models/2677884/FLUX-2-Klein-9B-Reference-Based-Face-Swap-Workflow;
  Stärke 0.75–1.0, 20–30 Schritte auf dem Base-Modell); ameno-tech SmartCharacterSwap (https://huggingface.co/ameno-tech/Flux.2-Klein-9B-SmartCharacterSwap).
- PuLID für Flux.2 (InsightFace-Embeddings, laut Autor mit Klein am besten): https://huggingface.co/Shivammesh26/Pulid-Flux2
- „Consistent Character Creator 4.0 | Character Dataset Builder“ (RunComfy, Flux.2): erzeugt ein Datenset aus einer Figur, relevant für unser Charakterpaket.
- Qwen-Image-Edit 2511: bessere Figurentreue eingebaut (https://huggingface.co/Qwen/Qwen-Image-Edit-2511); Multiple-Angles-LoRA für Ansichtswechsel (Pose, keine Identität).
  Kein verifizierter Face-Detailer-Workflow gefunden.
- Seiten: civarchive.com ist ein Suchindex ohne eigene Dateien (Hash-basiert, verweist auf Hugging Face u. a.); civitai.red nicht identifiziert, noch prüfen.
- **civarchive.com gelesen (2026-11-30, Startseite und eine Workflow-Seite).** Entscheidung des Benutzers: Das Bildmodell ist für die Recherche egal; fehlt ein Modell lokal, wird es geladen und getestet (große Downloads vorher kurz mit Größe/Platz ankündigen).
  - **„MiniMax H3 Character Sheet | Turnaround From One Photo“ v1.2 von AusBoss** (https://civarchive.com/models/3022612?modelVersionId=3466306):
    ComfyUI-Workflow, aus **einem Foto** ein Charakterbogen mit Front, Dreiviertel, Seite, Rücken (3072x1536, je Ansicht 768x1536), optional Kopf-Closeups oder
    vier Gesichtsausdrücke, 2x-Upscale mit SeedVR2, jede Ansicht einzeln speichern. Sehr nah an unserem Charakterpaket für Ref2Video; Ablauf laut Autor ca. 45 s pro Bogen auf RTX 5090.
    Benötigt: ComfyUI 0.30+, AusBoss-Nodes 2.24+, `minimax_h3_ref2va_pruned_int8_convrot` (20,97 GB), Text-Encoder (15,69 GB nvfp4 oder 27,14 GB int8 für Karten vor RTX 50; wir haben den int8-Encoder schon),
    Video-VAE (5,21 GB); für Upscale zusätzlich SeedVR2 (3,46 GB + 0,5 GB). Auf 8 GB VRAM ungetestet. Nur für Fotos getestet; Rücken ist eine Schätzung.
  - **Lizenz-Hinweis (laut Workflow-Seite, nicht selbst am Originaltext geprüft):** Die MiniMax H3 Community License gilt nur im „Applicable Territory“, das EU, UK, Südkorea und USA **ausnimmt**;
    die Einschränkung gilt auch für die erzeugten Bilder. Vor dem Einsatz am Originaltext prüfen, ob sie für den Standort des Benutzers eine Nutzung erlaubt.
  - Weitere Treffer auf der Startseite (noch nicht gelesen): „MiniMax H3 Pika Person Swap“ (8 GB+, High/Low VRAM), „Qwen Image 2.1 Person Swap | Head or Full Body“,
    „P-H3-Image Generate + Edit | 8 Pictures + Auto Prompt“, „Qwen Image 2.1 Consistency LoRA“, Realism Slider für MiniMax H3, Age Slider für MOSS Image und Qwen 2.1
    (nur im Erwachsenen-Modus, siehe Idee 1c), ein alternativer „uncensored“ Text-Encoder („Heretic“) für H3.
- **Zweite Runde civarchive (2026-11-30, nur gelesen).** Entscheidung des Benutzers: Downloads, Einrichtung und Tests laufen im **Phase-3-Chat**, nicht im Ideen-Chat;
  Lizenzen hat der Benutzer selbst geprüft (nicht erneut prüfen). Alle drei Workflows brauchen die ComfyUI-Nodes „AusBoss“ (Custom Node: Installation ist freigabepflichtig).
  - **Qwen Image 2.1 Person Swap | Head or Full Body v1.0 (AusBoss)** (https://civarchive.com/models/2980685?modelVersionId=3378825):
    Person in ein anderes Foto setzen oder nur den Kopf tauschen, gesteuert per Textangabe „wer wird ersetzt“; Basis sind die BFS-LoRAs von Alissonerdx (Body und Head, MIT).
    Modelle: `qwen_image_2.1_int8_convrot` 7,26 GB, `qwen3vl_8b_int8_convrot` 9,35 GB, VAE 0,68 GB, zwei LoRAs je ca. 0,2 GB, optional 8-Schritt-Speed-LoRA 0,34 GB.
    Laufzeit ca. 20 s auf RTX 5090 (8 s mit Speed-LoRA). Tipps des Autors: Charakterbild von Kopf bis Knie, Hände unten, schlichter Hintergrund, keine Schilder/Becher im Bild.
    Lizenz des Basismodells nur nicht-kommerziell. Der Autor bittet, nur Bilder von Personen zu nutzen, die zugestimmt haben (passt zur NSFW-Regel für Foto-Referenzen).
    Relevanz: Figur in Szenen setzen, Gesichts-/Kopftausch bei bestehenden Bildern; konkurriert mit unseren Outfit-Tausch- und Gesichtskorrektur-Workflows.
  - **Qwen Image 2.1 Consistency LoRA v1.0 (AusBoss)** (https://civarchive.com/models/2969143?modelVersionId=3364470):
    Edits bleiben exakt auf dem Bildrahmen des Originals (kein Verrutschen/Zoomen); Restyle-Versatz im Median von 24,3 px auf 1,6 px laut Autor. Stärke 1.0, kein Triggerwort.
    Grenzen: hält die alte Pose (bei neuer Pose abschalten), bei großen Entfernungen bleibt ein Geisterbild. Relevant für Masken, Stitching und Video-Frames; keine Identitäts-LoRA.
  - **MiniMax H3 Pika Person Swap | High + Low VRAM, 8 GB+ v1.2 (AusBoss)** (https://civarchive.com/models/3040833?modelVersionId=3475436):
    **Video**-Workflow: Person aus einem Foto in einen Clip (bis 10 s) einsetzen, Ort, Bewegung, Kamera und Ton bleiben. Modelle: Ref2VA 21 GB (Low VRAM: 16 GB w6a8), Text-Encoder 15,7 GB,
    Video-VAE 2,8 GB, Audio-VAE 0,6 GB, Pika-H3-Flex-LoRA 2 GB, optional SeedVR2. Laut Autor auf 8 GB mit Low VRAM und Fast-Vorschau möglich; 9-s-Clip ca. 3,5 min auf 12–24 GB.
    „Describe @1“ braucht ca. 60 GB RAM (bei 62 GB RAM knapp; Zeile selbst schreiben). Vorbehalt: Clip-Gesicht muss groß sein und sich zur Kamera drehen. Gehört zu Phase 5/6 (Video).
  - Gemeinsamer Hinweis: Das Ref2VA-Modell (21 GB) ist für den Charakterbogen-Workflow und den Person-Swap derselbe; einmal laden, zweimal nutzen.
- **Dritte Runde (2026-11-30, nur gelesen; Downloads/Tests im Phase-3-Chat):**
  - **Hugging Face `akatz-ai/MiniMax-H3-Image-Character-Swap-LoRA` (V1)** (https://huggingface.co/akatz-ai/MiniMax-H3-Image-Character-Swap-LoRA):
    Ersetzt eine Person in einem Standbild durch eine Figur von einem **Charakterbogen**; übernimmt Gesicht, Kostüm und Stil, folgt Pose, Bildausschnitt und Licht der Quelle.
    **Läuft mit dem H3-Image-Modell, das wir schon lokal haben** (`minimax_h3_image_pruned_int8_convrot`, VAE fp16); neu wäre nur die LoRA `h3_image_character_swap_v1.safetensors` (Rang 16).
    Native ComfyUI-Nodes, keine Custom Nodes. Getestete Werte: LoRA 1.0, 6 Schritte, CFG 1, euler/simple, ca. 1 MP, Negativ = ConditioningZeroOut.
    Prompt-Muster: „Replace the <Person> in <Picture 1> with the character from <Picture 2>. Keep her position, pose, and expression …“. Sehr guter erster Kandidat für „Figur sieht immer wie die erstellte Figur aus“.
    Das passt zum Charakterbogen als Referenz (unser Charakterpaket).
  - **civarchive „MiniMax H3 Image Generate, Edit + Upscale | 8 Pictures v1.3“ (AusBoss)** (https://civarchive.com/models/3046048?modelVersionId=3489220):
    Bis zu 8 Referenzbilder (Bild 2–8, im Prompt benannt), Edit Lock (hält Unverändertes fest), Upscale auf 16 MP. **Low-VRAM-Modell `minimax_h3_image_pruned_w4a8` (12,5 GB)** statt 21 GB;
    laut Autor auf einer 8-GB-RTX-3070 ca. 3 min für ein neues 16-MP-Bild. **Fast-LoRA `minimax_h3_pdmd_2nfe_comfyui` (1,96 GB)**: 2 statt 6 Schritte (aber Schrift schlechter, Bild enger).
    Optionale `ostris_h3_image_vae_fp16` für „bessere kleine Gesichter“. Wir haben das 5-Referenzen-OOM auf 8 GB (Text-Encoder 32B); ob Low-VRAM/w4a8 oder anderer Encoder das löst, ist ungetestet.
  - Hugging Face, weitere Treffer zu H3 (nur Titel gesehen, nicht gelesen): `supermansundies/Minimax-H3-Image-Pose-Transfer-Lora` (Pose-Transfer, relevant für mehr Winkel; **getestet 2026-12-06**, Workflow `h3image.pose_transfer.1`: Stehposen gut, sitzende nicht), `Alissonerdx/Minimax-H3-ComfyUI`,
    `Alissonerdx/TE-PK-Minimax-H3`, `Wuli-art/Gemma4-for-MiniMax-H3-Prompt-Extend` (Prompt-Verbesserung), `LBH-123-AI/Minimax_h3_latent_Upscaler`.
  - Noch nicht gelesen: civitai.com, civitai.red.
- Noch ungelesen auf civarchive: „MiniMax H3 Image Generate, Edit + Upscale | 8 Pictures“ (8 Referenzbilder, relevant für das 5-Referenzen-OOM-Problem auf 8 GB), „MiniMax H3 Image Character Sheet | 16 MP“,
  Realism Slider für MiniMax H3, Age Slider (MOSS, Qwen 2.1; nur Erwachsenen-Modus), „Super-Detail“-Refiner. Weitere Seiten (Hugging Face, civitai.com, civitai.red) stehen noch aus.
- Als Nächstes: Modellseiten direkt lesen (Lizenz, Basismodell, Beispielbilder), vor allem für den NSFW-Teil; Kandidaten mit Freigabe einzeln laden und in `docs/knowledge/modelltests.md` testen.

## Recherche Stil-, Kamera-LoRAs und andere Bildmodelle (2026-11-30, Websuche; nichts geladen oder getestet)
Kein verlässliches Ranking gefunden, nur einzelne Modellseiten; alles Kandidaten zum Testen. Basismodell und Trigger jeweils auf der Modellseite prüfen.
- **Pixel-Art / Sprites:** `limbicnation/pixel-art-lora` (Flux.2 Klein 4B, Sprites mit transparentem Hintergrund, https://huggingface.co/limbicnation/pixel-art-lora);
  `Mystic07/flux-lora-spritesheet` (Klein base 9B, Spritesheets im LPC-Stil); „PIXEL ART REDMOND“ für Qwen-Image **2512** (nicht 2511, Kompatibilität unklar).
- **Comic / Fantasy / Stil:** „Retro comic (PULPKHOR)“ für Klein 9B (Civitai, https://comfy.icu/models/2413450/-FLUX-2-klein-9B-Retro-comic-PULPKHOR-STYLE);
  `deverstyle/flux.2-klein-loras` (Fantasy-/Game-Illustration, Trigger `sts2_style`); `Zaytron40k/Qwen-2511-edit-lora` (Stil-LoRA für Qwen-Edit 2511, Trigger `t01nspc_style`);
  `laoK888/fal-Krea-2-Style-LoRAs` (Krea 2); „StyleSculpt“ (Referenzbild-Stil, Basismodell unklar).
- **Kamera-LoRAs:** Qwen-Edit 2511 hat `fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA` (96 Kamerapositionen aus Yaw, Pitch, Distanz; **bereits von uns getestet**, siehe `docs/knowledge/modelltests.md`).
  Weitere Ansätze: `TiLaFu/QI_2.1_AnyAngle` (Qwen Image 2.1, beliebige Winkel), „Marble Labs“-Perspektivsteuerung. Für Flux.2 Klein keine Kamera-LoRA gefunden; Brennweite/Objektiv-Steuerung nirgends gefunden.
- **SD/SDXL-Familie (Anime/Comic):** Illustrious XL (größte LoRA-Bibliothek), NoobAI-XL (am meisten genannt für Anime), Animagine XL 4.0, Fine-Tunes wie WAI-Illustrious und Hassaku XL.
  Wichtig: Pony-V6-LoRAs laufen nicht auf Illustrious und umgekehrt; Illustrious-v0.1-LoRAs laufen meist auf v1.0 und Ableitungen. Auf civarchive sind außerdem Anima, Krea 2, MOSS Image und SDXL-LoRAs gelistet.
  Für Stil-Wechsel kann das Studio ein SDXL-Modell als eigene Engine bekommen (Modellwahl pro Funktion, wie vom Benutzer gewünscht: fehlendes Modell wird geladen und getestet).
- **Hinweis:** Stil-LoRAs verschieben den Look und können die Gesichtstreue senken; Gesichtsmetrik (`docs/QC_FACE.md`) nach Anwendung mitprüfen.

## Recherche civitai.com / civitai.red (2026-11-30, nur gelesen; Downloads/Tests im Phase-3-Chat)
Vorgehen: Die Suchseiten laden in der Browser-Ansicht keine Ergebnisse; stattdessen die öffentliche Modellliste (`/api/v1/models`) lesend abgefragt (angemeldet als Benutzer, nur Lesen).
civitai.red zeigt dieselbe Seite wie civitai.com (gleiche Navigation, Inhalt, Konto); Unterschied nicht geklärt. Modell-IDs unten gelten für https://civitai.com/models/<ID>.
Neue Basismodelle auf der Seite, die wir nicht kannten: **Krea 2** (und Krea 2 Turbo), **MOSS Image**, **Qwen Image 2.1**, **Anima**, **Flux.3**, **MiniMax H3 Image**; Civitai bietet Training von H3-Image-LoRAs im Training Studio an (gegen Buzz). Das Training bleibt laut Benutzerentscheidung aus.
- **Gesichts-/Identitätstreue (Kandidaten):**
  - Krea 2: „Krea 2 Identity Edit“ (2761113, 41,6k Downloads), „Lonecat's Krea2 Identity Edit & Head Swap“ (2803688, Workflow), „Krea2 Img 2 Img Face Swap (Identity)“ (2854733), „Krea2 Identity Instant Pose & Outfit Generator“ (2809079).
    Wir haben Krea 2 Turbo schon getestet (siehe `docs/knowledge/modelltests.md`); diese Identity-Edit-LoRAs wären der nächste Schritt dort.
  - MiniMax H3 Image: **„BFS – Best Face Swap“** (2027766, 119k Downloads; dieselbe BFS-Reihe von Alissonerdx wie beim Qwen-Person-Swap). Nur mit Gesichtern nutzen, für die eine Zustimmung vorliegt (eigene Figuren, Benutzer selbst).
  - Qwen 2.1: „Qwen Image 2.1 Outfit Swap Consistency LoRA“ (2983159) und „Qwen Image 2.1 Consistency LoRA“ (2969143); Flux.2 Klein: „Flux.2 Klein Mix Workflow“ (2443743, Konsistenz, I2I/T2I, In-/Outpaint, ControlNets).
- **Charakterbögen/Turnaround:** „Flux Kontext Character Turnaround Sheet LoRA“ (1753109, Flux.1 Kontext, haben wir lokal), „IL/XL Charturn Merged, Multi-View, Turnaround, Model Sheet“ (362559, Illustrious), „MiniMax H3 Character Sheet“ (3022612, siehe oben).
- **Pose/Look:** „Phone Photography (2000–2025)“ für MOSS Image (2537408), „InstaPic: Ultrareal“ (2168120, mehrere Basismodelle inkl. Klein, Krea 2, H3; Klein-Variante bereits getestet), „UltraReal – Moss, Krea2, Klein9b“ (2462105), Pose-LoRAs für Flux.1 D und SDXL (332248, 706978).
- **Körperform- und NSFW-Teil (vom Benutzer gewünscht; nur Erwachsenen-Modus, nur erfundene Charaktere oder verifiziertes Eigentümer-Profil):**
  - Körper-Slider: „Body weight slider (Skinny→Fat)“ MOSS Image (2513759), „Mature slider“ MOSS (2118055), „Hips slider“ MOSS (2546450), „Breasts slider“ Krea 2 (2100839, 27,8k), „[KREA 2] Breast Slider“ (2732158), „Thighs slider“ Krea 2 (2535632), „MOSS_age_slider“ (3053108; im Erwachsenen-Modus mit festem Mindestalter).
  - Allgemeine NSFW-LoRAs/Checkpoints: „NSFW UNLOCKED [LORA] FLUX / FLUX2 KLEIN / Z_IMAGE / KREA2“ (2063193), „SNOFS“ (LoRA 1972981; Checkpoint Krea 2 Turbo 2416142), „Amateur nudes“ (764517, auch für H3 Image).
    Basis für Klein 9B und H3 Image vorhanden; Slider gibt es vor allem für Krea 2 und MOSS Image, nicht für Klein. Das spricht für Krea 2 oder MOSS als Engine des Charakter-Editors, wenn die Regler im Editor wichtig sind.
- **Nächste Schritte (Phase-3-Chat):** Krea-2-Identity-Edit und BFS-Face-Swap testen; Slider-Test auf Krea 2 oder MOSS Image (zuerst SFW-Slider wie Gewicht/Alter-Erwachsene); Ergebnisse in `docs/knowledge/modelltests.md` eintragen.

## Testreihenfolge für die Kandidaten (Vorschlag, 2026-11-30; Ausführung im Phase-3-Chat)
Regeln: Kleine Downloads und bereits vorhandene Basismodelle zuerst; SFW zuerst; jeder Test mit Gesichtsmetrik (`docs/QC_FACE.md`) und Eintrag in `docs/knowledge/modelltests.md`;
vor jedem Download Größe und freien Platz nennen; Installation der Custom Nodes „AusBoss“ (und jede Änderung an ComfyUI) vorher beim Benutzer freigeben lassen; Ergebnisse als „Status“ in dieser Datei markieren.
1. **Status: getestet 2026-11-30, gut (Gesichtsmetrik 0,72, 151 s), Eintrag in `docs/knowledge/modelltests.md`; Workflow `h3image.charswap.2`; Test mit echter Szene offen.** **H3 Image Character-Swap-LoRA** (akatz-ai): nur eine kleine LoRA, H3 Image ist lokal, native Nodes. Test: Charakterbogen als Referenz in eine Szene setzen.
2. **Status: zurückgestellt 2026-11-30** (braucht BFSNodes, SAM 3.1, Molmo und ein interaktives Fenster in ComfyUI; Eintrag in `modelltests.md`). **BFS – Best Face Swap für H3 Image** (civitai 2027766): kleine LoRA, nur mit erfundenen Gesichtern oder deinen eigenen Fotos, SFW. Vergleich mit Nr. 1 und mit dem vorhandenen Outfit-Tausch.
3. **Status: teilweise getestet 2026-12-01 ohne AusBoss:** Low-VRAM-Modell w4a8 (12,5 GB) hebt die 5-Referenzen-Grenze auf 8 GB auf (300 s, Gesichter 0,65/0,67), Workflow `h3image.w4a8.5`; Fast-LoRA (liegt vor), 6-8 Referenzen und der AusBoss-Workflow selbst offen. **H3 Image „8 Pictures“-Workflow** (AusBoss) mit Low-VRAM-Modell (12,5 GB) und Fast-LoRA (2 GB): prüft, ob 5+ Referenzen auf 8 GB gehen und ob die Zeit unter die bisherigen 280 s sinkt. Braucht AusBoss-Nodes.
4. **Status: getestet 2026-11-30, gut (Gesichtsmetrik 0,83, 158 s), Workflow `krea2.identity_edit.2`; Lonecat-Workflow nicht genutzt (viele LC-/rgthree-Nodes).** **Krea 2 Identity Edit / Head Swap** (civitai 2761113, 2803688): Krea 2 Turbo ist lokal; LoRA/Workflow klein.
5. **Status: getestet 2026-12-01** (Krea-2-Gewichtsslider: im Text-zu-Bild stark, mit Identity Edit wirkungslos; Alters-Slider/MOSS nicht getestet, kein MOSS-Modell). **Slider-Test (SFW)**: Körpergewicht- und Alters-Slider (Erwachsenen-Modus) auf Krea 2 oder MOSS Image; prüfen, ob Stärke-Regler stabil bleiben (feste Seed) und die Gesichtsmetrik halten. Grundlage für die Wahl der Editor-Engine.
6. **Status: getestet 2026-12-01, sehr gut** (Workflow `h3.charsheet.1`, 8 Min, Close-ups und Ausdruecke `h3.charsheet_closeups.2`, 6 Min, SeedVR2-Upscale `seedvr2.upscale.1` fuer Einzelbilder, ohne AusBoss-Nodes nachgebaut). **H3 Character Sheet – Turnaround From One Photo** (AusBoss): größter Download (ca. 27 GB neu: Ref2VA 21 GB + Video-VAE 5 GB) und AusBoss-Nodes; danach Vergleich mit unserem bisherigen Charakterbogen-Verfahren (Qwen).
7. **Status: getestet 2026-12-01, gut** (Person-Swap, Consistency-LoRA und Outfit-Swap-LoRA mit/ohne LoRA) (Gesichtsmetrik 0,71-0,74 / 0,61, Workflow `qwen21.person_swap.2`); Consistency-/Outfit-Swap-LoRA getestet 2026-12-01/02 (Outfit-Swap am besten für Kleidungswechsel), mit Kartei-Figur und Szenen 2026-12-10. **Qwen Image 2.1** (ca. 17 GB inkl. Encoder) mit Person Swap, Consistency LoRA und Outfit Swap Consistency LoRA.
8. **Status: getestet 2026-12-01**: PULPKHOR (Klein 9B, gut), Krea-2-Stile (gut), Dever Arcane/Devil May Cry (gut, C&H wirkungslos), Pixel-Art Klein 4B (kaum Unterschied), Sprite-Sheet (nein); Qwen-2511-Stil-LoRAs offen. **Stil-, Kamera-LoRAs und SDXL/Illustrious** (Abschnitt „Stil-, Kamera-LoRAs“): nach den Identitätstests, pro Stil ein Kurztest. **SDXL: getestet 2026-12-06** (NoobAI-XL v1.1, Engine `sdxl`, gut, 10 s/Bild); **Illustrious-LoRAs getestet 2026-12-07** (auf NoobAI-XL): Flat Color v2 gut; Add Micro Details v7 gut mit Einschränkung (wirkt halbrealistischer, die Komposition ändert sich); Cartoon Styles Beta mäßig. Qwen-2511-Stil-LoRAs offen.
9. **NSFW-Teil** (Körper-Slider, allgemeine NSFW-LoRAs): nur mit erfundenen Erwachsenen (Karte: Alter ab 18, Herkunft erfunden), nie mit Fotos realer Personen, nie mit Kindern; vorher mit dem Benutzer abstimmen.
10. **Pika Person Swap (Video)**: gehört zu Phase 5/6, vorerst nur vormerken.

## Offene Recherche
- Offizielle MiniMax-H3-Doku (Bildlimit, Formate) gegenprüfen. **Teilweise erledigt (2026-11-30, nur Drittseiten, offizielle MiniMax-Doku nicht gefunden):** ComfyUI-Doku und mehrere Anbieter nennen bis zu 9 Referenzbilder (dazu 3 Videos und 3 Audio), 4–15 s, mindestens 1 Referenz; Auflösung widersprüchlich (768P/2K gegen nur 2K); Tag-Syntax `<Picture N>` (Multiframe/Template), die Bild-API-Node nutzt `@Image1`–`@Image16` (bis 16 Bilder). Lokal ist `h3image.multiref.9` als experimenteller Workflow angelegt (ungetestet, braucht eine große GPU).
- Slider-LoRAs für Flux.1 Kontext und Qwen-Edit gezielt weitersuchen; Kandidaten erst nach Freigabe herunterladen und testen.
- ~~Modul-Schnittstelle in Phase 3~~ **umgesetzt (2026-11-30, Commit 2026787/4929a2f):** `modules/`, Vertrag in `modules/__init__.py` und `docs/UI.md`.

## Nachzutragen in PROJECT_STATUS.md / CHANGELOG.md
**Status: erledigt (2026-11-30)** – Modelltests stehen in `docs/knowledge/modelltests.md`, Stand und Änderungen in `PROJECT_STATUS.md`/`CHANGELOG.md`.
- Modelltests seit Phase 2 (Kamera-LoRA, Lichtreferenz, Outfit-Tausch, Szenenaufbau, Krea 2 Turbo, OmniGen2, Flux.1 Kontext)
  und der Abschnitt „Aktueller Stand“/„Nächste Schritte“ (veraltet). Erst eintragen, wenn der parallele Chat fertig ist (Merge-Konflikte vermeiden).


## Recherche zu Modellen und LoRAs (2026-11-29, Sitzung Modelltests; nichts davon geladen oder getestet)
Quelle: Civitai-/Hugging-Face-Listen (nur lesend), ComfyUI-Doku. Ergebnisse gemessener Tests stehen in `docs/knowledge/modelltests.md`.
- **Puppen-/Stil-LoRAs:** keine passende Holz-Marionetten-LoRA für Qwen-Edit oder Klein gefunden. Verwandte Kandidaten:
  MuppetShow Style (Klein 4B, 88 MB, Trigger „muppetshow style“, Filzpuppen-Look), British Claymation (Klein 9B, 40 MB, Trigger „Claymation“, Knet-Look),
  Qwen Edit Figure Maker (Qwen-Edit 2509, 563 MB, macht 3D-PVC-Figuren, Kompatibilität mit 2511 ungeprüft), Qwen-Edit figurine (Qwen-Edit, wenig genutzt).
  Marionette Modernism (Z-Image Turbo) passt nicht zu unseren Modellen. Einschätzung: würden den Look eher verschieben als stabilisieren.
- **LoRA-Training:** vom Benutzer verworfen (2026-11-29). Fokus auf sehr gute Referenz- und Startbilder. Hintergrund der Machbarkeitsrecherche:
  Klein 4B offiziell ab 12 GB VRAM/32 GB RAM, Qwen-Edit 2509 mit 3-Bit-Quantisierung und RAM-Auslagerung auf 8–9 GB VRAM möglich, aber 60 GB+ RAM und langsam.
- **Weitere Bildmodelle ohne Test:** MOSS Image (ComfyUI hat Edit-Nodes), Z-Image Turbo, Qwen-Image 2.x (laut Berichten ein Modell für Erzeugen und Bearbeiten in 2K),
  Flux.3 (in unserer ComfyUI nur als API-/Cloud-Node). Zu Flux.3, Qwen-Image 2.1 und MOSS Image fand die Suche keine brauchbaren Vergleiche.
- **Ähnliche Pipelines (Doku-Funde):** RunComfy „Create Coherent Scenes“ (Qwen-Edit-Szenenfolge + Wan 2.2), ComfyUI-vidflows; Gesichtsvergleich per InsightFace/ArcFace (umgesetzt, siehe `docs/QC_FACE.md`).

## Notizzettel „Modell- und LoRA-Recherche“ (NAS, 2026-12-05)
Quelle: `KI_Projekte/no0bz Production Studio.md` auf dem NAS (nur gelesen, nicht verändert). Status: nur Recherche, nichts geladen oder getestet. Die Notiz verlangt: erst Architektur prüfen, keine parallelen Systeme, erst recherchieren, dann testen, dann integrieren.

**Schon abgedeckt (kein neuer Auftrag):** Kamera-, Stil- und Identity-LoRAs für Qwen 2511/2.1, Klein 4B/9B, H3 Image und Krea 2 (Tests in `docs/knowledge/modelltests.md`); H3 Ref2VA mit Turbo-LoRA v0.1; LTX-2.3-Upscaler; Gesichtsmetrik als Prüfung nach Stil-LoRAs.

**Neu oder offen:**
- **LoRA-Verwaltung (Notiz Abschnitt 7):** Felder pro LoRA (Basismodell, Modellversion, Quantisierung, Typ, Trigger, Empfehlung und getestete Stärke, Kompatibilität, Lizenz, Quelle, Konflikte); automatische Erkennung; mehrere LoRAs mit Ein/Aus und Stärke-Regler; Kompatibilitätsprüfung zum Basismodell. Stand heute: Workflows sind fest verdrahtet, `src/no0bz_production_studio/cards.py` erkennt LoRAs nur grob am Modellnamen, eine Verwaltung gibt es nicht. Bleibt offen: ComfyUI-Lora-Manager als Option prüfen, Entscheidung erst nach Architekturprüfung.
- **Protokoll pro Generierung (Notiz Abschnitt 9):** **Status: umgesetzt (2026-12-06):** LoRA-Stärken/Trigger (`meta["loras"]`), Modell-Hashes, ComfyUI-/Node-Versionen (`meta["environment"]`) und Prompt-Helfer mit Ollama-Modell (`meta["prompt_assist"]`).
- **Video-LoRAs (Abschnitt 3, 6.5–6.7):** LTX-2.3-IC-LoRAs (Ingredients, Colorization, Deblur), H3-Video-LoRAs (Orbit, Style Transfer, Realism People, Character Swap, Beschleunigung), Wan 2.2 (I2V/T2V, Distill-LoRAs). **Status (2026-12-06/07):** H3 Turbo v1.1 getestet, kein Gewinn gegenüber v0.1 (ruhiger, langsamer); H3 Style Transfer wirkt nur bei stark abweichendem Stil (dann gut, Variante Style-LoRA + Turbo v0.1); LTX Ingredients getestet und als Studio-Workflow `ltx.ingredients.2/3/4` gebaut (`docs/LTX_INGREDIENTS.md`); Colorization, Deblur, Orbit, Realism People, Character Swap, Wan 2.2 ungetestet. **Recherche erledigt (2026-12-06):** `docs/VIDEO_LORA_KANDIDATEN.md` (Tabellen, Empfehlung: H3 Turbo v1.1, LTX Ingredients, H3 Style Transfer). Achtung: „Realism People“ und „Character Swap“ nur nach Inhaltsregeln (`docs/CONTENT_POLICY.md`), nie mit realen Personen für Erwachsenen-Inhalt.
- **Weitere Bildmodelle (Abschnitt 4):** FLUX.1, Z-Image, HiDream-I1, SDXL, Juggernaut XL, RealVisXL, Illustrious XL, Pony V6 XL, Chroma. SDXL/NoobAI-XL und Illustrious-LoRAs sind inzwischen getestet (2026-12-06/07, siehe oben), die übrigen ungetestet; jeweils nur, wenn ein konkreter Mehrwert gegenüber den vorhandenen Engines erkennbar ist.
- **Klein-Reference-Pose/Depth-LoRAs (6.2):** ungetestet, zuerst prüfen, welche Quantisierung genutzt wird (4B FP8, 9B GGUF Q8).
- **Lizenzen:** Qwen-Research-Lizenz und Krea-Community-Lizenz nicht kommerziell; in der Verwaltung als Feld führen.

**Vorgehen aus der Notiz (Reihenfolge):** 1. vorhandene LoRAs im ComfyUI-Ordner erfassen (nur lesen); 2. Kandidaten auf Existenz, Lizenz und Basismodell prüfen; 3. Downloads nur mit Freigabe; 4. kleine Test-Workflows mit Gesichtsmetrik; 5. Einzel- und Multi-LoRA-Verhalten vergleichen; 6. Kompatibilitätsübersicht in `docs/knowledge/modelltests.md`; 7. erst danach Integration in die Verwaltung.
