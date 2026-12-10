# WEBSITE-LOG

Fortlaufende, sachliche Entwicklungsdokumentation als Grundlage für die Website. Format: `docs/WEBSITE_LOG_FORMAT.md`.
Keine Passwörter, Tokens, privaten IPs oder internen Serverinformationen.

## 2026-11-29 – Projektinitialisierung
- System: CachyOS Linux (Kernel 7.3), NVIDIA RTX 3060 Ti 8 GB, 62 GB RAM
- Werkzeuge: Claude Code, Git, Bash
- Ergebnis: Lokales Repository mit plattformneutraler Struktur (Linux/Windows), Arbeitsregeln in CLAUDE.md, Start-/Diagnoseskripte als Grundgerüst.
- Schwierigkeiten: GitHub CLI (`gh`) war nicht installiert; Git-Identität war nicht konfiguriert.
- Entscheidungen: Ein eigener Git-Klon pro Betriebssystem, GitHub als zentrale Quelle, NAS nur als Dokumentenquelle.
- Bildvorschläge: Screenshot der Projektstruktur im Dateimanager.

## 2026-11-29 – Windows-Einrichtung und Systemerfassung
- System: Windows 11
- Werkzeuge: Claude Code, Git, PowerShell, GitHub CLI
- Ergebnis: Klon unter Windows aufgesetzt, Setup- und Diagnoseskript getestet und gehärtet, Hardware (Ryzen 7 5700X, 64 GB RAM, RTX 3060 Ti 8 GB) und Python-Umgebungen erfasst.
- Schwierigkeiten: Keine funktionsfähige ComfyUI-Installation unter Windows (nur leeres Gerüst); Laufwerk C: fast voll.
- Entscheidungen: Nichts installiert, keine bestehende Umgebung verändert; ComfyUI-Weg wartet auf Benutzerentscheidung.
- Bildvorschläge: Screenshot der Diagnose-Ausgabe in PowerShell.

## 2026-11-29 – Neue ComfyUI-Installation unter Windows
- System: Windows 11
- Werkzeuge: Claude Code, Git, Python 3.12 (venv), pip, PyTorch (CUDA 12.8), PowerShell
- Ergebnis: Aktuelle ComfyUI (0.46.0) mit eigener Python-Umgebung installiert, GPU (RTX 3060 Ti) wird von PyTorch erkannt, API antwortet. Die Modellbibliothek vom NAS wird nur lesend eingebunden; FLUX.2 Klein 4B und Qwen-Image-Edit-2511 sind bereits vorhanden, ein Download war nicht nötig.
- Schwierigkeiten: Das Qwen-Modell liegt als GGUF vor und braucht einen zusätzlichen Loader; nach Freigabe wurde der Custom Node ComfyUI-GGUF installiert, das Modell wird nun gefunden.
- Entscheidungen: Neue Installation statt altem Gerüst, Modelle nicht kopieren, Custom Nodes erst nach Freigabe.
- Bildvorschläge: Screenshot der ComfyUI-Oberfläche mit geladener Modellliste.

## 2026-11-29 – Frische ComfyUI unter CachyOS
- System: CachyOS Linux
- Werkzeuge: Claude Code, Git, Python 3.11 (venv), pip, PyTorch (CUDA 12.8), curl
- Ergebnis: Aktuelle ComfyUI (0.46.0) in eigenem Ordner mit eigener Python-Umgebung installiert; GPU (RTX 3060 Ti) wird erkannt, API antwortet. Die vorhandene Modellbibliothek wird per Pfadverknüpfung genutzt, ohne Kopie oder Download; FLUX.2 Klein 4B und Qwen-Image-Edit-2511 (GGUF, über ComfyUI-GGUF) sind sichtbar.
- Schwierigkeiten: Kein Python 3.12 im System, daher Python 3.11; das Qwen-Modell benötigt den GGUF-Loader.
- Entscheidungen: Bestehende ComfyUI und Conda-Umgebungen bleiben unverändert; vor der Installation wurde ein Plan vorgelegt und freigegeben.
- Bildvorschläge: Screenshot der Modellliste in ComfyUI mit den eingebundenen Modellen.

## 2026-11-29 – Phase 1: Bestandsaufnahme und erste Multi-Reference-Tests
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI-API, FLUX.2 Klein 4B, Qwen-Image-Edit-2511 (GGUF), Python
- Ergebnis: Beide Modelle erzeugen aus Referenzbildern konsistente Buehnenbilder (22 s bzw. 68 s auf 8 GB VRAM); Qwen hielt Tattoos und Objekt aus der zweiten Referenz am besten.
- Schwierigkeiten: Qwen uebernimmt die Bildgroesse der ersten Referenz; Zielformat braucht leeres Latent.
- Entscheidungen: Neue ComfyUI beibehalten, Bestand unveraendert; Freigabe vor Phase 2 abwarten.
- Bildvorschlaege: Referenzbild neben beiden Ergebnissen.

## 2026-11-29 – Recherche und Messreihe zur Bildqualitaet
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Qwen-Image-Edit-2511 (GGUF), Civitai und Hugging Face (nur lesend)
- Ergebnis: Eine Kamerawinkel-LoRA liefert saubere Profilansichten einer Figur; die offiziellen Workflow-Zutaten machten die Generierung schneller (48 s statt 74 s) bei gleicher Qualitaet.
- Schwierigkeiten: Civitai-Downloads verlangen Anmeldung; das Modell erfand bei der Seitenansicht einen Zopf, den die Referenz nicht hat.
- Entscheidungen: Qwen als Qualitaets-Engine, FLUX Klein 4B (Apache-2.0) fuer Entwuerfe; Klein 9B vorerst nicht.
- Bildvorschlaege: Referenz neben der Profilansicht.

## 2026-11-29 – Gezielter Objekttausch per Textmaske
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, SAM 3.1 (Segmentierung), Qwen-Image-Edit-2511 (GGUF)
- Ergebnis: Ein Workflow findet ein Objekt per Textbeschreibung ("bass guitar"), ersetzt es anhand eines Referenzbilds und setzt nur diesen Bereich ins Originalbild zurueck – der Rest bleibt unveraendert (62 s auf 8 GB VRAM).
- Schwierigkeiten: Die Community-Workflows brauchen sehr viele Zusatzpakete; deshalb mit eingebauten ComfyUI-Nodes nachgebaut. Ein kleiner Fehlpunkt in der Maske.
- Entscheidungen: Modell-Downloads aus offener Quelle; Community-Workflows nur als Vorlage, nicht im Repo.
- Bildvorschlaege: Vorher/Nachher mit der Maske.

## 2026-11-29 – Erste Tests mit dem Musikvideo-Material
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Qwen-Image-Edit-2511, FLUX.2 Klein 4B
- Ergebnis: Aus drei Referenzen (Figur, Instrument, Ort) entsteht in ca. einer Minute eine passende Szene, wahlweise 16:9 oder 9:16. Ein leerer Proberaum und ein Requisit aus der Planung waren per Textbeschreibung in unter 20 Sekunden fertig.
- Schwierigkeiten: Schrift auf Kleidung wird fehlerhaft, Details der Referenz (Armstulpen) bleiben hartnaeckig erhalten; einzelne Bilder stammten noch aus der alten Bandbesetzung und mussten aussortiert werden.
- Entscheidungen: Nur Material der neuen Besetzung (Band-Bibel v0.5) verwenden; Fehler dieser Art als Pruefpunkte fuer die Quality Control vormerken.
- Bildvorschlaege: Proberaum-Totale und Kade auf dem Dach als Beispiele.

## 2026-11-29 – Phase 2: Die Engine steht
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python, ComfyUI-API, Qwen-Image-Edit-2511, FLUX.2 Klein 4B
- Ergebnis: Das Studio kann jetzt per Befehl Bilder aus bis zu drei Referenzen mit festen Rollen (Person, Objekt, Ort ...) erzeugen, in 16:9 und 9:16. Jedes Ergebnis wird mit allen Angaben (Referenzen, Workflow, Seed, Prompt) gespeichert und nie ueberschrieben. 19 automatische Tests und fuenf echte Generierungen bestanden.
- Schwierigkeiten: Orte aus Referenzen werden nicht immer exakt uebernommen; FLUX war beim Instrument ungenauer als Qwen. Der Refinement-Schritt fehlt noch.
- Entscheidungen: Keine automatischen Schleifen (max. vier Bilder pro Aufruf), Freigabe bleibt beim Benutzer.
- Bildvorschlaege: Kade auf der Buehne in 9:16 neben dem Referenzbild.

## 2026-11-29 – Phase 2 abgeschlossen: Nachschaerfen und Orts-Tests
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, FLUX.2 Klein 4B, RealESRGAN, Qwen-Image-Edit-2511
- Ergebnis: Ein neuer Verfeinerungs-Schritt vergroessert ein Bild auf ca. 2 Megapixel und ergaenzt sichtbar Details (Bart, Haut), ohne dass sich die Figur veraendert (ca. 43 s). Alle elf Workflows sind real getestet.
- Schwierigkeiten: Qwen uebernimmt Orte nur gut, wenn die Ortsmerkmale im Text ausdruecklich genannt werden; FLUX uebernimmt Orte treu, macht die Person aber kleiner.
- Entscheidungen: Ortsmerkmale kuenftig immer im Prompt nennen; Qwen fuer Personen, FLUX fuer Orte/Entwuerfe.
- Bildvorschlaege: Gesichtsausschnitt vorher/nachher (Original, Denoise 0,25, 0,45).

## 2026-11-29 – Gegen den AI-Look: Prompt, Modell und LoRAs
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, FLUX.2 Klein 9B, Qwen-Image-Edit-2511, Realismus-LoRAs von Civitai
- Ergebnis: Der "Fotofilter"-Look entsteht vor allem durch Prompt-Woerter wie "cinematic" und "dramatic"; mit einem "unbearbeiteter Handyschnappschuss"-Prompt und dem 9B-Modell wirken die Bilder wie echte Fotos (ca. 25 s pro Bild). Das Studio warnt jetzt bei Filter-Woertern und hat einen Realismus-Modus.
- Schwierigkeiten: Civitai-Downloads sind langsam und nur ueber die angemeldete Browsersitzung moeglich; die LoRAs bringen nur feine Verbesserungen und entfernen einen vorhandenen Farbstich nicht.
- Entscheidungen: Qwen fuer exakte Referenzen, Klein 9B fuer fotografische Szenen (nur privat, nicht kommerziell).
- Bildvorschlaege: Gleiche Szene als "AI-Filter" und als "Handyfoto" nebeneinander.

## 2026-11-29 – Weitere Realismus-Tests: Paar-Szene und Nachbearbeitung
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, FLUX.2 Klein 9B, Qwen-Image-Edit-2511
- Ergebnis: Zwei Bandmitglieder lassen sich in einem glaubwuerdigen Foto kombinieren; ein Qwen-Bild mit AI-Filter wird durch einen zweiten Durchlauf mit dem 9B-Modell natuerlich (Pose und Komposition bleiben).
- Schwierigkeiten: Ein Instrument wurde einmal verdoppelt; Orts-Referenzen mit Menschen uebertragen auch die Menschen.
- Entscheidungen: Zweistufige Pipeline (Qwen fuer Referenzen, 9B fuer den Foto-Look); Orte nur ohne Personen als Referenz.
- Bildvorschlaege: Kade und Jessy auf dem Parkplatz; Vorher/Nachher des Realismus-Passes.

## 2026-11-29 – Kostüme, Trio und Konzertfoto mit dem 9B-Modell
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, FLUX.2 Klein 9B
- Ergebnis: Kostüm-Referenzen mit Logo-Schrift gelingen mit dem 9B-Modell deutlich besser als zuvor; drei Bandmitglieder lassen sich in einem Foto vereinen, ein Konzert-Handyfoto aus dem Publikum wirkt sehr authentisch.
- Schwierigkeiten: Bei vier Referenzen färbt ein Tageslicht-Selfie den Hintergrund; ob zusätzliche Fotos die Ähnlichkeit wirklich verbessern, lässt sich erst mit einer Gesichtsmetrik belegen.
- Entscheidungen: 9B für Kostüme und Ensemble; Referenzfotos der realen Person bleiben lokal.
- Bildvorschläge: Trio auf dem Parkplatz; Konzertfoto aus dem Publikum.

## 2026-11-29 – Gesichtsmetrik: Ähnlichkeit messbar machen
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python, InsightFace (ArcFace), ComfyUI
- Ergebnis: Das Studio kann jetzt die Gesichtsähnlichkeit eines erzeugten Bilds zu Referenzen als Zahl angeben. Gleiche Person liegt bei 0,5 bis 0,9, andere Personen bei etwa 0. Damit liess sich zeigen, dass zusätzliche reale Referenzfotos das Gesicht zur realen Person hin ziehen, aber vom freigegebenen KI-Charakter wegführen.
- Schwierigkeiten: Sonnenbrille und kleine Gesichter drücken die Werte; Schwellen müssen am eigenen Material kalibriert werden.
- Entscheidungen: Messwert ist nur ein Hinweis, die Freigabe bleibt beim Benutzer; ohne die realen Zusatzfotos arbeiten, wenn Konsistenz mit den freigegebenen Bildern wichtiger ist.
- Bildvorschläge: Tabelle der Ähnlichkeitswerte neben zwei Bildern.

## 2026-11-29 – Test mit einem komplett anderen Stil: Holzpuppen
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Qwen-Image-Edit-2511, FLUX.2 Klein 9B
- Ergebnis: Marionetten-Charakterboegen lassen sich direkt als Referenz nutzen; der Puppenstil bleibt erhalten, auch bei Rueckansicht und im Duo. Entscheidend ist eine ausdrueckliche Zuordnung, wer was haelt.
- Schwierigkeiten: Ohne klare Zuordnung vertauschte das Modell Mikrofon und Bass; das 9B-Modell mischte echte Menschen als Publikum in die Puppenwelt.
- Entscheidungen: Fuer stilisierte Figuren Qwen ohne Realismus-Modus; Prompt-Erkenntnisse im Leitfaden gesammelt.
- Bildvorschlaege: Puppen-Duo auf der Clubbuehne, Charakterbogen daneben.

## 2026-11-29 – Weitere Puppen-Tests: Band, Nahaufnahme, Fadenpuppe
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Qwen-Image-Edit-2511, FLUX.2 Klein 9B
- Ergebnis: Einzelfiguren, Nahaufnahmen und Strandszenen gelingen sehr gut, auch die Marionettenfaeden mit Spielleiste; ein Vierer-Bandbild klappt mit dem 9B-Modell besser als mit Qwen, das bei drei Figuren Merkmale vermischt.
- Schwierigkeiten: Gruppen mit mehreren Referenzen vermischen Figuren; Bildausschnitte aus Charakterboegen duerfen kein Nachbarbild enthalten.
- Entscheidungen: Bei Gruppen 9B nutzen oder Figuren einzeln erzeugen; Puppenbilder in eigenem sortiertem Ordner.
- Bildvorschlaege: Vierer-Band auf der Buehne, Moxxaro an den Faeden.

## 2026-11-29 – Szenen schrittweise aufbauen und Kontinuitaet pruefen
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Qwen-Image-Edit-2511, FLUX.2 Klein 4B/9B, InsightFace
- Ergebnis: Einzelne Figuren lassen sich nachtraeglich in eine fertige Buehnenszene einfuegen, ohne den Rest zu veraendern; die Buehne bleibt ueber mehrere Bilder konstant; ein offener Mund als Lipsync-Referenz gelingt sehr gut.
- Schwierigkeiten: Die Einstellungsgroesse (Totale/Nahaufnahme) wird kaum befolgt; beim Engine-Vergleich verzerrte die Bildausschnittsgroesse die Gesichtsmetrik.
- Entscheidungen: Metrik nur bei gleicher Gesichtsgroesse vergleichen; Einstellungsgroessen ueber Kamera-LoRA bzw. Zuschnitt loesen.
- Bildvorschlaege: Band-Aufbau in zwei Schritten; Kade mit offenem Mund.

## 2026-11-29 – Outfit-Tausch: vier Wege im Vergleich
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, FLUX.2 Klein 9B, Qwen-Image-Edit-2511, InsightFace
- Ergebnis: Ein T-Shirt auf einem fertigen Foto auszutauschen gelingt am natuerlichsten mit dem 9B-Modell (Gesicht bleibt, Schnitt passt). Die Maskenmethode laesst den Rest pixelgleich, uebernimmt aber die alte Schnittform; der Komplett-Edit mit Qwen veraendert zu viel.
- Schwierigkeiten: Weicher Hof um die Maske bei der ersten Variante; Messen ueber Gesichtsaehnlichkeit und Pixelabweichung machte die Unterschiede sichtbar.
- Entscheidungen: Kein LoRA-Training, stattdessen sehr gute Referenz- und Startbilder; Outfits per 9B-Edit.
- Bildvorschlaege: Vergleich der vier Varianten nebeneinander.

## 2026-11-29 – Referenzbilder fuer das Musikvideo lokal erzeugt
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, FLUX.2 Klein 9B/4B
- Ergebnis: Neun geplante Referenzbilder (Parkplatz, Auto aussen und innen, Requisiten, zwei Kostuembilder) wurden aus den vorhandenen Prompts in je 30 bis 65 Sekunden erzeugt; die Kette Ort -> Auto -> Innenraum haelt Ort und Details konstant.
- Schwierigkeiten: Texte auf Kleidung werden teilweise verdeckt; Formate 4:3/3:4 mussten ergaenzt werden.
- Entscheidungen: Sets, Requisiten und Kostueme mit dem 9B-Modell; Ergebnisse muessen vom Benutzer abgenommen werden.
- Bildvorschlaege: Parkplatz, Auto aussen und Auto innen nebeneinander.

## 2026-11-29 – Dieselbe Planung im Puppenstil
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Qwen-Image-Edit-2511, FLUX.2 Klein 9B
- Ergebnis: Aus der Planung der Referenzbilder fuer das Musikvideo wurde automatisch eine Version mit Holz-Marionetten erzeugt (Miniatur-Kulissen, puppengrosse Requisiten, kostuemierte Puppen). Im Probelauf stimmen Logos, Zubehoer und Orte, und die Serie bleibt ueber mehrere Bilder konsistent.
- Schwierigkeiten: Requisiten wirken noch wie echte Makrofotos; bei einer Figur blieben Reste der Bogen-Beschriftung im Bild.
- Entscheidungen: Zuordnung der Bandmitglieder zu Puppen nach Instrument (aenderbar); Projektmaterial bleibt ausserhalb des Repos.
- Bildvorschlaege: Die fuenf kostuemierten Puppen nebeneinander; Proberaum als Miniatur-Set.

## 2026-11-29 – MiniMax H3 Image: Gruppenbilder mit mehreren Referenzen
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, MiniMax H3 Image
- Ergebnis: Das Bildmodell von MiniMax liefert Szenen mit Ort und Figur sehr treu und setzte aus vier Referenzbildern eine fuenfkoepfige Puppenband zusammen; es braucht auf der 8-GB-Karte aber 3 bis 5 Minuten pro Bild und scheitert ab fuenf Referenzen am Speicher.
- Schwierigkeiten: Speicherfehler bei fuenf Referenzen (auch mit kleinen Bildern); Bildgroessen muessen durch 32 teilbar sein.
- Entscheidungen: H3 Image fuer Gruppen- und Ortsszenen, Klein 9B fuer schnelle Fotos; die 5070 Ti koennte mehr Referenzen schaffen.
- Bildvorschlaege: Die Puppenband mit fuenf Figuren; Kade auf dem Dach.

## 2026-11-29 – Was die KI-Arbeit am Studio theoretisch gekostet haette
- System: CachyOS Linux
- Werkzeuge: Claude Code (Modell Claude Sonnet 5.5), ccusage
- Ergebnis: Die Entwicklung des no0bz Production Studios (frueher Reference Studio) lief an diesem Tag in vier Claude-Code-Sitzungen. Nach API-Listenpreisen waeren dafuer rund 20,75 US-Dollar angefallen. Tokens gesamt: 127,4 Mio., davon 126,0 Mio. aus dem Zwischenspeicher gelesen, 1,0 Mio. dort neu geschrieben, 424 Tsd. Ausgabe und nur 834 direkte Eingabe. Der Aufwand besteht also fast nur aus wiederholtem Lesen von Projektkontext, nicht aus neu geschriebenem Text.
- Kosten (theoretisch): Claude Code, Claude Sonnet 5.5, 4 Sessions, 20,75 USD. Berechnet nach API-Listenpreisen, nicht tatsaechlich in Rechnung gestellt. Nur Sitzungen im Projektordner; Windows-Rechner und andere Projekte sind nicht enthalten.
- Schwierigkeiten: ccusage ordnet Codex- und OpenCode-Sitzungen keinem Projekt zu; deren Ordner passen nicht zum Studio, daher bleiben sie draussen (die Gesamtsumme aller KI-Werkzeuge auf diesem Rechner lag bei rund 44 USD). Lokale und kostenlose Modelle haben keinen Preis und fehlen in jeder Summe.
- Entscheidungen: Kosten kuenftig bei Meilensteinen je Rechner erfassen und nie rechneruebergreifend zusammenfuehren; Rohdaten bleiben in `reports/ccusage/`.
- Bildvorschlaege: Einfaches Balkendiagramm der Tokenarten (Cache-Lesen vs. Ausgabe); Kostenzahl als grosse Kennzahl.

## 2026-11-29 – Projektseite, Beitrag, Tagebuch und Testarchiv veroeffentlicht
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (Seitengenerator), ComfyUI-Testbilder
- Ergebnis: Das Studio hat auf brunzel.info eine eigene Projektseite mit neun Reitern, einen Blogbeitrag, acht Vorher-Nachher-Regler, ein Tagebuch mit 22 Etappen und ein Testarchiv aller Modelltests, deutsch und englisch.
- Schwierigkeiten: Bilder mit Referenzfotos einer realen Person blieben bewusst draussen; beim Gegenpruefen stimmten zwei Bildbeschreibungen zunaechst nicht mit den Bildern ueberein und wurden korrigiert.
- Entscheidungen: Offline-Entwurf zuerst, Veroeffentlichung erst nach ausdruecklicher Freigabe.
- Bildvorschlaege: Screenshot der Projektseite mit einem Vergleichsregler.

## 2026-11-30 – Studio-Oberflaeche: Referenzen waehlen, erzeugen, pruefen und freigeben
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (FastAPI), Browser-Test der Oberflaeche
- Ergebnis: Das Studio hat eine lokale Oberflaeche mit vier Seiten: Erzeugen (Referenzen mit Rollen, Engine, Format 16:9/9:16, Prompt-Vorschau mit Warnungen), Galerie mit Freigabe/Ablehnung jedes Bildes, Referenzbibliothek und Systemstatus. Die Gesichtsmetrik wird pro Bild als Hinweis angezeigt. 38 automatische Tests laufen durch; die Galerie wurde mit echten Testbildern geprueft.
- Schwierigkeiten: Erst nach Freigabe wurde ComfyUI gestartet; der Erzeugungslauf ueber die Oberflaeche (Qwen, eine Referenz, 9:16) klappte danach in 70 Sekunden. Andere Engines wurden ueber die Oberflaeche noch nicht einzeln getestet.
- Entscheidungen: Keine automatische Freigabe, ein Auftrag gleichzeitig, hoechstens vier Bilder pro Klick; Freigaben stehen in einer eigenen Datei neben dem Bild, Originale bleiben unveraendert; nur lokaler Zugriff.
- Bildvorschlaege: Screenshot der Galerie mit Freigabe-Buttons; Screenshot der Prompt-Vorschau.

## 2026-11-30 – Orte und Requisiten fuer die Referenzbibliothek erzeugen
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-Oberflaeche, ComfyUI, FLUX.2 Klein 4B und 9B
- Ergebnis: Mit dem Studio selbst wurden je Modell vier leere Orte (Probenraum, Clubbuehne, Kueche, Dachterrasse) und vier Requisiten (Bass, Mikrofon, Fernseher, Gitarre) erzeugt und per neuer Funktion "Als Referenz ablegen" in Modell-Unterordner der Referenzbibliothek kopiert. Das 9B-Modell braucht etwa 25 Sekunden je Bild, das 4B etwa 6.
- Schwierigkeiten: "Keine Personen" im Prompt wird nicht zuverlaessig befolgt (zwei Orte zeigen einen Menschen am Rand); der Text "Smartphone-Schnappschuss" erzeugt teils Handy-Bedienelemente im Bild.
- Entscheidungen: Ablegen ist keine Freigabe; Freigabe bleibt allein beim Benutzer. Lokale Bildordner sind in `.gitignore`.
- Bildvorschlaege: Uebersichtsbild 4B gegen 9B (Orte und Requisiten).

## 2026-11-30 – Referenzbilder direkt im Studio hochladen
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-Oberflaeche
- Ergebnis: Auf der Referenzen-Seite lassen sich ein oder mehrere Bilder hochladen. Sie landen in einem Ordner mit dem Namen der Figur oder des Ortes (Leerzeichen werden zu Bindestrichen), bestehende Dateien werden nie ueberschrieben. Die Referenzbibliothek ist damit nach Namen geordnet; die freigegebenen Kade-Bilder bleiben als eigener Ordner im Kade-Modus.
- Schwierigkeiten: keine.
- Entscheidungen: Hochgeladen wird nur in die konfigurierten Referenzordner; Dateinamen und Ordner werden bereinigt, damit nichts ausserhalb landet.
- Bildvorschlaege: Screenshot der Referenzen-Seite mit Upload-Feld.

## 2026-11-30 – Charakterkarten und Kartei im Studio
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-Oberflaeche
- Ergebnis: Jeder Referenzordner bekommt eine Karte wie in einer Schauspielerkartei: Hauptbild, Name, Rolle, Alter, Beschreibung, Aussehen, Outfit, Notizen und alle Bilder des Ordners. Zu jedem Bild stehen die Erstellungsdaten (Modell, LoRAs, Dauer, Seed, Prompt); sie werden automatisch aus dem Ergebnis uebernommen und lassen sich von Hand ergaenzen. Eine scrollbare Kartei zeigt alle Karten mit Filter und Suche.
- Schwierigkeiten: Aeltere Ergebnisse haben keine Dauer und keine Modellliste; sie koennen von Hand nachgetragen werden.
- Entscheidungen: Karteneintraege liegen als kleine Dateien neben den Bildern, Originale bleiben unveraendert.
- Bildvorschlaege: Screenshot der Kartei mit mehreren Karten.

## 2026-11-30 – Neue Studio-Oberfläche
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Vite, Node 26/npm, Python/FastAPI (unverändert), integrierter Browser der Claude-Desktop-App
- Ergebnis: Die lokale Oberfläche ist neu gestaltet: ruhig, bildzentriert, dunkel oder hell, auch für schmale Bildschirme. Bilder lassen sich groß ansehen, durchblättern und in Originalgröße prüfen. Die bisherigen Funktionen sind übernommen, die Schnittstelle zum Backend blieb unverändert. 51 automatische Tests sind grün. Die Schreibfunktionen wurden mit kopierten Daten und einem simulierten ComfyUI geprüft, eine echte Bilderzeugung mit der neuen Oberfläche steht noch aus.
- Schwierigkeiten: Wenn ein angeklickter Knopf nach der Aktion verschwand, reagierten die Tasten in der Bildansicht nicht mehr. Meldungen verdeckten außerdem Bedienelemente. Beides fiel beim Testen im Browser auf und ist behoben.
- Entscheidungen: Svelte und eigenes CSS statt großer Bibliotheken. Das gebaute Ergebnis liegt im Repository, damit der Betrieb ohne Node und Internet funktioniert. Neutrale Grautöne sollen die Bildfarben nicht verfälschen. Freigeben und Ablehnen geht nur per Klick, ohne Tastenkürzel.
- Bildvorschläge: Galerie und große Bildansicht (dunkel), Kartei im Raster, Vergleich alte und neue Oberfläche, schmale Ansicht (nur freigegebene Bilder zeigen).

## 2026-11-30 – Neues Design und neuer Name: no0bz Production Studio
- System: CachyOS Linux
- Werkzeuge: Claude Code (zwei Sitzungen: Funktionen mit Sonnet, Design mit Opus), Svelte/Vite fuer die Oberflaeche
- Ergebnis: Die Studio-Oberflaeche wurde im neuen, ruhigen und bildzentrierten Design neu gebaut; die gebaute Version liegt im Repository, der Betrieb braucht weiterhin kein Node. Das Projekt heisst jetzt offiziell no0bz Production Studio, das bisherige Reference Studio ist ein Modul darunter.
- Schwierigkeiten: Die Umbenennung betrifft zunaechst nur Texte und Oberflaeche; Repository-Name, Paketname und die Website bleiben bewusst vorerst unveraendert, damit der Windows-Rechner und bestehende Links nicht brechen.
- Entscheidungen: Alter Name bleibt in historischen Dokumenten; weitere Module (Character, spaeter Video) folgen unter dem gleichen Dach.
- Bildvorschlaege: Screenshot der neuen Oberflaeche (Galerie und Kartei), Logo-Zeile mit neuem Namen.

## 2026-11-30 – Einstellungen, ComfyUI-Steuerung und Live-Vorschau (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (zwei parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI (Mock), integrierter Browser der Claude-Desktop-App
- Ergebnis: Die Oberfläche hat eine Einstellungsseite mit Experten-Modus, eine ComfyUI-Steuerung mit Konsole, wählbare Auflösungen und eine Fortschrittsanzeige, in der das Bild sichtbar entsteht. Geprüft mit simulierten Endpunkten, Teile davon auch mit einer Kopie des neuen Backends. Echtes ComfyUI ist damit noch nicht getestet.
- Schwierigkeiten: Frontend und Backend entstanden gleichzeitig, deshalb muss die Oberfläche auch mit einem noch nicht neu gestarteten Server funktionieren. Der Abgleich mit dem echten Backend zeigte Details, die in der Absprache fehlten (z. B. Größen nur für den Experten-Modus).
- Entscheidungen: Ein Auftrag bleibt begrenzt (4 Bilder, im Experten-Modus 16), freigegeben wird weiter nur per Klick. Die Konsole zeigt die Ausgabe nur als Text an. Der Kade-Modus entfällt in der Oberfläche und soll später durch eine Einstellung pro Karte ersetzt werden.
- Bildvorschläge: Live-Vorschau während der Erzeugung, Konsole mit farbigen Meldungen, Einstellungsseite.

## 2026-11-30 – Warteschlange (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, integrierter Browser der Claude-Desktop-App
- Ergebnis: Aufträge mit unterschiedlichen Einstellungen lassen sich nacheinander anlegen, sortieren, pausieren und entfernen. Laufende Aufträge kann man abbrechen, ein Verlauf zeigt Ergebnisse und Fehler. Geprüft mit dem echten Warteschlangen-Code und simuliertem ComfyUI.
- Schwierigkeiten: Während der Rückfrage zum Abbrechen kann bereits der nächste Auftrag laufen. Die Oberfläche prüft deshalb direkt vor dem Abbruch, ob es noch derselbe ist. Dieser Fall trat im Test auf, und es wurde nichts Falsches abgebrochen. Noch offen: Fällt ComfyUI aus, schlagen die wartenden Aufträge nacheinander fehl.
- Entscheidungen: Höchstens 20 wartende Aufträge, einer läuft. Jeder Auftrag wird bewusst per Klick angelegt, nichts wird automatisch wiederholt oder freigegeben.
- Bildvorschläge: Warteschlange mit laufendem Auftrag, Verlauf mit fertigen, abgebrochenen und fehlgeschlagenen Aufträgen.

## 2026-11-30 – Bilderkennung und neue Kartei (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, CLIP ViT-B/32 (ONNX Runtime), InsightFace, integrierter Browser der Claude-Desktop-App
- Ergebnis: Das Studio schlägt für Referenzbilder Kategorie und Gruppe vor, die Erkennung läuft lokal auf der CPU. Bei den 34 Testbildern war die vorgeschlagene Kategorie immer richtig. Die Kartei ist nach Charakteren, Orten und Requisiten gegliedert. Ergebnisse lassen sich mit Name, Kategorie und Gruppe als Referenz ablegen.
- Schwierigkeiten: Beide Clubbühnen wurden als Probenraum erkannt, einige Porträts als Illustration. Die Stichprobe ist klein, deshalb bleiben es Vorschläge. Noch offen ist, dass die Gesichtserkennung auf einem neuen Rechner eigene Modelle laden kann.
- Entscheidungen: Kein Vorschlag ist vorausgewählt, und vor dem Verschieben wird gefragt. Der CLIP-Download startet nur per Klick. Vorhandene Gruppen werden durch einen Vorschlag ohne Gruppe nicht gelöscht.
- Bildvorschläge: Prüfdialog mit Vorschlägen für Instrumente, Kartei mit Reitern und Gruppen (nur freigegebene Bilder zeigen).

## 2026-11-30 – Studio-Backend: Warteschlange, Live-Vorschau, Bilderkennung, Uebersetzer
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, ONNX Runtime (CLIP, Opus-MT), InsightFace
- Ergebnis: Das Studio bekam eine Warteschlange fuer mehrere Auftraege mit Abbrechen, eine Live-Vorschau mit Fortschritt und Restzeit, Start/Stop und Konsole fuer ComfyUI, freie Aufloesungen, einen Experten-Modus mit VRAM-Erkennung, einen Uebersetzer (Deutsch nach Englisch), einen Prompt-Assistenten, eine Bilderkennung als Vorschlag fuer Kategorien sowie das Benennen und Pruefen einzelner Gesichter. Ein Vergleich von PyTorch mit CUDA 13 gegen CUDA 12.8 ergab nur etwa 5 bis 8 Prozent Zeitgewinn.
- Schwierigkeiten: Ein erster Geschwindigkeitsvergleich war ungueltig, weil noch eine zweite ComfyUI Speicher belegte; er wurde wiederholt. Ein Testlauf startete versehentlich die echte ComfyUI und wurde danach abgesichert.
- Entscheidungen: Bilderkennung und Uebersetzer laufen lokal auf der CPU; Downloads nur nach Bestaetigung; Vorschlaege werden nie automatisch angewendet.
- Bildvorschlaege: Screenshot der Live-Vorschau beim Erzeugen; Warteschlange mit mehreren Auftraegen.

## 2026-11-30 – Übersetzer, Prompt-Assistent und Gesichtervergleich (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, Opus-MT (ONNX Runtime), InsightFace, simuliertes Ollama, integrierter Browser der Claude-Desktop-App
- Ergebnis: Szenen lassen sich lokal übersetzen und verbessern. Der Vorschlag ist bearbeitbar und wird erst per Klick übernommen. In Bildern mit mehreren Personen kann man jedes Gesicht einem Charakter zuordnen und einzeln vergleichen. Im Testbild mit zwei Personen passten beide (0,58 und 0,65).
- Schwierigkeiten: Beschriftungen mehrerer Gesichter überdeckten sich und wurden aufgeteilt. Beim Prüfen fiel auf, dass das Backend auch Ollama-Adressen fremder Server annahm. Die Oberfläche blockiert sie, die Korrektur im Backend steht noch aus.
- Entscheidungen: Gesichter werden erst nach Klick gesucht, die Werte sind nur ein Hinweis. Der Übersetzer wird nur per Klick heruntergeladen. Ein Sprachmodell ist optional, bei Cloud-Modellen erscheint eine Warnung.
- Bildvorschläge: Vorschlag des Prompt-Assistenten, Gesichtervergleich mit zwei Personen (nur freigegebene Bilder zeigen).

## 2026-11-30 – Vergleich, Export und Einstellungen (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, simuliertes ComfyUI, integrierter Browser der Claude-Desktop-App
- Ergebnis: Zwei Ergebnisse lassen sich nebeneinander oder mit einer Trennlinie übereinander vergleichen. Freigegebene Bilder lassen sich exportieren. Pfade und Ports sind in der Oberfläche einstellbar, samt Neustart. Workflows, für die der VRAM nicht reicht, sind in der Oberfläche gesperrt und werden mit Grund angezeigt.
- Schwierigkeiten: Ein Neustart verwirft wartende Aufträge, und beim Speichern gehen Kommentare in der Konfigurationsdatei verloren. Auf beides weist die Oberfläche vorher hin. Der Neustart mit Portwechsel wurde an einer vollständig getrennten Kopie getestet.
- Entscheidungen: Freigeben und Ablehnen bleibt vorerst nur per Klick. Tastenkürzel dafür widersprechen dem freigegebenen Plan und brauchen eine Entscheidung des Benutzers. Exportiert werden nur freigegebene Bilder, mit einem Hinweis auf private Angaben in den Begleitdaten.
- Bildvorschläge: A/B-Vergleich mit Trennlinie, Auswahlleiste in der Galerie (nur freigegebene Bilder zeigen).

## 2026-11-30 – Papierkorb, Aufräumen und eigene Karten (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, integrierter Browser der Claude-Desktop-App
- Ergebnis: Charaktere, Orte und Requisiten lassen sich selbst anlegen, auch ohne Bild. Markierte Bilder oder ganze Bereiche kommen in einen Papierkorb. Er lässt sich getrennt davon endgültig leeren. Zum Aufräumen und Leeren gehören zwei Bestätigungen: Ordner und Zahlen prüfen, dann einen Text genau eintippen.
- Schwierigkeiten: Im ersten Entwurf war der erste Ordner im Löschdialog nicht zu sehen, weil der Dialog ans Ende gesprungen ist. Das ist behoben. Beim Prüfen fiel ein Fehler im Backend auf: Begleitdateien gleichnamiger Bilder können sich im Papierkorb überschreiben. Die Korrektur steht noch aus.
- Entscheidungen: Nichts ist vorausgewählt, und der Fokus liegt auf „Abbrechen“. Direkt vor dem Ausführen prüft die Oberfläche die Angaben noch einmal. Getestet wurde nur an einer getrennten Kopie, die Originale wurden per Prüfsumme verglichen.
- Bildvorschläge: Karte ohne Bild mit Platzhalter, Bereich „Aufräumen“ (ohne private Ordnerpfade zeigen).

## 2026-11-30 – Karten löschen und Aufräumen schneller finden (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, integrierter Browser der Claude-Desktop-App
- Ergebnis: Karten lassen sich einzeln oder zu mehreren in den Papierkorb legen, einzelne Bilder auch aus der Detailansicht. In den Einstellungen führen Sprungmarken direkt zum Aufräumen. Offene Seiten melden, wenn es eine neue Version gibt.
- Schwierigkeiten: Der Direktlink zum Aufräumen landete anfangs an der falschen Stelle, weil Bereiche der Seite erst nachladen. Die Position wird jetzt nachgeführt. Die Bildzahl einer Karte zählte keine Unterordner, beim Löschen wandern sie aber mit. Die Rückfrage zählt sie deshalb selbst.
- Entscheidungen: Ab vier Karten ist zusätzlich ein eingetippter Text nötig. Hat sich seit der Anzeige etwas geändert, wird nichts verschoben. Neu geladen wird nur nach Klick. Getestet wurde nur an einer getrennten Kopie.
- Bildvorschläge: Sprungmarken in den Einstellungen, Mehrfachauswahl in der Kartei (nur freigegebene Bilder zeigen).

## 2026-11-30 – Download-Katalog für Modelle (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, simulierter Download, integrierter Browser der Claude-Desktop-App
- Ergebnis: Ein Katalog zeigt, welche Modelle vorhanden sind oder fehlen, mit Größe, Lizenz und Quelle. Fehlende Modelle lassen sich nach einer Rückfrage laden, mit Fortschritt und Abbruch. Im Test wurde eine Datei mit falscher Prüfsumme verworfen. Getestet wurde nur mit simulierten Daten, es wurde kein Modell heruntergeladen.
- Schwierigkeiten: ComfyUI kennt manche Modellordner unter zwei Namen. Dadurch könnten vorhandene Modelle auf anderen Rechnern als fehlend gelten. Auf dem Testrechner werden alle gefunden, eine Prüfung beider Namen im Backend steht noch aus.
- Entscheidungen: Downloads starten nur nach Bestätigung, und es läuft immer nur einer. Direkt vor dem Start wird noch einmal geprüft, ob die Datei schon da ist. Dateien ohne Prüfsumme sind gekennzeichnet. Modelle von Civitai lädt man von Hand.
- Bildvorschläge: Download-Katalog mit Filter, laufender Download mit Fortschritt (ohne private Ordnerpfade zeigen).

## 2026-11-30 – Gesichts-Korrektur (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, InsightFace, simuliertes ComfyUI, integrierter Browser der Claude-Desktop-App
- Ergebnis: Einzelne Gesichter in einem Ergebnis lassen sich nach einer Charakterkarte korrigieren. Dabei entsteht immer ein neues Bild, das Original bleibt. Die Oberfläche zeigt die Ähnlichkeit vorher und nachher und öffnet beide Bilder im Vergleich. Geprüft wurde mit echter Gesichtserkennung, das Neuzeichnen war nur simuliert.
- Schwierigkeiten: Wird das korrigierte Gesicht nicht mehr erkannt, kann die Messung auf eine andere Person im Bild fallen. Im nachgestellten Test ergab das fälschlich 0,65, also „passt“. Die Oberfläche prüft deshalb die Stelle und warnt, im Backend steht die Korrektur noch aus.
- Entscheidungen: Die Freigabe macht weiterhin nur der Benutzer. Der Dialog rät von der Korrektur ab, wenn ein Gesicht schon gut passt. Das ComfyUI des Benutzers wurde für Tests nicht verwendet.
- Bildvorschläge: Korrektur-Dialog mit Referenzbildern, Vergleich mit dem Original (nur echte, freigegebene Ergebnisse, keine Testbilder).

## 2026-11-30 – Modulare Oberfläche, Mindestalter und Schutzanzeigen (Frontend)
- System: CachyOS Linux
- Werkzeuge: Claude Code (parallele Sitzungen für Frontend und Backend), Svelte 5, Vite, FastAPI, integrierter Browser der Claude-Desktop-App
- Ergebnis: Die Oberfläche baut ihre Navigation aus Modulen auf. Ein Testmodul ließ sich ohne Änderung am Grundgerüst einhängen. Charaktere haben ein festes Mindestalter von 18 Jahren. Die Herkunft von Referenzen und der Status des Schutzes realer Personen sind sichtbar.
- Schwierigkeiten: Bei vielen Seiten wurden Texte in der Seitenleiste abgeschnitten, und am Handy war eine Seite nicht erreichbar. Beides ist behoben. Die Prüfung zeigte außerdem, dass der Schutz von Minderjährigen und realen Personen im Backend noch nicht ausreicht.
- Entscheidungen: Die Frontend-Sitzung baut nichts, was sexuelle Bilder realer Personen ermöglicht. Weitere Funktionen für Erwachseneninhalte sind zurückgestellt, bis das Backend Minderjährige und reale Personen zuverlässig schützt.
- Bildvorschläge: Navigation mit Modulen, Altersfeld mit Hinweis (keine Bilder realer Personen zeigen).

## 2026-11-30 – Tagebuch als Zeitleiste und ChatGPT-Vorgeschichte auf der Website
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (Seitengenerator von brunzel.info)
- Ergebnis: Das Tagebuch der Projektseite ist eine Zeitleiste im Stil des Warum-Tagebuchs (22 Etappen, deutsch und englisch). Der Blogbeitrag hat einen neuen Abschnitt zur Vorgeschichte: Die Planung entstand im Gespraech mit ChatGPT, dazu ein von ChatGPT verfasstes Selbstinterview, im Text ausdruecklich als KI-generiert und nicht als echtes Interview gekennzeichnet.
- Schwierigkeiten: Der Generator kannte nur Zeitleisten fuer die Projekte Warum und Banjo Man; fuer Texte aus Markdown musste ein eigener Baustein her. Uhrzeiten gibt es im Entwicklungslog nicht, deshalb steht dort „Etappe n“.
- Entscheidungen: Aus dem Interview nur kurze, woertlich gepruefte Zitate uebernehmen; den vollen Text nicht veroeffentlichen.
- Bildvorschlaege: Screenshot der Zeitleiste mit den ersten Etappen.

## 2026-11-30 – Update-Beitrag, Oberflächen-Reiter und aktualisierter Aufwand auf der Website
- System: CachyOS Linux
- Werkzeuge: Claude Code, System-Chromium (Screenshots), ccusage, Python (Seitengenerator von brunzel.info)
- Ergebnis: Für die Website entstanden ein Update-Beitrag zur neuen Studio-Oberfläche, ein neuer Reiter „Die Oberfläche“ mit zehn Screenshots, die Tagebuch-Etappen 23 bis 30, zehn neue Einträge im Testarchiv und aktualisierte Zahlen im Reiter Aufwand: sechs Claude-Code-Sitzungen, 477 Millionen Tokens, theoretisch rund 97,57 US-Dollar (Sonnet 5.5 und Opus 5.5).
- Schwierigkeiten: Der Screenshot-Weg der Claude-Desktop-App liefert nur kleine Bilder; für volle Auflösung kam der System-Chromium zum Einsatz. Ein Rechnerneustart löschte den Arbeitsordner mit der Demo-Kopie, sie wurde neu aufgebaut.
- Entscheidungen: Screenshots stammen aus einer getrennten Demo-Kopie mit Puppenbildern und ohne Verbindung zum echten ComfyUI, damit keine Fotos realer Personen und keine privaten Pfade zu sehen sind. Der Erzeugen-Screenshot zeigt nur den oberen Teil, ohne die Schutzregel-Texte.
- Bildvorschläge: Galerie mit freigegebenen Bildern; Erzeugen mit drei Referenzen.

## 2026-11-30 – Startseite, Testmodus, Netzzugriff und neue Module
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (FastAPI, SQLite), Svelte/Vite, Browser-Pruefung an einer Test-Kopie
- Ergebnis: Das Studio hat eine Startseite mit Statistiken und Systemauslastung, einen Testmodus (ein Auftrag, mehrere Modelle, nach Modell sortiert), Sammel-Abbrechen in der Warteschlange, einen Menuepunkt „Charakter“ mit Erwachsenen- und Kinder-/Jugend-Bereich sowie Module fuer Requisiten und Orte. Optional gibt es Netzzugriff mit Passwort (aus dem Heimnetz oder ueber Tailscale) und einen Ollama-Server im eigenen Netz.
- Schwierigkeiten: Eine Ideen-Vorgabe (Schalter fuer Erwachsenen-Inhalt mit Fotos realer Personen) widersprach einer spaeteren Entscheidung und wurde nicht gebaut. Das Teststeuerfeld fiel in einer flexiblen Spalte auf Hoehe null zusammen.
- Entscheidungen: Netzzugriff standardmaessig aus, ohne Passwort startet er nicht; Ollama-Adressen nur im eigenen Netz.
- Bildvorschlaege: Startseite mit Auslastung; Testmodus-Auswahl in „Erzeugen“.

## 2026-12-01 – Testreihe der Modellkandidaten und Charakter-Editor Stufe 1
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Python, Svelte, InsightFace (Gesichtsmetrik)
- Ergebnis: Rund 200 Testläufe mit allen vorhandenen Workflows und zehn neuen Bausteinen ausgewertet (Gesichtsmetrik und Sichtprüfung): Charakter-Swap (Krea 2, H3, Qwen 2.1), H3-Charakterbogen aus einem Foto, Close-ups und Ausdrücke, Stil-LoRAs, SeedVR2-Upscale. Daraus entstand Stufe 1 des Charakter-Editors: aus einem Foto in drei freigegebenen Schritten ein Referenzpaket (Bogen, Close-ups, Ausdrücke).
- Schwierigkeiten: Auf 8 GB VRAM sind 5 Referenzen bei H3 grenzwertig, mehrere Läufe scheiterten am Speicher; der Körperbau-Slider wirkt nur im Text-zu-Bild, nicht zusammen mit Identity Edit. Ein ursprünglich geplanter Schalter für Erwachsenen-Inhalt mit Fotos realer Personen wurde nicht gebaut.
- Entscheidungen: Freigabe nur per Klick, Schritt für Schritt statt Kette; Erwachsenen-Inhalt nie mit Fotos realer Personen, nie mit Kindern.
- Bildvorschläge: Charakterbogen und Close-up-Reihe; Slider von schlank bis kräftig.

## 2026-12-01 – Charakter-Editor: „Mehr davon“
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (Krea 2 Identity Edit), Python, Svelte
- Ergebnis: An jeder Variante einer Figuren-Runde gibt es den Knopf „Mehr davon“: zwei neue Bilder derselben Person mit leicht anderer Haltung, in etwa fünf Minuten.
- Schwierigkeiten: Die Standard-Anweisung des Identity-Edit-Workflows („ersetze die Person“) liefert fast eine Kopie; erst eine Anweisung für eine neue Aufnahme derselben Person brachte Variation.
- Entscheidungen: Zwei statt vier Bilder je Runde wegen 145 Sekunden pro Bild; zählt als normale Runde (höchstens 12).
- Bildvorschläge: Ausgangsbild neben den beiden neuen Varianten.

## 2026-12-01 – Charakter-Editor: Export für Ref2Video
- System: CachyOS Linux
- Werkzeuge: Claude Code, Websuche (Vorgaben von MiniMax H3), Python (Pillow), Svelte
- Ergebnis: Das Referenzpaket einer Figur lässt sich in einen Ordner exportieren: bis zu neun freigegebene Bilder, nummeriert, mit Liste. Die vierer Reihen (Close-ups, Ausdrücke) werden in Einzelbilder zerlegt, weil ihr Seitenverhältnis über dem erlaubten liegt.
- Schwierigkeiten: Eine offizielle Anleitung von MiniMax fand sich nicht; die Grenzen (9 Bilder, 256 bis 5760 Pixel) stammen von Drittseiten.
- Entscheidungen: Export nur aus freigegebenen Bildern, immer in einen neuen Ordner, nie überschreiben.
- Bildvorschläge: Auswahl der Export-Bilder mit Nummern.

## 2026-12-01 – Ref2Video-Test mit einem echten Referenzpaket
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (MiniMax H3 Ref2VA), ffmpeg, InsightFace (Gesichtsmetrik)
- Ergebnis: Aus einer erfundenen Figur entstand ein Paket (Foto, Charakterbogen, Close-ups) und daraus kurze Videoclips mit zwei und mit fünf Referenzbildern. Sie laufen auf der 8-GB-Karte in 54 bis 150 Sekunden, Figur und Kleidung bleiben erhalten.
- Schwierigkeiten: Das Gesicht ist im kleinen Clip nur etwa 40 Pixel groß, die Gesichtsmetrik daher kaum aussagekräftig; bei größerer Auflösung mäßig (0,37 bis 0,43). Das Studio kann Videoergebnisse noch nicht ablegen, der Test lief über ein eigenes Skript.
- Entscheidungen: Test nur mit einer KI-Figur, nicht mit Fotos realer Personen; kein Upload zu einem Online-Dienst.
- Bildvorschläge: Bildfolge aus dem Clip neben dem Charakterbogen.

## 2026-12-01 – Ref2Video im Studio
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (MiniMax H3 Ref2VA), Python (FastAPI), Svelte, Browser-Prüfung an einer Test-Kopie
- Ergebnis: Im Charakter-Editor entsteht aus zwei bis fünf Paketbildern per Klick ein kurzer Clip. Das Studio legt Clip und Standbild zusammen ab, der Betrachter spielt ihn ab, Freigabe wie bei Bildern.
- Schwierigkeiten: Das Ergebnissystem kannte nur Bilder. Statt alles umzubauen, ist das Standbild das Ergebnis und der Clip liegt daneben, so bleiben Galerie, Freigabe und Papierkorb unverändert.
- Entscheidungen: Clips ohne Ton, Länge bis etwa 2,3 Sekunden, Freigabe nur per Klick; getestet mit einer erfundenen Figur.
- Bildvorschläge: Clip-Bereich im Editor; Betrachter mit Player.

## 2026-12-01 – Charakter-Editor: Upscale-Schritt
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (SeedVR2), InsightFace (Gesichtsmetrik), Svelte, Browser-Prüfung an einer Test-Kopie
- Ergebnis: Einzelne Bilder des Referenzpakets lassen sich mit einem Klick auf doppelte Größe bringen (Close-up 768 auf 1536 Pixel in etwa 30 Sekunden). Nach der Freigabe liegt eine Kopie in der Kartenmappe und ist im Export wählbar.
- Schwierigkeiten: Der ganze Charakterbogen ist für die 8-GB-Karte zu groß, er ist vom Upscale ausgenommen.
- Entscheidungen: Freigabe nur per Klick, Originale bleiben; die Gesichtsähnlichkeit bleibt fast gleich (0,65 auf 0,64).
- Bildvorschläge: Close-up vorher und nachher.

## 2026-12-01 – Charakter-Editor: Kinder-/Jugend-Modus
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (Krea 2 Turbo, MiniMax H3), Svelte, Browser-Prüfung an einer Test-Kopie
- Ergebnis: Der Editor kann jetzt auch erfundene Kinder- und Jugendfiguren (4 bis 17 Jahre) für Familiengeschichten, Märchen und Animation erstellen, wahlweise als Bilderbuch-Illustration oder im Foto-Stil, samt Charakterbogen und Close-ups. Alles bleibt jugendfrei und bekleidet.
- Schwierigkeiten: Wortlisten allein schützen nicht; deshalb gibt es feste Prompt-Vorlagen mit wenigen Textfeldern, strenge Begriffssperren und eine Freigabeliste von nur vier Workflows ohne frei wählbare LoRA. Erste Fassung nur mit Illustration, auf Wunsch um den Foto-Stil erweitert.
- Entscheidungen: Keine Fotos echter Kinder als Vorlage, kein Körper-Regler, kein Hochskalieren, keine Clips, keine Gesichts-Korrektur in diesem Bereich; jedes Ergebnis prüft und gibt der Benutzer selbst frei.
- Bildvorschläge: Charakterbogen im Aquarellstil (nur Illustration zeigen).

## 2026-12-01 – Gesichts-Korrektur für Videoclips
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (FLUX.2 Klein 9B), ffmpeg, InsightFace (Gesichtsmetrik), Python
- Ergebnis: Das Gesicht in einem erzeugten Clip lässt sich per Klick korrigieren: jedes Bild wird einzeln nach einem Porträt neu gezeichnet und der Clip neu zusammengesetzt. Gesichtsähnlichkeit im Mittel von 0,49 auf 0,91, ohne sichtbares Flackern; etwa 30 Sekunden je Bild.
- Schwierigkeiten: Mit einem Ganzkörperfoto als Vorlage wurde das Ergebnis deutlich schlechter; es braucht ein Porträt. Lange Clips dauern entsprechend (22 Bilder etwa 11 Minuten).
- Entscheidungen: Nicht für Kinder-/Jugend-Figuren, Ergebnis immer ungeprüft bis zur Freigabe per Klick, Original bleibt erhalten.
- Bildvorschläge: Gesicht im Clip vorher und nachher.

## 2026-12-01 – Video: Civitai-Workflow (MiniMax H3 + LTX-Upscaler) im Studio
- System: CachyOS Linux, RTX 3060 Ti 8 GB
- Werkzeuge: Claude Code, ComfyUI (MiniMax H3 Ref2VA, LTX-2.3-Distilled), ffmpeg zur Kontrolle
- Ergebnis: Ein fremder, sehr großer Community-Workflow wurde Schritt für Schritt geprüft und die nutzbare Kette als Studio-Workflow gebaut: kurzer Clip aus bis zu fünf Referenzbildern mit Ton, danach doppelte Auflösung (640 auf 1280 Pixel Breite). Läuft auf der 8-GB-Karte ohne Speicherfehler.
- Schwierigkeiten: Zwei je 21 GB große Modelle nacheinander, der erste Lauf braucht dadurch mehrere Minuten; die Installation zusätzlicher Erweiterungen (Interpolation, NVIDIA-Hochskalierung) wartet auf Freigabe.
- Entscheidungen: Nicht den ganzen Graphen nachbauen, sondern nur die Teile, die laufen; Audio- und Video-Referenzen später.
- Bildvorschläge: Einzelbilder vor und nach der Hochskalierung nebeneinander.
## 2026-12-01 – Kinder-/Jugend-Figuren: alle Schritte getestet und die Gesichts-Korrektur verbessert
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (Krea 2, MiniMax H3, SeedVR2, FLUX.2 Klein), InsightFace, ffmpeg, Svelte
- Ergebnis: Kinder- und Jugendfiguren können im Editor jetzt dieselben Schritte wie Erwachsene: Ausdrücke, Hochskalieren, kurze Clips, „Mehr davon“, Gesichts-Korrektur und Export. Alle Schritte liefen mit echten Bildern durch, die Ergebnisse waren unauffällig und bekleidet. Die freigegebenen Workflows lassen sich für Kinderkarten nur noch über den Jugend-Bereich nutzen.
- Schwierigkeiten: Die automatische Wahl der Referenz bei der Gesichts-Korrektur nahm ein Ganzkörperfoto und lieferte ein verzerrtes Gesicht; jetzt zählen nur Porträts. Bei Zeichnungen erkennt die Gesichtserkennung keine Gesichter, dort gibt es die Korrektur nicht.
- Entscheidungen: Jedes Ergebnis prüft und gibt der Benutzer selbst frei; keine Zusatzanweisungen bei der Korrektur von Kinderbildern; Körper-Regler, Make-up und Tattoos bleiben aus.
- Bildvorschläge: Ausdrücke-Reihe der Illustration und des Fotos.

## 2026-12-01 – Video: Musik und Tanzvideo als Referenz
- System: CachyOS Linux, RTX 3060 Ti 8 GB
- Werkzeuge: Claude Code, ComfyUI (MiniMax H3, LTX-2.3), ffmpeg
- Ergebnis: Das Studio kann jetzt zu den Referenzbildern auch Musik und bis zu drei Referenzvideos aufnehmen. Test: Eine Holzpuppe tanzt 12 Sekunden zur Musik und bewegt sich sinngemäß wie die Tänzerin im Referenzvideo (Aussehen und Kleidung werden nicht übernommen). Ergebnis in 2560x1408 mit 48 Bildern pro Sekunde und Ton, Rechenzeit 14 Minuten.
- Schwierigkeiten: 15 Sekunden gehen nur ohne den Hochskalierungsschritt (Speichergrenze der 8-GB-Karte); eine neue Torch-Version war nötig, damit zehn Sekunden überhaupt liefen.
- Entscheidungen: Referenzvideos werden automatisch auf 24 Bilder pro Sekunde und 12 Sekunden aufbereitet, das Original bleibt unverändert.
- Bildvorschläge: Tänzerin und Puppe in vier Einzelbildern nebeneinander.

## 2026-12-01 – Video-Seite im Studio
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte, ComfyUI, Browser-Prüfung
- Ergebnis: Das Studio hat eine eigene Seite „Video“: Referenzbilder auswählen, Musik und Bewegungs-Video hochladen, Länge und Qualität wählen, Clip erzeugen. Ohne den Hochskalierungsschritt gehen bis zu 15 Sekunden.
- Schwierigkeiten: Beim Testen merkt man, dass eine geöffnete Seite neu geladen werden muss, damit frisch hochgeladene Dateien in der Auswahl erscheinen; die Auswahl wird beim Öffnen der Seite gelesen.
- Entscheidungen: Musik ist wahlfrei; ohne Datei entsteht der Ton im Modell. Die Bildauswahl wird mit der Seite „Erzeugen“ geteilt.
- Bildvorschläge: Screenshot der Video-Seite mit ausgewählten Referenzen.

## 2026-12-02 – Praxistest: fünf Figuren tanzen im Central Park
- System: CachyOS Linux
- Werkzeuge: Claude Code, Charakter-Editor, MiniMax H3, Flux 2 Klein, ComfyUI
- Ergebnis: Vier Erwachsene (22, 24, 45, 66 Jahre) und ein Jugendlicher (17) wurden als Karteikarten angelegt, dazu der Ort „Central Park“ und eine Boombox. Daraus entstand ein zwölf Sekunden langer Tanzclip mit Musik, der saubere Ablauf ohne Hochskalierung gelang gut.
- Schwierigkeiten: Der Jugendliche kann im Video nicht mitspielen, die Video-Workflows sind für Jugendkarten bewusst gesperrt. Gelbe Punktmuster im Bild stammen aus dem ersten Rechenschritt und hängen am Zufallswert (anderer Wert behebt es); die größte Ausbaustufe füllte den Arbeitsspeicher, der Rechner hing und musste neu gestartet werden.
- Entscheidungen: Die größte Stufe geht jetzt nur bis zehn Sekunden, ein Wächter bricht Aufträge bei knappem Speicher ab.
- Bildvorschläge: Einzelbilder des sauberen Clips (Personen im Park mit Boombox).

## 2026-12-02 – Optimierung über Nacht: Videos ohne Punktmuster
- System: CachyOS Linux, RTX 3060 Ti 8 GB
- Werkzeuge: Claude Code, ComfyUI (MiniMax H3), eigener Bild-Prüfer (zählt auffällige gelbgrüne Pixel)
- Ergebnis: Eine automatische Testreihe mit zwanzig Videoläufen hat die Ursache für die Punktmuster gefunden: das neuere der beiden Turbo-Zusatzmodelle. Mit dem älteren blieben alle 14 geprüften Zufallswerte sauber, 12 und 15 Sekunden gehen ebenfalls. Außerdem wurde die Schutzregel für Jugendliche geprüft (10 von 10 Fällen) und ein Modellvergleich mit erfundenen Erwachsenen durchgeführt.
- Schwierigkeiten: Ein Fehler in der Dateiauswahl des Testskripts verfälschte die ersten Läufe (es wurde das Referenzvideo statt des Ergebnisses gespeichert) und musste erst gefunden werden.
- Entscheidungen: Das ältere Zusatzmodell ist jetzt Standard.
- Bildvorschläge: Vergleich Standard (mit Punkten) gegen das ältere Zusatzmodell (sauber) am selben Zufallswert.

## 2026-12-02 – Website-Entwurf: Video, Vorher-Nachher-Regler und Token-Verbrauch
- System: CachyOS Linux
- Werkzeuge: Claude Code, ffmpeg, System-Chromium, ccusage, Seitengenerator von brunzel.info
- Ergebnis: Offline-Entwurf mit Update-Beitrag und Reiter „Video“ (Clips mit Ton, Regler zum Punktraster, Charakter-Editor und neue Seiten). Gemessen: 9 Studio-Sitzungen, 909 Millionen Tokens, theoretisch 174,55 US-Dollar, davon 896 Millionen Cache-Lesen.
- Schwierigkeiten: Der hohe Verbrauch entsteht durch lange und parallele Sitzungen; das Wochenlimit des Benutzers stand bei 92 Prozent.
- Entscheidungen: Veroeffentlichung erst nach Freigabe. Laut Benutzer liegt eine Lizenz fuer MiniMax H3 vor; harmlose Videos mit erfundenen Jugendfiguren sind erlaubt.
- Bildvorschlaege: Punktraster vorher und nachher; Park-Clip.

## 2026-12-02 – Was Bilder und Videos in der Cloud gekostet hätten
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python, ffprobe, Websuche, fal.ai- und Higgsfield-Preisseiten
- Ergebnis: 621 lokal erzeugte Bilder und 75 MiniMax-H3-Videos (656 s) aus den Erzeugungsdaten gezählt und je Modell mit fal.ai-Listenpreisen gerechnet: theoretisch rund 54,70 Euro. Auf der Website veröffentlicht.
- Schwierigkeiten: Für MiniMax H3 Image und Qwen Image 2.1 wurde bei fal.ai kein Angebot gefunden (Näherung mit Qwen Image 3).
- Entscheidungen: Beim Studio fal.ai statt Higgsfield; auf der Statistik-Seite getrennt ausgewiesen.
- Bildvorschläge: Tabelle „Bild- und Videomodelle, theoretisch“ im Reiter Aufwand.

## 2026-12-02 – Studio-Oberfläche unter Windows eingerichtet
- System: Windows 11
- Werkzeuge: Claude Code, PowerShell, Python 3.14 (venv), pip, unittest, curl
- Ergebnis: Oberfläche startet lokal, 201 Tests laufen (1 übersprungen). Modelle vorhanden; 16 von 85 Workflows brauchen noch drei Custom Nodes.
- Schwierigkeiten: Startskript brach bei fehlenden Paketen mit PowerShell-Fehler ab; einige Tests setzten Linux voraus. Beides behoben.
- Entscheidungen: ComfyUI weder verändert noch gestartet; Custom Nodes erst nach Freigabe.
- Bildvorschläge: Screenshot der Systemseite der Oberfläche unter Windows.

## 2026-12-02 – Custom Nodes und erste Erzeugung unter Windows
- System: Windows 11
- Werkzeuge: Claude Code, Git, pip, ComfyUI 0.46.0, FLUX.2 Klein 4B, RIFE, NVIDIA RTX Video Super Resolution
- Ergebnis: Drei Custom Nodes installiert, alle 85 Workflows finden ihre Modelle, erstes Testbild und Hochskalierung laufen.
- Schwierigkeiten: Modelle in Unterordnern wurden wegen der Windows-Pfadschreibweise nicht gefunden; behoben.
- Entscheidungen: PyTorch unveraendert gelassen.
- Bildvorschläge: Testbild (roter Stuhl) aus dem ersten Windows-Lauf, neu zu erzeugen.

## 2026-12-02 – Zusatzfunktionen unter Windows
- System: Windows 11
- Werkzeuge: Claude Code, pip, ONNX Runtime, CLIP, Opus-MT, InsightFace
- Ergebnis: Gesichtsmetrik, Bilderkennung und Übersetzer eingerichtet und mit kurzer Probe geprüft.
- Schwierigkeiten: keine.
- Entscheidungen: Windows startet ohne Referenzordner; Praxistests macht der Benutzer selbst.
- Bildvorschläge: Systemseite der Oberfläche mit den drei Funktionen als bereit.

## 2026-12-03 – Website-Update kam nicht an
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python 3.11 und 3.14, curl
- Ergebnis: Die Kostentabelle ist seit dem 3.12. online.
- Schwierigkeiten: Eine neue Zeile im Website-Generator lief lokal (Python 3.14), aber nicht unter Python 3.11; die alte Fassung blieb dadurch online.
- Entscheidungen: Website vor dem Veröffentlichen auch mit Python 3.11 bauen und danach die Live-Seite prüfen.
- Bildvorschläge: keine.

## 2026-12-06 – Stiltransfer für H3: Nachtest mit Aquarell-Referenz
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, ffmpeg, eigene Skripte
- Ergebnis: Mit einem Aquarell-Porträt als Stilreferenz und einem Mann mit Hund im Sommerpark als Inhalt wirkt die Stiltransfer-LoRA eindeutig: Der Clip wird zum Aquarell (89 s mit 8 Schritten, 173 s mit 28), ohne die LoRA bleibt er ein Foto. Die Kombination mit der Turbo-LoRA ist in 8 Schritten fast so gut wie die lange Variante.
- Schwierigkeiten: Merkmale der Referenzfigur (graue Haare) übertragen sich auf die Figur im Clip; unsere Punktraster-Messung gibt im grünen Park falschen Alarm (helles Grün).
- Entscheidungen: Noch kein Studio-Workflow; Kandidat für eine feste Workflow-Variante.
- Bildvorschläge: Kontaktbogen Aquarell-Referenz mit zwei Clips mit und einem ohne LoRA.

## 2026-12-06 – Test: neuere Video-Beschleunigungs-LoRA und Stiltransfer für H3
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, ffmpeg, eigene Skripte (Punktraster-Prüfung, Bewegungsmaß)
- Ergebnis: Die neuere Turbo-LoRA v1.1 (8 Schritte) liefert saubere Clips, braucht aber das 1,75-fache an Zeit (ca. 9–10 statt 5,5 Minuten für 10 s) und bewegt die Figur rund 30 % weniger; die bisherige v0.1 bleibt Standard. Die Stiltransfer-LoRA bringt Anime-Optik von einem Referenzbild in den Clip (72 bis 179 s), bringt aber gegenüber der Bildreferenz allein keinen klaren Gewinn.
- Schwierigkeiten: Die früheren Testfiguren sind nicht mehr vorhanden, daher ein verkleinerter Aufbau; Punktraster trat in keinem der Läufe auf, der Test kann es also nicht widerlegen. Bei Stiltransfer „leckt“ Bildinhalt aus der Referenz (ein Buch) in den Clip.
- Entscheidungen: Keine Änderung am Studio-Standard; weitere Tests (anderer Stil, LTX-Ingredients) offen.
- Bildvorschläge: Kontaktbogen Stilreferenz mit drei Clip-Bildern; v0.1 gegen v1.1 nebeneinander.

## 2026-12-06 – Recherche: Video-LoRAs für Charakterkonsistenz und Clip-Nachbearbeitung
- System: CachyOS Linux
- Werkzeuge: Claude Code, Hugging-Face-API (lesend), Modellkarten, ComfyUI-Quellcode (nur gelesen)
- Ergebnis: Rund 30 Video-LoRAs für LTX-2.3, MiniMax H3 und Wan 2.2 verglichen (Größe, Lizenzfeld, nötige Nodes, Machbarkeit auf 8 GB VRAM). Drei Kandidaten für spätere Tests: neueres Turbo-LoRA für H3 (2 GB), LTX-Ingredients für Referenzbögen als Video (1,3 GB), H3-Stiltransfer (155 MB).
- Schwierigkeiten: Die LTX-Dateien sind bei Hugging Face gesperrt (Zustimmung nötig); die benötigten IC-LoRA-Knoten fehlen in ComfyUI 0.46.0 und brauchen ein Zusatzpaket. Nichts wurde getestet.
- Entscheidungen: Nur Recherche, keine Downloads; Wan 2.2 vorerst nicht (ca. 35 GB neue Basis ohne erkennbaren Mehrwert).
- Bildvorschläge: Keine (reine Recherche); ggf. Tabelle aus `docs/VIDEO_LORA_KANDIDATEN.md`.

## 2026-12-06 – Backend-Risiken geprüft
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (unittest), Git
- Ergebnis: Fünf als offen gemeldete Backend-Risiken (Ollama-Adressprüfung, Papierkorb-Überschreiben, Warteschlange bei ComfyUI-Ausfall, InsightFace-Download, VRAM-Sperre) im Code nachgeprüft: alle bereits behoben. Neu: Neustart wird bei laufendem Modell-Download abgelehnt. 204 Tests grün.
- Schwierigkeiten: Die Statusberichte der Oberfläche waren veraltet und nannten behobene Punkte weiter als offen.
- Entscheidungen: Die Regel für Erwachsenen-Inhalt bleibt bei der Benutzerentscheidung „mittlere Variante“ (nur erfundene Erwachsene).
- Bildvorschläge: keine.

## 2026-12-06 – Abnahmetest der Oberfläche mit echtem ComfyUI
- System: CachyOS Linux
- Werkzeuge: Claude Code, Browser-Pane, ComfyUI 0.46.0, FLUX.2 Klein 4B und 9B
- Ergebnis: ComfyUI lässt sich über die Oberfläche starten (ca. 14 s) und beenden. Ein 16:9-Bild entstand in 18 s mit Live-Vorschau; das Abbrechen eines Drei-Bilder-Auftrags leerte die ComfyUI-Warteschlange sofort.
- Schwierigkeiten: Native Auswahllisten sind im Browser-Pane nicht sichtbar, Bedienung per Tastatur nötig.
- Entscheidungen: Das Testbild bleibt „ungeprüft“; Freigabe oder Ablehnung macht der Benutzer.
- Bildvorschläge: Screenshot der Live-Vorschau bei Schritt 3 von 4, Screenshot der Konsole mit „Processing interrupted“.

## 2026-12-06 – Engine-Durchlauf mit Referenz
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI 0.46.0, InsightFace
- Ergebnis: Zehn Workflows (Qwen, FLUX.2 Klein 4B/9B, MiniMax H3 Image, Krea 2, Qwen 2.1) erzeugten dieselbe Szene mit einer erfundenen Figur als Referenz, alle fehlerfrei in 27 bis 153 s. Qwen erreichte die höchste Gesichtsähnlichkeit (ca. 0,6), die Kontrolle ohne Referenz nur 0,18.
- Schwierigkeiten: Pro Workflow nur ein Bild, die Werte sind Einzelbeobachtungen; Qwen 2.1 meldete 0,91, weil es die Referenz fast nachbaute.
- Entscheidungen: Ergebnisse als Eindruck eintragen, keine Rangliste behaupten.
- Bildvorschläge: Kontaktbogen der zehn Ergebnisse nebeneinander.

## 2026-12-06 – Mehrfachreferenzen in der Oberfläche
- System: CachyOS Linux
- Werkzeuge: Claude Code, Browser-Pane, ComfyUI 0.46.0, Qwen-Image-Edit-2511
- Ergebnis: Drei Referenzbilder einer erfundenen Figur ließen sich im Auswahldialog wählen, die Prompt-Vorschau zeigte den passenden Workflow samt Warnung, das Bild entstand in 78 s (Gesichtsähnlichkeit 0,67).
- Schwierigkeiten: Beim Planen übersehen, dass die meisten Workflows schon am 2026-12-01 getestet waren; die Wissensbasis hätte vorher gelesen werden müssen.
- Entscheidungen: Keine Wiederholung bereits getesteter Workflows; offen bleiben Segment-Swap und Fünf-Referenzen-Läufe.
- Bildvorschläge: Screenshot des Auswahldialogs mit nummerierten Referenzen.

## 2026-12-06 – LoRA-Inventar und Integrationsvorschlag
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (Safetensors-Header lesen), Websuche
- Ergebnis: 25 LoRAs im Studio-Ordner und weitere der eingebundenen alten Installation lesend erfasst (Basismodell, Rang, Nutzung in Workflows); Entwurf fuer Katalogfelder, Mehrfach-LoRA mit Staerke und Protokoll pro Bild; zehn Kandidaten recherchiert.
- Schwierigkeiten: Wichtige Workflow-LoRAs (Lightning, Turbo) liegen nur in der alten Installation; Lizenzen vieler Kandidaten waren per Suche nicht ermittelbar.
- Entscheidungen: Nichts geladen oder installiert; ComfyUI-Lora-Manager nicht empfohlen (zweites System). Auswahl der Kandidaten liegt beim Benutzer.
- Bildvorschlaege: Tabelle des LoRA-Inventars (Screenshot).

## 2026-12-06 – Drei LoRA-Kandidaten geladen, Konsistenz-LoRA getestet
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (Studio-Installation), InsightFace-Gesichtsmetrik
- Ergebnis: Klein-9B-Konsistenz-LoRA V2 gegen Staerke 0 (2 Seeds): Gesichtsaehnlichkeit 0,49 ohne, 0,47 mit LoRA, kein sichtbarer Vorteil beim Szenenwechsel. Pose- und Licht-LoRA nicht testbar ohne Zusatzschritte.
- Schwierigkeiten: Beide anderen LoRAs brauchen Vorverarbeitung (Pose-Map bzw. 3D-Rendering), die das Studio nicht hat.
- Entscheidungen: Nicht als Standard; zurueckgestellt, bis Pose-Map-Schritt gewuenscht ist.
- Bildvorschlaege: Kontaktbogen Referenz / ohne LoRA / mit LoRA.

## 2026-12-06 – LoRA-Verwaltung im Studio: Katalog, Protokoll, Auswahl, Pose
- System: CachyOS
- Werkzeuge: Claude Code, Python (unittest, FastAPI), Svelte/Vite, ComfyUI (Studio-Installation), InsightFace-Gesichtsmetrik, Browser-Pane
- Ergebnis: Eine Katalogdatei beschreibt jetzt alle 32 LoRAs (Basismodell, Trigger, Staerke, Lizenz, Pruefsumme, Teststatus). Jedes Bild protokolliert seine LoRAs samt Reihenfolge und Hash. Auf der Seite Erzeugen lassen sich bis zu drei LoRAs mit Staerkeregler zuschalten; Trigger-Woerter kommen nur auf Klick in den Prompt. Ein Lauf mit zwei Stil-LoRAs (Arcane + Devil May Cry) brauchte 28 s. Pilot mit Gesichtsmetrik: Zusatz-LoRAs bringen bei der Gesichtstreue keinen Gewinn (Konsistenz-LoRA eher weniger, 2 Seeds). Neuer experimenteller Pose-Workflow: folgt einem gezeichneten Strichskelett (Arme hoch, Beine gespreizt), die Person bleibt erkennbar.
- Schwierigkeiten: Die Pose-LoRA ist auf das Base-Modell trainiert, installiert ist nur die destillierte Fassung (lief trotzdem); ein Pose-Map-Schritt fehlt, es wurde ein Skelett selbst gezeichnet. Der erste Gesichtstest zeigte bei einem Bild eine Sonnenbrille, die die Metrik verzerrt. Beim Neustart des Studio-Servers wurde versehentlich die eigene Shell mit beendet (Prozess-Suche per Kommandozeile).
- Entscheidungen: Personen-LoRAs sind nie frei waehlbar, nur ueber feste Workflows; unbekannte Dateien gelten als nicht freigegeben; kein ComfyUI-Lora-Manager; Ein Pose-Map-Vorverarbeiter bleibt bis zur Freigabe des Benutzers offen. Nach Freigabe wurden anschliessend auch die fuenf alten LORA-Workflows auf die Auswahl umgestellt (Krea 2, Klein 4B und Qwen 2.1 mit echten Laeufen geprueft).
- Bildvorschlaege: Screenshot des LoRA-Blocks mit zwei aktiven LoRAs; Kontaktbogen Pilot (ohne / Konsistenz / UltraReal / beide); Pose-Skelett neben dem Ergebnis (`Bilder/Data/lora_tests_2026-12-06/pose/kontaktbogen_arme_hoch.png`).

## 2026-12-06 – Pose-Map aus Foto und Klein-Base-9B
- System: CachyOS Linux, RTX 3060 Ti 8 GB
- Werkzeuge: Claude Code, ComfyUI mit Custom Node comfyui_controlnet_aux (DWPose), Python/venv, InsightFace (Gesichtsmetrik), Git
- Ergebnis: Ein Foto wird jetzt in ein Skelett (Pose-Map) umgewandelt und steuert zusammen mit einer Referenzperson die Pose eines neuen Bildes. Verglichen wurden das schnelle Klein 9B (38 s je Bild) und die unverkuerzte Base-Variante (ca. 6 Minuten je Bild), je 3 Posen x 2 Seeds: beide folgen der Pose, die Base haelt sie etwas strenger, ist aber zehnmal langsamer und nicht besser bei der Gesichtstreue.
- Schwierigkeiten: Der Download der 10-GB-Base-Datei dauerte rund 15 Minuten; ein Foto ohne Person ergibt eine leere Pose-Map; das Studio verkettet beide Schritte in der Oberflaeche noch nicht.
- Entscheidungen: Die schnelle Variante bleibt Standard, Base nur bei Bedarf; DWPose als TorchScript, damit kein zusaetzliches onnxruntime noetig ist; Torch und bestehende Umgebungen blieben unveraendert.
- Bildvorschlaege: Kontaktbogen Pose-Map -> Ergebnis (oben schnell, unten Base), Foto neben seinem Skelett.

## 2026-12-06 – Pose-Map-Pruefung und Entscheidung zu Personen-LoRAs
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (unittest), Git
- Ergebnis: Pose-Workflows lehnen eine leere Pose-Map (Foto ohne Person) jetzt mit klarer Meldung ab, die Vorschau warnt vorher; 243 Tests ok.
- Schwierigkeiten: Ein bestehender Test nutzte ein komplett schwarzes Bild als Pose-Map und musste auf ein Skelett umgestellt werden.
- Entscheidungen: Personen-LoRAs bleiben nur ueber feste Workflows (Inhaltsregel bleibt technisch durchgesetzt).
- Bildvorschläge: Keine.

## 2026-12-06 – Foto zu Pose in einem Schritt
- System: CachyOS Linux, RTX 3060 Ti 8 GB
- Werkzeuge: Claude Code, Python (unittest, FastAPI), Svelte/Vite, ComfyUI mit DWPose, Browser-Pane, Git
- Ergebnis: Auf der Seite Erzeugen genuegt jetzt ein normales Foto als Pose-Quelle. Das Studio macht daraus selbst das Strichskelett, zeigt es als Zwischenergebnis, legt es in der Galerie ab und erzeugt damit das neue Bild (46 s gesamt). Ein Foto ohne Person wird nach 5 s mit klarer Meldung abgelehnt. Quellfoto und Skelett stehen im Protokoll des Bildes.
- Schwierigkeiten: Beim ersten Lauf fehlte der Pose-Baustein, weil das Studio ComfyUI mit der aelteren Python-Umgebung gestartet hatte; es nutzt jetzt dieselbe Umgebung wie das Startskript.
- Entscheidungen: Die Pose-Map wird nie verworfen, auch nicht die leere; Personen-LoRAs bleiben nur ueber feste Workflows.
- Bildvorschlaege: Foto, Skelett und Ergebnis nebeneinander; Screenshot des Blocks Pose-Quelle.

## 2026-12-06 – Nachprüfung Klein 9B (Anatomie, Schuh)
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (Pillow) zum Vergrößern
- Ergebnis: Das beim Engine-Durchlauf vermerkte Schuh- und Anatomie-Detail bei 2 Referenzen ist in der Vergrößerung nicht zu finden; Schuh, Hände und Tattoos sind stimmig.
- Schwierigkeiten: Nur ein Bild je Variante, keine Aussage über Streuung.
- Entscheidungen: Klein 9B bleibt nutzbar; weitere Seeds nur bei Bedarf.
- Bildvorschläge: Ausschnitt des Schuhs neben der Referenz.

## 2026-12-06 – Klein 9B: Streuung über vier weitere Seeds
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace
- Ergebnis: Vier weitere Bilder mit zwei Referenzen (je 36 s) zeigen keine Anatomie- oder Schuhfehler; Gesichtsähnlichkeit 0,45 bis 0,59, Mittel 0,52. Brust- und Halstattoos schwanken zwischen den Seeds.
- Schwierigkeiten: Füße sind in den Bildern meist nicht oder nur klein zu sehen, das Schuh-Detail ist daher nur eingeschränkt prüfbar.
- Entscheidungen: Klein 9B bleibt nutzbar; Ganzkörper-Prompt als nächster Schuhtest.
- Bildvorschläge: Kontaktbogen der vier Seeds.

## 2026-12-06 – Klein 9B: Schuhtest mit Ganzkörper-Prompt
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, Pillow
- Ergebnis: Vier Ganzkörperbilder (9:16) mit zwei Referenzen: Stiefel als sauberes Paar mit Schnürung und Sohle, keine Anatomiefehler. Die Schnürung ist nur ungefähr wie in der Referenz.
- Schwierigkeiten: Alle vier Posen sind fast identisch (steife Frontalstellung).
- Entscheidungen: Klein 9B bleibt für Ganzkörper nutzbar; Schuhdetails nicht als exakt annehmen.
- Bildvorschläge: Kontaktbogen der vier Seeds mit Stiefel-Ausschnitt.

## 2026-12-06 – Handy-Breite (375 px) der Seite Erzeugen
- System: CachyOS Linux
- Werkzeuge: Claude Code, Browser-Pane mit Handy-Viewport, Svelte/Vite
- Ergebnis: Die Seite Erzeugen mit Pose-Quelle-Block und LoRA-Auswahl ist bei 375 px bedienbar. Gefunden und behoben: Die LoRA-Liste verbreiterte die Seite wegen langer Dateinamen auf 467 px.
- Schwierigkeiten: Das Pane stellt die Handy-Größe nach Seitenwechseln zurück und muss neu gesetzt werden.
- Entscheidungen: Umbruch statt Abkürzung der Dateinamen; die feste Leiste mit „Bild erzeugen“ bleibt unverändert.
- Bildvorschläge: Screenshot der LoRA-Liste bei 375 px.

## 2026-12-06 – Segment-Swap-Neutest (Objekt ersetzen)
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, Qwen-Image-Edit-2511 mit SAM3.1-Textmaske
- Ergebnis: Ein Buch in der Hand wurde in zwei Läufen sauber durch eine rote Tasse ersetzt, der Rest des Bildes blieb auf Sicht unverändert (45 bis 117 s).
- Schwierigkeiten: Das Ergebnis hat eine andere Größe als die Quelle (1360x768), die Objektform wird nur ungefähr übernommen.
- Entscheidungen: Workflow bleibt für Objektaustausch empfohlen; der frühere Fehltest gilt als überholt.
- Bildvorschläge: Kontaktbogen Original, Seed 1, Seed 2.

## 2026-12-06 – Klein Base: weniger Schritte im Pose-Workflow
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, InsightFace, Testskript `pose_base_test.py`
- Ergebnis: Mit 8, 14 oder 20 statt 28 Schritten sehen die Pose-Bilder gleichwertig aus; die Zeit sinkt von 372 s auf 120 bis 270 s je Bild.
- Schwierigkeiten: Nur zwei Posen und ein Seed, die Gesichtsähnlichkeit streut ohne erkennbaren Trend.
- Entscheidungen: 14 Schritte als Kompromiss empfohlen, Standardwert und Standardmodell (distilled) unverändert.
- Bildvorschläge: Kontaktbogen 8/14/20/28 Schritte.

## 2026-12-06 – ComfyUI-Versionen im Protokoll
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (unittest), ComfyUI-API
- Ergebnis: Jedes neue Bild speichert jetzt, mit welcher ComfyUI-Version (0.46.0), PyTorch, Python und welchen Custom Nodes (mit Git-Commit) es entstand. Mit echtem ComfyUI an einem Klein-Bild und einer Pose-Extraktion geprüft; 251 Tests ok.
- Schwierigkeiten: Der Git-Stand der Custom Nodes wird direkt aus den Git-Dateien gelesen, damit kein externer Aufruf nötig ist; bei Ordnern ohne Git bleibt er unbekannt.
- Entscheidungen: Fehlende Angaben bleiben leer statt geraten; alte Protokolle werden nicht nachträglich verändert.
- Bildvorschläge: Ausschnitt eines Protokolls mit dem Block „environment“.

## 2026-12-06 – Modell-Hashes im Protokoll
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (unittest), ComfyUI-API
- Ergebnis: Jedes neue Bild speichert zu jeder Modelldatei Größe und SHA-256 (aus dem Katalog, wenn die Größe passt, sonst berechnet). Mit echtem ComfyUI an Klein 4B und der Pose-Extraktion geprüft; 256 Tests ok.
- Schwierigkeiten: Große Modelle (bis 21 GB) sollen vor einem Auftrag nicht gehasht werden; deshalb gilt der Katalog-Hash bei passender Größe, Dateien über 3 GB ohne Treffer bleiben ohne Hash.
- Entscheidungen: Ehrlich kennzeichnen, woher der Hash stammt; nichts raten.
- Bildvorschläge: Ausschnitt des Protokolls mit „model_files“.

## 2026-12-06 – Umgebungs- und Modellangaben im Ergebnis-Dialog
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte/Vite, Browser-Pane
- Ergebnis: Im Ergebnis-Dialog zeigt ein eingeklappter Block „Technik“ ComfyUI-Version, benutzte Custom Nodes und die Modelle mit Größe und Hash; bei älteren Bildern erscheint ein Hinweis. An einem neuen und einem alten Bild im Browser geprüft.
- Schwierigkeiten: Ein fehlendes Leerzeichen vor der Hash-Angabe fiel erst im Screenshot auf und wurde behoben.
- Entscheidungen: Hash gekürzt anzeigen, den vollen Wert als Tooltip.
- Bildvorschläge: Screenshot des aufgeklappten Blocks „Technik“.

## 2026-12-06 – Konsistenz-LoRA bei Bildbearbeitung
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace, Pillow
- Ergebnis: Die Konsistenz-LoRA für Klein 9B hält den Bildrahmen bei Edits (T-Shirt rot, Sonnenbrille) nicht, sondern zoomt das Bild; ohne LoRA bleibt der Rahmen erhalten. Vorteil nur: Die Stoffwaschung des Shirts bleibt erhalten. Acht Bilder, zwei Seeds.
- Schwierigkeiten: Die Pixelabweichung als Maß taugt nicht, wenn das Bild verschoben wird; die Sichtprobe war entscheidend.
- Entscheidungen: LoRA nicht als Standard und nicht für Bildrahmen-Edits; Nachtest mit anderer Auflösung und Stärke 0,5 möglich.
- Bildvorschläge: Kontaktbogen Quelle, ohne LoRA, mit LoRA.

## 2026-12-06 – Konsistenz-LoRA: Nachtest mit weniger Stärke und größerer Auflösung
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace, Pillow
- Ergebnis: Das Zoomen der Konsistenz-LoRA verschwindet bei größerer Auflösung (1088x1456) und Stärke 0,5; der Bildrahmen bleibt erhalten, die Stoffwaschung des Shirts auch. Ein Gewinn gegenüber dem Lauf ohne LoRA ist nicht belegt. Zwölf Bilder.
- Schwierigkeiten: Es fehlt noch der Vergleichslauf ohne LoRA bei der größeren Auflösung.
- Entscheidungen: LoRA bleibt kein Standard; nur mit Stärke 0,5 und großer Auflösung für Edits.
- Bildvorschläge: Kontaktbogen mit sechs Zeilen (Variante und Edit).

## 2026-12-06 – Konsistenz-LoRA: Vergleich ohne LoRA bei großer Auflösung
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace, Pillow
- Ergebnis: Klein 9B ohne die Konsistenz-LoRA hält bei 1088x1456 Bildrahmen und Gesicht besser als mit LoRA; die LoRA bewahrt nur die verwaschene Stoffstruktur. Damit ist die LoRA für Bildbearbeitung nicht empfohlen. Vier weitere Bilder.
- Schwierigkeiten: Pixelabweichung ist nur ein grobes Maß; Sichtprobe nötig.
- Entscheidungen: Katalogeintrag und Status entsprechend angepasst.
- Bildvorschläge: Kontaktbogen oben ohne, unten mit LoRA.

## 2026-12-06 – Produktionsintegration (Phase 5)
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (hashlib, zipfile), Svelte, Browser-Pane
- Ergebnis: Freigegebene Bilder lassen sich in einen Produktionsprojekt-Ordner kopieren: erst eine Vorschau, dann ein Klick. Das Studio schreibt nur in einen eigenen Unterordner, kopiert nur, prüft jede Datei per SHA-256 und überschreibt oder löscht nie etwas. Ein Manifest im Projekt und ein Vermerk im Studio ordnen jedes Bild beiden Orten zu; dazu ein Archiv als ZIP mit Liste.
- Schwierigkeiten: Der erste Durchlauf im Browser zeigte Scheinkonflikte, weil die kopierte Freigabedatei einen Zeitstempel enthielt, der sich nach dem Kopieren änderte. Behoben, mit eigenem Test.
- Entscheidungen: Registrierung in einer eigenen Datei, weil der Konfigurationseditor keine Tabellen-Arrays schreibt; Fotos realer Personen nur mit eigenem Häkchen.
- Echter Lauf: Ein neuer lokaler Projektordner wurde verbunden und drei freigegebene Charakterbögen mit Begleitdaten, Szenen und Referenzen kopiert (15 Dateien, alle Prüfsummen stimmen, ein zweiter Lauf kopiert nichts mehr).
- Bildvorschläge: Vorschau-Dialog „Bereitstellen“ mit Liste der Dateien.

## 2026-12-06 – Quality Control über das Gesicht hinaus
- System: CachyOS Linux
- Werkzeuge: Claude Code, CLIP (ONNX, CPU), Pillow, numpy
- Ergebnis: Neben der Gesichtsmetrik prüft das Studio jetzt Ausgabeformat, Schärfe und Belichtung und vergleicht Ort, Licht und Stil mit den Referenzen. Der Ortsvergleich trennt gleiche und fremde Szenen brauchbar (0,89 bis 0,99 gegen höchstens 0,79); bei Objekten und Kleidung trennt der Bildvergleich nicht, dort steht nur der Wert. Korrekturvorschläge erscheinen als Text, ausgeführt wird nichts.
- Schwierigkeiten: Wenig Testmaterial mit echten Fehlern; ein flaches Produktbild wurde fälschlich als unscharf gemessen.
- Entscheidungen: Hinweise statt Urteile, wo die Messung nicht trennt; keine automatische Freigabe oder Korrektur.
- Oberfläche: Im Ergebnis-Dialog gibt es jetzt den Block „Qualitätsprüfung“ mit Knopf, Status je Prüfung und Vorschlägen; im Browser geprüft, auch bei Handybreite. Ein Fehler beim ersten Bauen (Name verdeckte eine Svelte-Funktion) fiel erst im Browser auf.
- Korrekturlauf: Aus der Qualitätsprüfung lässt sich nach zwei Klicks (Auswahl, Bestätigung) ein Segment-Swap einreihen; es entsteht immer ein neues, ungeprüftes Bild, das Original bleibt. Echt getestet: Buch durch rote Tasse in 74 s, Rest des Bildes auf Sicht unverändert; ein falsches Stichwort wird dagegen ohne Warnung auf ein ähnliches Objekt angewendet.
- Abrundung: Neue Prüfung „Komposition“ (abgeschnittenes Gesicht). Die Schärfe-Schwellen wurden an künstlich verschlechterten Bildern bestätigt (starkes Weichzeichnen und Hochskalieren werden fast immer erkannt, JPEG-Artefakte nicht). Ein Fehler beim Zahlenformat (Komma statt Punkt am Satzende) fiel erst in der Oberfläche auf. Frisur bewusst nicht umgesetzt, weil eine belastbare Messung fehlt.
- Bildvorschläge: Qualitätsbericht zum Segment-Swap-Ergebnis (Buch gegen Tasse).

## 2026-12-06 – Konsistenz-LoRA: Edit ohne Prompt
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace, Pillow
- Ergebnis: Auch so, wie der Autor die LoRA beschreibt (leerer Prompt), bringt sie keinen Vorteil: Klein 9B gibt das Bild ohne LoRA schon fast unverändert zurück, mit LoRA wird es heller, bei voller Stärke ändert sich sogar der Gesichtsausdruck. Sechs Bilder.
- Schwierigkeiten: Ein möglicher Nutzen bei mehrfach hintereinander angewendeten Edits (Farbdrift) ist damit nicht ausgeschlossen, aber nicht getestet.
- Entscheidungen: Die LoRA wird im Studio nicht verwendet; Katalogeintrag bleibt „getestet, kein Nutzen“.
- Bildvorschläge: Kontaktbogen Quelle, ohne LoRA, 0,5, 1,0.

## 2026-12-06 – Standardisierte Testmatrix
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace, Pillow
- Ergebnis: Feste Matrix aus 4 Engines, 3 Szenen und 4 Seeds mit denselben Referenzen und Prompts, 48 Bilder ohne einen Fehler. Gesichtsähnlichkeit im Mittel: Qwen 0,78, Klein 4B und H3 Image je 0,61, Klein 9B 0,56. Zeit je Bild 14 s (4B) bis 55 s (Qwen).
- Schwierigkeiten: Die Gesichtsmetrik belohnt das Kopieren der Referenzpose und fällt bei gesenktem Kopf ab; sie ersetzt die Sichtprobe nicht.
- Entscheidungen: Matrix ist versioniert und wiederholbar; Standardwerte bleiben unverändert. Vorschlag für Version 2: Profil-Szene und Vergleich gegen alle Referenzen.
- Bildvorschläge: Kontaktbogen der Szene Bank und Buch (Zeilen Engines, Spalten Seeds).

## 2026-12-06 – Testmatrix Version 2 (Kopf gedreht, mehrere Vergleichsbilder)
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, InsightFace, Pillow
- Ergebnis: Vierte Szene mit gedrehtem Kopf (16 neue Bilder, kein Fehler) und die Gesichtsmetrik vergleicht jetzt mit drei Referenzbildern statt einem. Qwen bleibt vorn (0,70 bei gedrehtem Kopf, Gesamt 0,78), die übrigen Engines liegen bei 0,59 bis 0,63; die Rangfolge hängt also nicht am Kopfwinkel.
- Schwierigkeiten: Die Zahlen steigen durch die zusätzlichen Referenzen nur um 0,01 bis 0,03; bei gesenktem Kopf fällt Klein 9B weiterhin ab, obwohl die Person gleich bleibt.
- Entscheidungen: Standardwerte unverändert; Version 2 ist die Standard-Matrix für künftige Vergleiche.
- Bildvorschläge: Kontaktbogen der Szene „Kopf gedreht“.

## 2026-12-06 – Ideen-Sammlung: Prompt-Protokoll und Pose-Transfer für H3 Image
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, InsightFace, Pillow
- Ergebnis: Das Protokoll hält fest, welcher Prompt-Helfer und welches Ollama-Modell einen Text erzeugt haben. Eine kleine Pose-Transfer-LoRA (298 MB) bringt eine Figur in die Pose eines Fotos: stehende Posen klappen (30 bis 73 s je Bild), sitzende werden nicht übernommen.
- Schwierigkeiten: Gesichtsähnlichkeit bei Ganzkörperbildern nur 0,34 bis 0,51; die Metrik taugt dort wenig.
- Entscheidungen: Die LoRA bleibt wie andere Personen-LoRAs nur über einen festen Workflow nutzbar.
- Bildvorschläge: Kontaktbogen Pose-Vorlage und zwei Ergebnisse (Arme hoch, Bank-Pose).

## 2026-12-06 – SDXL-Engine mit NoobAI-XL für Anime und Comic
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI, Pillow
- Ergebnis: Neues Modell NoobAI-XL v1.1 (7,1 GB) als eigene Engine; Anime-, Comic- und Flachfarb-Bilder in etwa 10 s je Bild auf 8 GB VRAM, alle 6 Testbilder fehlerfrei.
- Schwierigkeiten: Gelegentlich erscheinen Pseudo-Schriftzüge im Bild; keine Referenztreue, nur Text-zu-Bild.
- Entscheidungen: Download mit Freigabe des Benutzers, Hash gegen Hugging Face geprüft; Lizenz (FAIPL mit Zusatzbedingungen) vor kommerzieller Nutzung prüfen.
- Bildvorschläge: Kontaktbogen Anime-Park, Comic-Action, Flachfarb-Portrait.

## 2026-12-07 – Stil-LoRA für die SDXL-Engine
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (Studio-Installation, nur gestartet und wieder beendet), Civitai (nur lesend), Python-Testskript
- Ergebnis: Die SDXL-Engine (NoobAI-XL) nimmt jetzt Illustrious-LoRAs an. Getestet: „Cartoon styles“ (Beta), 8 Bilder mit und ohne LoRA bei gleichen Seeds. Wirkung sichtbar, aber schwach (flachere Formen, kein klarer Cartoon-Look).
- Schwierigkeiten: Zwei der drei ausgewählten LoRAs (Flat Color, Add Micro Details) verlangen bei Civitai eine Anmeldung und sind noch nicht geladen.
- Entscheidungen: Nur Illustrious-Versionen, keine V-Pred-Versionen; Download nur mit Freigabe des Benutzers.
- Bildvorschläge: `Bilder/Data/sdxl_cartoon_lora_2026-12-07/kontaktbogen.png` (oben ohne, unten mit LoRA je Seed).
- Nachtrag: „Flat Color – Style“ v2 (vom Benutzer in den LoRA-Ordner gelegt, Hash geprüft) getestet: Stil klar sichtbar (flächig, ohne Konturlinien), Figuren werden teils kleiner. Bildvorschlag: `Bilder/Data/sdxl_flatcolor_lora_2026-12-07/kontaktbogen.png`. „Add Micro Details v7 (Illustrious)“ fehlt weiter.
- Nachtrag: „Add Micro Details“ v7 (Illustrious, vom Benutzer geladen, Hash geprüft) getestet: mehr Detail, aber Look wird halbrealistischer und die Komposition ändert sich. Bildvorschlag: `Bilder/Data/sdxl_microdetails_lora_2026-12-07/ausschnitt_park_seed1.png`.

## 2026-12-07 – LTX-Knoten für Referenzbogen-Clips
- System: CachyOS Linux
- Werkzeuge: Claude Code, Git, pip (ComfyUI-venv), ComfyUI
- Ergebnis: Das Knotenpaket ComfyUI-LTXVideo ist mit Freigabe des Benutzers installiert und lädt fehlerfrei; die für IC-LoRAs nötigen Knoten sind da. Die LoRA „Ingredients“ (Charakterbogen → Clip) fehlt noch, weil ihr Download bei Hugging Face eine Zustimmung des Benutzers verlangt.
- Entscheidungen: Abhängigkeiten vorab per Trockenlauf geprüft, Torch bleibt unverändert.
- Nachtrag: Erster Test von „Ingredients“ (Charakterbogen → Clip, LTX 2.3): zwei Clips mit 2 und 3 Sekunden, Kleidung, Haare und Tattoos stimmen mit dem Bogen überein, das Gesicht weicht aber ab (zu klein auf dem Bogen). Bildvorschlag: `Bilder/Data/ltx_ingredients_2026-12-07/a2_frames.png`.
- Nachtest „Ingredients“: Der Referenzbogen muss im Seitenverhältnis des Clips sein und die Gesichter groß zeigen. Mit einem neuen 2x2-Bogen (zwei Nahaufnahmen, zwei Oberkörper) stieg die Gesichtsähnlichkeit in drei Seeds von etwa 0,25 auf 0,6 bis 0,7. Schwäche: Der weiße Bogenhintergrund taucht in einem Clip auf. Bildvorschlag: `Bilder/Data/ltx_ingredients_2026-12-07/cmp_b_c.png` (Zeile 1 und 2 neuer Bogen, Zeile 3 alter Bogen).

## 2026-12-07 – Referenzbogen-Clips im Studio
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI mit ComfyUI-LTXVideo, Python (Pillow), Svelte-Oberfläche, Browser-Ansicht zur Prüfung
- Ergebnis: Das Studio baut aus 2 bis 4 Bildern selbst einen Referenzbogen und erzeugt daraus einen kurzen Clip mit Ton (LTX 2.3 Ingredients). Neuer Abschnitt auf der Video-Seite, drei neue Workflows, 13 neue Tests. Die Gesichtsähnlichkeit blieb in den Läufen mit großen Gesichtern bei etwa 0,7.
- Schwierigkeiten: Der Clip übernimmt die Ansichten der Bilder in ihrer Reihenfolge, bei vier Bildern dreht sich die Figur. Der Bogen muss das Seitenverhältnis des Clips haben, sonst werden die Gesichter zu klein.
- Entscheidungen: Der Bogen wird mit dem Ergebnis aufbewahrt; die Originale bleiben unverändert; die gesperrte LoRA bleibt ein manueller Download.
- Bildvorschläge: `Bilder/Data/ltx_ingredients_studio_2026-12-07/kontaktbogen_3_laeufe.png`.

## 2026-12-07 – Ingredients: Seed-Tests, Bogen aus Charakterkarte, Nachbearbeitung
- System: CachyOS Linux, RTX 3060 Ti 8 GB, 62 GB RAM
- Werkzeuge: Claude Code, ComfyUI (LTX-2.3 IC-LoRA Ingredients), InsightFace-Gesichtsmetrik, ffmpeg, Svelte-Oberfläche
- Ergebnis: 24 Clips aus Referenzbögen erzeugt (je 5 Seeds pro Konfiguration, ein 4-Sekunden-Clip in 122 s, ohne Speicherprobleme). Die Gesichtsähnlichkeit streut je Seed zwischen 0,44 und 0,71. Ohne Ortsangabe im Prompt übernimmt der Clip den weißen Bogen-Hintergrund. Neuer Knopf auf der Seite Video stellt den Bogen aus dem freigegebenen Referenzpaket einer Charakterkarte zusammen (zwei Nahaufnahmen, ein Oberkörper). Die Nachbearbeitung (Bildrate x2, Größe x2) funktioniert auch mit LTX-Clips samt Ton.
- Schwierigkeiten: Einzelne Läufe brauchten 150 statt 100 s (Ursache nicht untersucht); Windows ließ sich nicht testen.
- Entscheidungen: Zuschnitte werden als neue Dateien in der Karte abgelegt, nichts überschrieben, keine automatische Freigabe.
- Bildvorschläge: Kontaktbogen der Seed-Läufe, Oberfläche mit gefüllter Bilderliste.

## 2026-12-08 – Modelle laden mit Token und aus anderer ComfyUI kopieren
- System: Windows 11
- Werkzeuge: Claude Code, Python (FastAPI, unittest), Svelte/Vite, Browser-Ansicht zur Prüfung
- Ergebnis: Das Studio nimmt einen Hugging-Face-Token entgegen (nur lokal gespeichert), lädt auch eigene Hugging-Face-Links und kopiert Modelle aus einer anderen ComfyUI-Installation in die eigene. Die Kopie ist echt (keine Verknüpfung), überschreibt nichts und wird mit Prüfsumme gegen das Original geprüft. Ablauf mit Testdaten über die Oberfläche durchgespielt.
- Schwierigkeiten: Der echte Download mit Token gegen huggingface.co wurde nicht getestet (kein Token im Test).
- Entscheidungen: Token nie an Weiterleitungsziele senden; über eigene Links nur .safetensors/.gguf; Ziel ist der Modellordner der vom Studio benutzten ComfyUI-Installation.
- Bildvorschläge: Einstellungen → Modelle mit Kopier-Fortschritt.

## 2026-12-09 – Oberflächen-Lücken geprüft (Videoclip-Kopie, 375 px)
- System: CachyOS Linux
- Werkzeuge: Claude Code, Browser-Pane, Bash, isolierte Datenkopie des Studios, ComfyUI (mit Freigabe über die Oberfläche gestartet und beendet)
- Ergebnis: Die feste Aktionsleiste auf der Seite Erzeugen verdeckt bei 375 px am Scrollende nichts (Seitenbreite 375 px, kein Überlauf). Die Kopie eines freigegebenen Videoclips in ein Produktionsprojekt funktioniert in der Oberfläche (Vorschau führt `.mp4` auf, 5 Dateien kopiert, SHA-256 des Clips identisch, Manifest vollständig), geprüft mit einem Wegwerf-Projekt.
- Zusatz: Der Knopf „Hochskalieren“ (SeedVR2) im Charakter-Editor läuft: 1792×2400 → 3584×4800 in ca. 40 s. Die zunächst vermutete hängende Anzeige war nach Prüfung von Code und Zeitstempeln sehr wahrscheinlich kein Fehler (der Screenshot kam 2 s vor Auftragsende); die Meldung „ComfyUI nicht erreichbar“ war ein alter gespeicherter Fehler eines früheren Schritts. Ein echter, kleiner Fehler: die Konsolen-Anzeige wirft beim Verlassen der Seite System einen Konsolenfehler (fehlende Prüfung auf ein entferntes Element).
- Zusatz 2: Die Nachbearbeitung über die Seite Video (RIFE + RTX VSR) läuft: 768×448 mit 24 Bildern/s wird zu 1536×896 mit 48 Bildern/s, Ton bleibt, 7 s für einen 2-s-Clip, Original unverändert.
- Schwierigkeiten: Der Dialog „In Produktionsprojekt bereitstellen“ wählt standardmäßig das echte Projekt vor; für den Test musste das Ziel von Hand umgestellt werden. Dateinamen im Ziel enthalten bei flachen Ergebnisordnern den Ordnernamen doppelt.
- Entscheidungen: Nichts am echten Produktionsprojekt geändert; Registrierung gesichert und danach wiederhergestellt.
- Bildvorschläge: Dialog „In Produktionsprojekt bereitstellen“ mit Vorschau der fünf Dateien.

## 2026-12-09 – H3 Stil-Clip im Studio
- System: CachyOS Linux
- Werkzeuge: Claude Code, Browser-Pane, ComfyUI (mit Freigabe über die Oberfläche gestartet und beendet), pytest, Node/Vite für den Frontend-Bau
- Ergebnis: Die Style-Transfer-LoRA für MiniMax H3 ist jetzt ein fester Studio-Workflow mit eigenem Abschnitt „Stil-Clip“ auf der Seite Video: ein Stilbild plus Inhaltsbeschreibung ergeben einen Clip im Stil des Bildes. Mit einer Aquarell-Vorlage liefen ein 3-s- und ein 5-s-Clip in 95 bis 99 Sekunden ohne Fehler; der Stil ist deutlich, die Szene stimmt. Neuer Unit-Test, 342 Tests grün.
- Schwierigkeiten: Merkmale der Stilvorlage gehen teilweise in den Clip über (im 5-s-Clip graue Haare des Fischers auf der Vorlage); der Effekt der LoRA gegenüber einem Lauf ohne LoRA wurde in diesem Lauf nicht neu verglichen.
- Entscheidungen: Trigger der LoRA fest im Workflow, damit er nicht vergessen wird; LoRA nicht frei wählbar; nicht für den Kinder-/Jugend-Modus freigegeben; Workflow bleibt experimentell.
- Bildvorschläge: Kontaktbogen der Clips neben der Stilvorlage (`stil_clip_kontakt_v01_v02.png`), Abschnitt „Stil-Clip“ der Seite Video.

## 2026-12-09 – Quality Control: Kompression und Textreste
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (NumPy, Pillow), Tesseract, pytest
- Ergebnis: Die Qualitätsprüfung erkennt jetzt JPEG-Blockraster und mögliche Textreste im Bild. Das Raster-Maß wurde an 60 echten Bildern und künstlich verschlechterten Varianten kalibriert und trennt sauber; die Texterkennung hatte an 30 echten Bildern keinen Fehlalarm, findet eingeblendete Schrift aber nur etwa zur Hälfte.
- Schwierigkeiten: Rauschen lässt sich von Bildtextur nicht unterscheiden; deshalb nicht umgesetzt. Anatomiefehler brauchen ein eigenes Modell und echte Fehlerbilder.
- Entscheidungen: Alles bleibt ein Hinweis, keine automatische Ablehnung; Grenzen stehen offen in der Doku.
- Bildvorschläge: Qualitätsprüfung im Ergebnis-Dialog mit den neuen Zeilen.

## 2026-12-09 – Stil-Clip mit Anime-Vorlage
- System: CachyOS Linux
- Werkzeuge: Claude Code, Browser-Pane, ComfyUI (mit Freigabe gestartet und beendet), ffmpeg
- Ergebnis: Ein 3-s-Clip im Anime-Stil entstand in etwa 70 Sekunden; Cel-Shading und Farben der Vorlage sind deutlich zu sehen, die Szene stimmt.
- Schwierigkeiten: Haarfarbe und -länge der Vorlage gehen auf die neue Figur über, wie schon beim Aquarell-Test.
- Entscheidungen: Workflow bleibt experimentell; Hinweis, Vorlage mit passender Figur zu wählen.
- Bildvorschläge: Kontaktbogen Clip neben Anime-Vorlage (`stil_anime_kontakt_v01.png`).

## 2026-12-09 – Close-ups gegengeprüft
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI (mit Freigabe gestartet und beendet)
- Ergebnis: Die vier Close-ups (vorn, Dreiviertel, Profil, hinten) einer Testfigur zeigen vollständige Köpfe mit Schultern; ein früherer Befund „Ausschnitte nur bis zur Nase“ aus dem Windows-Test ließ sich mit dem Prompt des Charakter-Editors nicht nachstellen.
- Schwierigkeiten: Der Windows-Befund bleibt unerklärt, der damalige Prompt liegt nicht mehr vor.
- Entscheidungen: Prompt unverändert; bei Gelegenheit auf Windows gegenprüfen.
- Bildvorschläge: die Reihe der vier Close-ups (`closeups_jessy_v01_halb.png`).

## 2026-12-09 – Text auf Requisiten: Verneinung wirkte falsch herum
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI (mit Freigabe gestartet und beendet), Flux 2 Klein 9B
- Ergebnis: Der Prompt-Zusatz „no text“ ließ auf Kassette, Flasche und Buch in 5 von 8 Bildern Buchstaben erscheinen. Die positive Beschreibung „unprinted blank surfaces“ ergab in 16 Testbildern keinen einzigen Buchstaben und ist jetzt die Vorlage für Requisiten.
- Schwierigkeiten: Die eigene Texterkennung übersah die einzelnen großen Buchstaben, erst die Sichtprobe zeigte den Unterschied.
- Entscheidungen: Nur die Requisiten-Vorlage geändert; die Orte-Vorlage hat dieselbe Verneinung und wird erst nach einem Test angefasst.
- Bildvorschläge: Kontaktbogen mit den drei Prompt-Varianten (`kontaktbogen_A_B_C.png`).

## 2026-12-09 – Text auf Orten: derselbe Test, anderes Ergebnis
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI (mit Freigabe gestartet und beendet), Flux 2 Klein 9B
- Ergebnis: Bei den Orten bleibt Schrift auf Schildern mit oder ohne „no text“ im Prompt gleich; eine Variante mit „blank and unprinted“ entfernt sie, ersetzt sie aber durch weiße Platzhaltertafeln. Die Vorlage bleibt deshalb unverändert.
- Schwierigkeiten: Die automatische Texterkennung erkennt verzerrte Schilderschrift nicht; beurteilt wurde per Sichtprobe an Ausschnitten.
- Entscheidungen: Keine Änderung ohne klaren Gewinn; Schilder bei Orts-Referenzen gezielt prüfen oder ersetzen.
- Bildvorschläge: Ausschnitte A/B/C nebeneinander (`ausschnitte_A_B_C.png`).

## 2026-12-09 – Text im Bild erkennen: Vision-Modell statt Texterkennung
- System: CachyOS Linux
- Werkzeuge: Claude Code, Ollama mit Qwen3-VL 4B (lokal, mit Freigabe heruntergeladen), Tesseract, pytest, Browser-Pane
- Ergebnis: Ein lokales Bildmodell findet große Einzelbuchstaben auf Gegenständen und verzerrte Schilderschrift, die klassische Texterkennung verfehlt (5 von 5 bekannten Buchstaben, 11 von 12 Bildern mit Schildern, kein Fehlalarm auf 16 sauberen Bildern). Als optionale Einstellung im Studio eingebaut.
- Schwierigkeiten: Das Modell denkt immer nach und gab bei belebten Bildern zunächst leere Antworten (Token-Limit); ein knapper Prompt und ein größeres Budget lösten das. Es braucht 2 bis 31 Sekunden je Bild und teilt sich den Grafikspeicher mit ComfyUI.
- Entscheidungen: Standard bleibt aus; Bilder gehen nur an den lokalen Ollama, nie an den Text-Server im Heimnetz; Ergebnis bleibt ein Hinweis.
- Bildvorschläge: Einstellungsseite „Sprache und Erkennung“ mit dem neuen Feld.

## 2026-12-09 – Neue Oberfläche entsteht neben der alten
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Vite 8, Tailwind CSS 4, pytest, Browser-Pane
- Ergebnis: Die Studio-Oberfläche bekommt einen modernen Neubau, der unter `/next/` neben der bisherigen läuft (gleicher Server, gleiche Daten). Fertig ist das Fundament: Farb- und Formensprache, Seitenleiste, Befehlspalette (Strg+K), neue Startseite mit Auslastungsbalken und Lade-Platzhaltern; Handy-Layout geprüft.
- Schwierigkeiten: Die Logik der alten Oberfläche (Zustand, API, Adressen) wird mitbenutzt statt kopiert; das hält das Verhalten gleich, koppelt aber beide Fassungen.
- Entscheidungen: Neubau daneben statt Umbau, damit Fehler den Betrieb nicht treffen; Tailwind 4 ohne fertige UI-Bibliothek; Freigeben und Ablehnen bleiben ohne Tastenkürzel, auch in der Befehlspalette; umgeschaltet wird erst nach Abnahme.
- Bildvorschläge: Startseite alt und neu nebeneinander (dunkel und hell), Befehlspalette.

## 2026-12-09 – Neue Oberfläche: Seite „Erzeugen“
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Die wichtigste Seite des Studios ist in der neuen Oberfläche nachgebaut: Referenzen als Karten mit Nummern, Szene mit Übersetzen und Verbessern, Prompt-Vorschau, Einstellungen in einer festen Seitenleiste, Auftragsanzeige mit Zwischenbild. Am Handy liegen die Start-Knöpfe fest über der unteren Leiste. Ein Probelauf mit echten Daten (ohne ComfyUI) zeigte Auswahl, Vorschau und beide Breiten.
- Schwierigkeiten: Die Detailansicht zum Prüfen und Freigeben fehlt noch; ein Klick auf ein fertiges Bild verweist deshalb auf die bisherige Oberfläche. Das Erzeugen selbst wurde nicht getestet, weil ComfyUI aus war.
- Entscheidungen: Zustand und Startlogik bleiben aus der bisherigen Oberfläche, damit sich beide gleich verhalten; Freigabe nur per Klick.
- Bildvorschläge: Erzeugen alt und neu nebeneinander; Referenzauswahl; Handy-Ansicht mit fester Aktionsleiste.

## 2026-12-09 – Neue Oberfläche: Ansicht „Ergebnis“
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Das Prüfen eines Bildes ist in der neuen Oberfläche nachgebaut: große Bühne links, Angaben rechts, Freigeben und Ablehnen in einer festen Leiste unten. Blättern mit den Pfeiltasten, Originalgröße mit der Leertaste, Tastenhilfe, Qualitäts- und Gesichtsprüfung, Ablegen als Referenz. Am Handy liegt die Bühne oben und die Entscheidungsleiste unten.
- Schwierigkeiten: Der Dialog zum Korrigieren von Gesichtern und die Vergleichsansicht fehlen noch und verweisen auf die bisherige Oberfläche. Getestet wurde an einer Kopie von drei Bildern, damit keine echte Freigabe verändert wird; viele Funktionen der Ansicht blieben dabei ungeprüft.
- Entscheidungen: Freigeben und Ablehnen bleiben ohne Tastenkürzel, auch in der neuen Ansicht.
- Bildvorschläge: Ergebnisansicht alt und neu nebeneinander; Handy-Ansicht mit Entscheidungsleiste.

## 2026-12-09 – Neue Oberfläche: Seite „Galerie“
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Die Galerie ist in der neuen Oberfläche nachgebaut: Bildraster mit Statusmarken, Filter, Mehrfachauswahl mit schwebender Aktionsleiste, Export und Bereitstellung im Produktionsprojekt mit Vorschau. Ein Probelauf an einer Kopie von drei Bildern bestätigte Auswahl, Filter, Export und die Handy-Ansicht.
- Schwierigkeiten: Die Vergleichsansicht fehlt noch und verweist auf die bisherige Oberfläche; Bereitstellen und Papierkorb blieben ungetestet, damit keine echten Daten verändert werden.
- Entscheidungen: Zielprojekt wird bei der Bereitstellung bewusst nicht vorausgewählt; Papierkorb statt Löschen.
- Bildvorschläge: Galerie alt und neu nebeneinander; Auswahlleiste mit zwei markierten Bildern.

## 2026-12-09 – Neue Oberfläche: Vergleichsansicht
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Zwei Bilder lassen sich in der neuen Oberfläche nebeneinander oder übereinander mit verschiebbarer Trennlinie vergleichen, samt Angaben und Entscheidung je Bild. Die Galerie und der Link „Mit Original vergleichen“ öffnen die neue Ansicht.
- Schwierigkeiten: Getestet an einer Kopie von drei Bildern; Ablehnen, Maus-Ziehen der Trennlinie und der Weg über korrigierte Bilder blieben ungeprüft.
- Entscheidungen: Freigeben und Ablehnen bleiben ohne Tastenkürzel.
- Bildvorschläge: Übereinander-Ansicht mit Trennlinie; Handy-Ansicht.

## 2026-12-09 – Neue Oberfläche: Seite „Warteschlange“
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Die Warteschlange ist in der neuen Oberfläche nachgebaut: wartende Aufträge mit Reihenfolge, Verschieben, Markieren und Entfernen (jeweils mit Rückfrage), Pausieren, Leeren, Abbrechen und ein Verlauf der letzten Aufträge.
- Schwierigkeiten: Laufender Auftrag und Verlauf blieben ungetestet, weil dafür ComfyUI laufen müsste. Getestet wurde mit pausierter Warteschlange und drei Probeaufträgen an einer Datenkopie.
- Entscheidungen: ComfyUI wird für Tests nicht gestartet.
- Bildvorschläge: Warteschlange alt und neu nebeneinander.

## 2026-12-09 – Neue Oberfläche: Seite „Kartei“
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Die Kartei ist in der neuen Oberfläche nachgebaut: Reiter je Kategorie mit Trefferzahlen, Suche, Gruppenfilter, Kartenraster mit Mehrfachauswahl, Dialog „Neue Karte“ und das Verschieben ganzer Karten in den Papierkorb mit Rückfrage.
- Schwierigkeiten: Die Referenzordner gehören nicht zur Testkopie, deshalb wurde nur lesend geprüft; Anlegen und Löschen blieben ungetestet. Die Kartenansicht fehlt noch und verweist auf die bisherige Oberfläche.
- Entscheidungen: Keine Schreibtests an echten Referenzordnern.
- Bildvorschläge: Kartei alt und neu nebeneinander; Handy-Ansicht mit Reitern.

## 2026-12-09 – Neue Oberfläche: Ansichten „Karte“ und „Referenz“
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Die Kartenansicht ist nachgebaut: große Bühne mit Vorschauleiste, Kartenangaben, Bearbeiten, Hochladen, Dateiverwaltung (verschieben, umbenennen, Papierkorb) und Bildinfos. Dazu die einfache Ansicht für Bilder ohne Kartenordner.
- Schwierigkeiten: Weil die Referenzordner echte Daten sind, wurde nur lesend getestet; alle Schreibaktionen sind ungeprüft.
- Entscheidungen: Keine Schreibtests an echten Referenzdaten; Prüfung der Schreibaktionen nur mit eigener Testkarte, wenn der Benutzer das möchte.
- Bildvorschläge: Kartenansicht alt und neu nebeneinander.

## 2026-12-09 – Neue Oberfläche: alle restlichen Seiten
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte 5, Tailwind CSS 4, Vite 8, Browser-Pane
- Ergebnis: Referenzen, Charakter, Requisit, Ort, Video, Einstellungen, System und der Dialog „Gesicht korrigieren“ sind in der neuen Oberfläche nachgebaut. Damit ist die Paritäts-Checkliste vollständig; die bisherige Oberfläche bleibt bis zur Abnahme der Standard.
- Schwierigkeiten: Referenzordner sind echte Daten und ComfyUI blieb aus, deshalb wurde nur lesend geprüft (Rendern, Dialoge öffnen, 375 px ohne Überlauf). Schreibaktionen, Starten von Aufträgen, Downloads und Aufräumen sind ungeprüft.
- Entscheidungen: Logik aus dem bisherigen Frontend wird per Alias weiterverwendet, nur die Darstellung ist neu; Umschalten erst nach Freigabe durch den Benutzer.
- Bildvorschläge: Einstellungen und System alt und neu nebeneinander; Video-Seite auf dem Handy.

## 2026-12-09 – Neue Oberfläche ist jetzt Standard
- System: CachyOS Linux
- Werkzeuge: Claude Code, FastAPI, Vite 8, Browser-Pane
- Ergebnis: Nach der Abnahme liefert das Studio die neue Oberfläche unter der Hauptadresse aus; die bisherige bleibt als Rückfall unter „/alt/“ erreichbar, alte Lesezeichen auf „/next/“ werden umgeleitet.
- Schwierigkeiten: Keine; relative Pfade im Build machten das Verschieben der Adressen unkompliziert.
- Entscheidungen: Die alte Oberfläche bleibt vorerst bestehen und wird erst später entfernt.
- Bildvorschläge: Neue Startseite als Titelbild.

## 2026-12-09 – Alte Oberfläche entfernt
- System: CachyOS Linux
- Werkzeuge: Claude Code, Git, Vite 8, Browser-Pane
- Ergebnis: Die frühere Oberfläche ist aus dem Projekt entfernt; die neue trägt jetzt die Standardordner und wird unter der Hauptadresse ausgeliefert. Alte Adressen leiten um.
- Schwierigkeiten: Die neue Oberfläche nutzte noch Logik und ein Symbol-Bauteil aus dem alten Ordner; diese wurden vorher in die neue verschoben.
- Entscheidungen: Frühere Stände bleiben über die Git-Historie erreichbar.
- Bildvorschläge: keine.

## 2026-12-09 – LTX Deblur: unscharfe Clips schärfen
- System: CachyOS Linux, RTX 3060 Ti 8 GB, 62 GB RAM
- Werkzeuge: Claude Code, ComfyUI mit Custom Node ComfyUI-LTXVideo, LTX-2.3-IC-LoRA Deblur, ffmpeg, InsightFace
- Ergebnis: Ein absichtlich unscharf gerechneter Clip wird in 69 s (73 Bilder, 768×448) wieder deutlich schärfer; Motiv und Bewegung bleiben, Schärfemaß etwa 5 → 15 (Original 39). Individuelle Details wie Nasenring oder Leberfleck kehren nicht zurück, das Modell erfindet Details.
- Schwierigkeiten: Die LoRA liegt bei Hugging Face hinter einer Zustimmung; der Download scheiterte, der Benutzer legte die Datei selbst ab. Das Stopp-Skript ist noch ein Platzhalter.
- Entscheidungen: brauchbar mit Grenzen, kein Studio-Workflow, bis Bedarf besteht.
- Bildvorschläge: Kontaktbogen Original / unscharf / drei Deblur-Seeds (Bild 36).

## 2026-12-09 – LTX Deblur als Studio-Workflow
- System: CachyOS Linux, RTX 3060 Ti 8 GB
- Werkzeuge: Claude Code, ComfyUI mit ComfyUI-LTXVideo, ffmpeg, unittest, Svelte/Vite
- Ergebnis: Der zuvor nur per Skript getestete Deblur-Ablauf läuft jetzt als Workflow im Studio. Auf der Seite Video wählt man einen Clip aus der Galerie, beschreibt die Szene, und das Studio berechnet Größe und Länge aus dem Clip. Lauf über die Studio-API: 87 s für 49 Bilder bei 768×448.
- Schwierigkeiten: Die LoRA bringt nur etwa 40 % der Originalschärfe zurück und erfindet Details; der Ton wird neu erzeugt. Clips mit 48 Bildern/s werden abgelehnt, weil das Modell mit 24 rechnet.
- Entscheidungen: Größe und Länge aus dem Quellclip statt fester Vorgaben; Hinweis in der Oberfläche auf die Grenzen; als experimentell gekennzeichnet.
- Bildvorschläge: Screenshot des Abschnitts „Unscharfen Clip schärfen“; Vorher-Nachher-Kontaktbogen (`kontaktbogen_bild36.png` aus dem Test).

## 2026-12-09 – Modell- und LoRA-Wahl für Requisiten und Orte, Text zu Bild
- System: Windows 11
- Werkzeuge: Claude Code, Svelte/Vite, Python (pytest), eingebauter Browser
- Ergebnis: Requisiten und Orte lassen sich jetzt mit wählbarem Modell (FLUX.2 Klein 9B/4B, Krea 2, NoobAI-XL) und bis zu drei passenden LoRAs erzeugen. Neu ist die Seite „Text zu Bild“ mit derselben Auswahl.
- Schwierigkeiten: Der LoRA-Workflow für Klein 9B hat eine Detail-LoRA fest eingebaut; das Studio schaltet darum nur bei aktiver LoRA auf ihn um.
- Entscheidungen: Die LoRA-Liste kommt aus dem bestehenden Katalog und zeigt nur LoRAs der Basis des gewählten Modells; die Prüfung bleibt auf dem Server.
- Bildvorschläge: Screenshot der Seite „Requisit erzeugen“ mit aufgeklappter LoRA-Liste.

## 2026-12-10 – Erster echter Lauf der Modell- und LoRA-Wahl
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI, Studio-API, Python (pytest, Pillow)
- Ergebnis: Die am Vortag auf Windows gebaute Modell- und LoRA-Wahl lief erstmals mit ComfyUI: elf Bilder mit FLUX.2 Klein 9B/4B, Krea 2 und NoobAI-XL, jeweils mit und ohne Stil-LoRA, dazu je ein Requisit und ein Ort. Alle Aufträge liefen fehlerfrei, die Stil-LoRAs wirkten meist deutlich (Pixel Art, Aquarell, Flat Color, Wetplate).
- Schwierigkeiten: Beim Requisit war der gewählte Stil nicht zu sehen; der Ort zeigte wieder verzerrte Schrift auf einem Schild. Eine Detail-LoRA, die als fest eingebaut galt, stand im Workflow tatsächlich auf Stärke 0 und war deshalb in der Auswahl gesperrt.
- Entscheidungen: LoRAs mit Stärke 0 gelten nicht mehr als fest und sind wählbar; Krea 2 und NoobAI-XL bleiben experimentell.
- Bildvorschläge: Kontaktbogen der zehn Leuchtturm-, Laternen- und Bahnsteig-Bilder im Vergleich der Modelle.

## 2026-12-10 – Stil-LoRAs bei Requisiten wirken jetzt
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI, Studio-API, eingebauter Browser, Python (pytest, Pillow)
- Ergebnis: Eine gewählte Stil-LoRA war beim Requisit nicht zu sehen. Vergleichsläufe zeigten: Die Vorlage des Moduls (neutraler Hintergrund, weiches Licht, Produktfoto) hält das Bild fotografisch, egal wo der Stil-Trigger steht. Ist jetzt eine Stil-LoRA aktiv, nimmt das Studio eine eigene Stil-Vorlage; Arcane, Pixel Art und Aquarell kommen damit klar durch, der Hintergrund bleibt sauber.
- Schwierigkeiten: Ganz ohne Vorlage wirkte der Stil, brachte aber Tisch, dunklen Hintergrund und eine Signatur ins Bild; eine kürzere Vorlage war unzuverlässig.
- Entscheidungen: Umschaltung nur bei LoRAs vom Typ „Stil“ (Detail-LoRAs behalten die Foto-Vorlage); Orte unverändert.
- Bildvorschläge: Kontaktbogen Laterne – Foto-Vorlage gegen Stil-Vorlage mit Arcane, Pixel Art und Aquarell.

## 2026-12-10 – MiniMax H3 Image für Text zu Bild
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI, Studio-API, eingebauter Browser, Python (pytest, Pillow), nvidia-smi
- Ergebnis: H3 Image war im Studio bisher nur mit Referenzbildern nutzbar. Ein neuer Workflow ohne Referenz macht das Modell auf „Text zu Bild“, bei Requisiten und Orten wählbar. Die Bilder sind fotografisch und sauber; nach dem ersten Laden braucht ein Bild nur 5–9 Sekunden.
- Schwierigkeiten: Eine Detailvorgabe (Riss im Glas einer Laterne) setzte H3 nicht um. Die erste Beschriftung „langsam“ stimmte nicht und wurde nach der Messung geändert.
- Entscheidungen: als experimentell markiert; keine LoRA-Wahl, solange keine passende Stil-LoRA im Katalog steht.
- Bildvorschläge: Leuchtturm im Vergleich H3 Image gegen FLUX.2 Klein 9B; Screenshot der Modellauswahl auf „Text zu Bild“.

## 2026-12-10 – Verzerrte Schrift auf Schildern entfernen
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI (Qwen-Image-Edit 2511, SAM3), Studio-API, eingebauter Browser, Python (pytest, Pillow), Svelte/Vite
- Ergebnis: Erzeugte Orte haben oft Ladenschilder mit Fantasieschrift. Ein neuer Korrekturlauf im Ergebnis-Dialog findet Schilder und Schriftzüge per Maske und lässt Qwen nur dort die Schrift entfernen oder durch einen Wunschtext ersetzen („CAFE LUNA“ wird sauber lesbar). Der Rest des Bildes bleibt gleich, das Original unverändert; ein Lauf dauert etwa eine Minute.
- Schwierigkeiten: Die Maske traf zuerst nur ein kleines Schild. Ursache: SAM3 liefert in ComfyUI pro Stichwort nur einen Treffer; erst mit „Stichwort:8“ und den Stichwörtern „lettering, shop sign, text“ wurden auch die großen Ladenschilder erfasst. Die Erkennungsschwelle hatte keinen Einfluss.
- Entscheidungen: nur nach Bestätigung, neues ungeprüftes Bild, keine Schleife; Wunschtext gilt für alle erkannten Schilder, deshalb dafür ein enges Stichwort wählen.
- Bildvorschläge: Vorher/Nachher der Straße (Schrift entfernt, „CAFE LUNA“); Maske neben Ergebnis; Screenshot des Abschnitts „Schrift entfernen oder ersetzen“.

## 2026-12-10 – Krea 2 Raw als weiteres Bildmodell
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI (Krea 2 Raw und Turbo, Identity-Edit-LoRA v2), Studio-API, InsightFace, Python (pytest), Svelte/Vite
- Ergebnis: Neben Krea 2 Turbo steht jetzt das Grundmodell Krea 2 Raw zur Wahl: auf „Erzeugen“ (auch mit Referenzbild einer Person), bei Requisit, Ort und Text zu Bild. Die Bilder wirken sehr natürlich, fast wie Schnappschüsse; ein Bild dauert etwa zweieinhalb Minuten statt unter einer Minute mit Turbo.
- Schwierigkeiten: Raw verträgt höchstens 1024 Pixel je Seite. Dafür bekam das Studio eine allgemeine Größenbegrenzung je Workflow. Mit Referenz waren die Gesichter dadurch klein und die gemessene Ähnlichkeit niedriger als bei Turbo.
- Entscheidungen: Raw bleibt experimentell; für Personen mit Referenz bleibt Turbo die Empfehlung. Das Identity-Edit-LoRA ist laut Autor auf Raw trainiert und lief dort ohne Anpassung.
- Bildvorschläge: leerer U-Bahnsteig (Raw); Leuchtturm Foto gegen Aquarell-LoRA; Jessy auf der Wiese Turbo gegen Raw.

## 2026-12-10 – Krea-Erweiterung auf Version 2 aktualisiert
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI (Krea 2 Turbo und Raw, Identity-Edit-LoRA v2), Studio-API, InsightFace, git
- Ergebnis: Die ComfyUI-Erweiterung für das Krea-Identity-LoRA ist auf Version 2 aktualisiert. Sie erlaubt, eine Person „neben“ statt „auf“ das Szenenbild zu legen, damit sie freier umgestellt werden kann. Im Vergleich blieb die bisherige Einstellung besser bei der Gesichtsähnlichkeit, deshalb bleibt sie Standard; die neue ist als Option wählbar.
- Schwierigkeiten: keine; das Update ist abwärtskompatibel, die alten Ergebnisse ließen sich genau reproduzieren.
- Entscheidungen: Alte Version gesichert statt gelöscht; neue Platzierung nur als Option.
- Bildvorschläge: Vier Bilder nebeneinander (Turbo/Raw, „auf“/„neben“).

## 2026-12-10 – Krea 2 Raw und Turbo im Vergleich, Bildbearbeitung per Anweisung
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI (Krea 2 Raw/Turbo, Identity- und General-Edit-LoRA v2), Studio-API, eingebauter Browser, InsightFace, Svelte/Vite
- Ergebnis: Zwanzig Testläufe zeigen ein klares Bild: Krea 2 Raw liefert bei jedem Seed ein wirklich anderes Bild, Turbo fast immer dasselbe – dafür ist Turbo viermal schneller und hält Personen besser. Neu ist eine Bildbearbeitung per Satz („Entferne den Mann im Hintergrund“, „Mach eine Winternacht daraus“), die mit beiden Varianten sauber funktionierte.
- Schwierigkeiten: Ein Bild, das per Klick in der Oberfläche gestartet wurde, brachte das Testskript durcheinander (es wartete auf den falschen Auftrag); das Skript prüft jetzt die Auftragsliste.
- Entscheidungen: Ref-Boost bleibt 4 (die Empfehlung 2 des LoRA-Autors war hier schlechter), Platzierung bleibt „aligned“; beides ist als Variable einstellbar.
- Bildvorschläge: sechs Fischer nebeneinander (Raw vielfältig, Turbo gleich); Leuchtturm vorher / Winternacht Turbo / Winternacht Raw; Fischer mit und ohne Mann im Hintergrund.

## 2026-12-10 – Statistik statt Einzelbild: Krea 2 Raw gegen Turbo
- System: CachyOS
- Werkzeuge: Claude Code, ComfyUI (Krea 2 Raw/Turbo), Studio-API, InsightFace, CLIP, eingebauter Browser, Svelte/Vite
- Ergebnis: Mit 24 weiteren Läufen (bis zu sechs Seeds je Variante) sind die Eindrücke jetzt belegt: Raw liefert messbar vielfältigere Bilder, Turbo trifft Personen im Mittel besser, der Regler „Ref-Boost“ ist mit 4 besser als mit 2, und die neue Platzierung „neben das Szenenbild“ bringt keinen klaren Vorteil. Die Einstellungen sind in der Oberfläche jetzt verständliche Auswahlfelder statt Codewörter.
- Schwierigkeiten: Einzelne Seeds streuen stark (Raw 0,49 bis 0,73 Ähnlichkeit) – ein einzelnes Bild hätte zu falschen Schlüssen geführt.
- Entscheidungen: Standardwerte unverändert; Hinweise in der Oberfläche nennen die Testergebnisse.
- Bildvorschläge: sechs Fischer Raw gegen sechs Fischer Turbo; Screenshot der neuen Felder „Platzierung der Person“ und „Ref-Boost“.

## 2026-12-10 – 29 neue LoRAs für Krea 2 und MiniMax H3 eingebaut und getestet
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python (Studio-Engine, eigenes Reihentest-Skript), ComfyUI-API, öffentliche Civitai-API (Trigger, Stärken, Lizenzen), Svelte/Vite
- Ergebnis: 29 LoRAs (Stile, Hautregler, Realismus, Erwachsenen-LoRAs) im Studio-Katalog mit Prüfsumme, Trigger und Teststatus; 37 Testbilder ohne Fehler. Klare Gewinner: Sumi-Neon-Tusche, Amion-Anime, 2000er-Cartoon, CineVivid (H3) sowie Regler gegen abstehende Haare und für Hautstruktur.
- Schwierigkeiten: Zwei Stil-LoRAs erzeugten bei einem harmlosen Prompt ungefragt Nacktheit; eine „LoRA“ war in Wahrheit ein komplettes 13,5-GB-Modell; eine Datei lag im falschen Ordner (Header-Prüfung deckte es auf).
- Entscheidungen: Neue Inhaltsklasse für Erwachsenen-LoRAs – nur wählbar, wenn ein Auftrag ausdrücklich Erwachsenen-Inhalt mit erfundenen erwachsenen Figuren ist; auffällige Stil-LoRAs dort eingeordnet. Jugendfreigegebene Workflows bekommen nie einen LoRA-Slot (per Test abgesichert).
- Bildvorschläge: Kontaktbogen „ohne LoRA“ gegen Sumi-Neon, Amion und 2000er-Cartoon (Nachtmarkt-Motiv); Vorher/Nachher Flyaways-Regler (Ausschnitt Haare im Gegenlicht).
- Nachtrag: Das vermeintliche 13,5-GB-„LoRA“ wurde auf Wunsch als eigenes Bildmodell „Krea 2 Anime“ eingebaut (Prüfsumme gegen die Angabe der Modellseite geprüft): sauberes Cel-Shading bei Anime-Prompts, so schnell wie Krea 2 Turbo; bei Foto-Prompts bleibt es fotografisch.
- Nachtrag: Die als Erwachsenen-LoRAs eingestuften Dateien wurden nach den Inhaltsregeln des Studios nachgetestet und im Katalog bewertet; dabei zeigte sich, dass die Identity-LoRA Kleidung aus dem Referenzbild stark festhält.

## 2026-12-10 – Aufräumblock: doppelte Meldungen, LoRA-Auswahl, Testwarnung
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte/Vite, pytest, Browser-Vorschau des Studios (ohne ComfyUI)
- Ergebnis: Meldungen erscheinen bei offenem Fenster nur noch einmal; die Auswahl der Erwachsenen-LoRAs per Klick geprüft (Liste nur mit Haken, gewählte Erwachsenen-LoRA fällt beim Abwählen des Hakens heraus, normale LoRAs bleiben); eine Python-Warnung in den Tests beseitigt. 392 Tests grün.
- Schwierigkeiten: Die Ursache der doppelten Meldung lag nicht in der Schrift-Korrektur selbst, sondern darin, dass Seite und Fenster je einen eigenen Meldungsbereich zeichneten.
- Entscheidungen: Ein Stapel offener Fenster bestimmt, wo Meldungen erscheinen – immer im obersten, damit sie über dem abgedunkelten Hintergrund lesbar bleiben.
- Bildvorschläge: Ergebnis-Dialog mit einer einzelnen Meldung unten in der Mitte.

## 2026-12-10 – Schrift- und Objektkorrektur in voller Bildgröße
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI-API (Qwen-Image-Edit 2511, SAM3, FLUX.2 Klein 9B für das Testbild), Python, Svelte/Vite, pytest
- Ergebnis: Die Korrekturläufe „Schrift entfernen/ersetzen“ und „Objekt ersetzen“ liefern jetzt Bilder in Originalgröße statt verkleinert auf 1 Megapixel; außerhalb des korrigierten Bereichs bleibt jedes Pixel gleich. Beim Objekttausch lässt sich wählen, wie viele gleiche Dinge ersetzt werden.
- Schwierigkeiten: Ein Stichwort mit der Angabe „genau ein Treffer“ wurde von ComfyUI wörtlich weitergereicht, die Maske blieb leer – erst der echte Lauf hat das gezeigt. Im korrigierten Bereich ist das Bild etwas weicher, weil das Bearbeitungsmodell weiter mit 1 Megapixel rechnet.
- Entscheidungen: Maske auf dem Original berechnen und nur das bearbeitete Stück hochskaliert einsetzen, statt das ganze Bild neu zu rechnen.
- Bildvorschläge: Altstadtstraße vorher/nachher (Schilder leer), Plakat mit neuem Titel „JAZZ NIGHT“, Parkbank-Szene Buch → rote Tasse.

## 2026-12-10 – Klick-Test der Trefferauswahl beim Objekttausch
- System: CachyOS Linux
- Werkzeuge: Claude Code, eingebauter Browser der Claude-Desktop-App, Studio-API, pytest
- Ergebnis: Die neue Auswahl „Wie viele Treffer je Stichwort?“ funktioniert per Klick: Die Rückfrage nennt die Trefferzahl, der Auftrag landet korrekt in der Warteschlange, das Original bleibt unverändert. Auch auf Handybreite passt das Feld.
- Schwierigkeiten: Den an ComfyUI gehenden Maskentext zeigt die Warteschlange nicht an; dafür gibt es jetzt einen eigenen automatischen Test.
- Entscheidungen: Ohne ComfyUI getestet, die Warteschlange dafür angehalten und der Testauftrag danach wieder entfernt.
- Bildvorschläge: Ausschnitt der Rückfrage „chair (bis zu 3 Treffer)“ im Ergebnis-Dialog.

## 2026-12-10 – Korrektur im Ausschnitt statt im ganzen Bild
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI-API (Qwen-Image-Edit 2511, SAM3, AusBoss-Nodes „Crop For Inpaint“/„Stitch Inpaint“), Python, OpenCV, pytest
- Ergebnis: Die Korrekturläufe „Schrift entfernen/ersetzen“ und „Objekt ersetzen“ schneiden jetzt nur den Bereich um die Maske (mit Rand) aus und lassen das Bearbeitungsmodell darauf arbeiten. Bei einem einzelnen Plakat ist der neue Titel deutlich schärfer als vorher (Kantenschärfe fast wie im Original); außerhalb der Maske bleibt jedes Pixel gleich, die Laufzeit ist unverändert.
- Schwierigkeiten: Liegen die Treffer quer über das Bild verteilt (Schilder links und rechts), umfasst der gemeinsame Ausschnitt fast das ganze Bild – dann bringt der Umbau nichts. Der Schärfevergleich per Zahl ist schwierig, wenn sich der Inhalt ändert (entfernte Schrift hat weniger Kanten); deshalb A/B-Läufe mit gleicher Maske und gleichem Seed plus Sichtvergleich.
- Entscheidungen: Keine neuen Erweiterungen installiert, sondern die schon vorhandenen Ausschnitt-/Zurücksetz-Knoten genutzt; die neue Version bleibt Standard, weil sie nie schlechter ist.
- Bildvorschläge: Streifen Original / vorher / nachher am Plakat „JAZZ NIGHT“ (`vergleich_poster_n1_1treffer.png`), Parkbank-Szene Buch → rote Tasse.

## 2026-12-10 – Trefferzahl auch bei der Schrift-Korrektur wählbar
- System: CachyOS Linux
- Werkzeuge: Claude Code, Svelte/Vite, pytest, eingebauter Browser der Claude-Desktop-App (ohne ComfyUI)
- Ergebnis: Bei „Schrift entfernen oder ersetzen“ lässt sich jetzt wählen, wie viele Treffer je Stichwort bearbeitet werden. Mit einem Treffer (z. B. ein Plakat mit neuem Titel) bleibt der bearbeitete Ausschnitt klein und das Ergebnis scharf; Standard bleibt „alle Schilder im Bild“.
- Schwierigkeiten: keine; der Klick-Test lief mit angehaltener Warteschlange, der Testauftrag wurde danach entfernt.
- Entscheidungen: Standard 8 beibehalten, damit sich am gewohnten „Schrift überall entfernen“ nichts ändert; die Rückfrage nennt die gewählte Trefferzahl.
- Bildvorschläge: Ausschnitt des Abschnitts „Schrift entfernen oder ersetzen“ mit der neuen Auswahl und der Rückfrage.

## 2026-12-10 – Vier „schwache“ Stil-LoRAs gründlich nachgetestet
- System: CachyOS Linux
- Werkzeuge: Claude Code, ComfyUI (über das Studio gestartet und beendet), Reihentest-Skript des Studios, CLIP-Bildvergleich (ONNX, CPU), Pillow für Kontaktbögen
- Ergebnis: 99 Bilder mit je drei Seeds und drei Stärken gegen „ohne LoRA“. Zwei Stile (Amano, JoeyRex) sind deutlich stärker als im ersten Test; h3paint wirkt erst mit dem richtigen Trigger und dann nur bei Figuren; Marathon zeigt nur bei Science-Fiction einen Stil.
- Schwierigkeiten: Die Civitai-Seiten mit Stärke-Empfehlungen waren automatisch nicht abrufbar; den fehlenden h3paint-Trigger lieferten die Metadaten der LoRA-Datei. Ein Einzeltest mit einem Seed und einem schon illustrativen Prompt hatte zwei gute Stile als schwach erscheinen lassen.
- Entscheidungen: Für Stiltests neutrale, fotografisch formulierte Motive nehmen; nichts entfernen – die Empfehlung (behalten/entfernen) geht an den Benutzer.
- Bildvorschläge: Kontaktbogen JoeyRex (Figur, ohne LoRA gegen drei Stärken) und h3paint (Figur gegen Ort).

## 2026-12-10 – Qualitätsprüfung an echten Ergebnissen gemessen
- System: CachyOS Linux
- Werkzeuge: Claude Code, eigenes Messskript (Python, Pillow, NumPy), CLIP (ONNX, CPU), InsightFace (CPU), Tesseract, lokales Vision-Modell qwen3-vl:4b über Ollama (vorhanden, nur für den Lauf gestartet), Kontaktbögen zur Sichtung
- Ergebnis: Alle Prüfungen liefen über 527 echte Ergebnisbilder (Erwachsenen-Inhalte nur gezählt). Der Ortsvergleich meldete bei Bildern mit Person am richtigen Ort fälschlich „weicht ab“; er nimmt jetzt den besten Bildausschnitt mit, was diese Fehlalarme von 11 auf 3 von 29 senkt, ohne fremde Orte durchzulassen. Bei der Texterkennung bestätigt sich das Vision-Modell (17 von 17 Testbildern mit Schrift erkannt, Tesseract 2 von 17); es findet auch Künstlersignaturen, die Stil-LoRAs ins Bild schreiben.
- Schwierigkeiten: Es gab nur 9 abgelehnte Bilder ohne Notizen, und keines hatte einen erkennbaren technischen Fehler – echte Trefferquoten waren deshalb nur für Text messbar. Glatte Produktfotos gelten der Schärfeprüfung als unscharf; weder die Schwelle noch eine Messung in Bildausschnitten trennt das sauber.
- Entscheidungen: Schwellen nur dort ändern, wo die Daten es klar stützen (nur der Ortsvergleich); alle übrigen bleiben und sind begründet dokumentiert. Künftig beim Ablehnen ein Stichwort notieren, damit genug echtes Fehlermaterial entsteht.
- Bildvorschläge: Kontaktbogen „U-Bahnsteig-Referenz gegen Ergebnisse mit Person“ mit altem und neuem Ortswert; Gegenüberstellung glattes Produktfoto (Fehlalarm Schärfe) und weiches Video-Standbild.

## 2026-12-10 – Schrift auf Plakaten ersetzen: Trefferwahl und doppelter Text
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-Oberfläche im Browserfenster der App, ComfyUI (Qwen-Image-Edit 2511, SAM3, AusBoss Crop/Stitch), eigenes Testskript, Python mit OpenCV für Messungen
- Ergebnis: Die Auswahl „Wie viele Treffer je Stichwort?“ funktioniert im echten Lauf: Mit einem Treffer wird nur das Plakat bearbeitet und bleibt fast fünfmal schärfer als mit acht Treffern; der Rest des Bildes bleibt in beiden Fällen pixelgenau. Der doppelt geschriebene Wunschtext hatte eine klare Ursache: Seit Qwen nur noch einen vergrößerten Ausschnitt bearbeitet, sind Überschrift und Fußzeile des Plakats gut lesbar, und die Anweisung „alle Schrift ersetzen“ wurde wörtlich genommen. Jetzt wird nur die Hauptzeile ersetzt; in 6 von 7 Läufen steht der Text genau einmal.
- Schwierigkeiten: Der erste Lauf über die Oberfläche hatte den Fehler zufällig nicht gezeigt; erst die Seed-Reihe mit gleicher Maske in alter und neuer Version trennte Zufall, Maske und Ausschnitt. Eine Prompt-Fassung mit „nur einmal schreiben“ machte es nicht besser, sondern setzte den Text klein als Unterzeile.
- Entscheidungen: Prompt geändert statt Workflow, weil die Maske nachweislich gleich war und der schärfere Ausschnitt erhalten bleiben soll; Restfälle werden mit einem anderen Seed wiederholt.
- Bildvorschläge: Bogen „alte Version oben, neue unten“ mit vier Seeds (doppeltes JAZZ NIGHT); Bogen mit neuem Prompt; Plakatausschnitt mit 1 gegen 8 Treffer.

## 2026-12-10 – Neuer Ersetzen-Prompt in der Oberfläche bestätigt
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-Oberfläche im Browserfenster der App, ComfyUI (Qwen-Image-Edit 2511, SAM3), Python mit OpenCV für die Messung
- Ergebnis: Ein Klick-Lauf mit dem neuen Prompt schrieb „JAZZ NIGHT“ genau einmal als Überschrift, die übrige Plakatschrift blieb, der Rest des Bildes pixelgenau. Der Vermerk am Originalbild nennt jetzt auch die Anweisung, mit der das neue Bild entstand.
- Schwierigkeiten: Das laufende Studio lädt geänderten Code nicht nach; für den Test musste es neu gestartet werden.
- Entscheidungen: Prompt im Vermerk speichern, damit spätere Vergleiche alter und neuer Ergebnisse nachvollziehbar bleiben.
- Bildvorschläge: Plakatausschnitt vorher/nachher (Original, alter Prompt mit doppeltem Text, neuer Prompt).

## 2026-12-10 – Ablehnungsgründe zum Anklicken
- System: CachyOS Linux
- Werkzeuge: Claude Code, FastAPI, Svelte 5 (Vite-Build), Python-Unittests, Studio-Oberfläche im Browserfenster der App
- Ergebnis: Wer ein Ergebnisbild ablehnt, kann jetzt mit einem Klick angeben, warum: zwölf feste Stichwörter wie „Text“, „unscharf“, „Gesicht falsch“ oder „Geschmack“, mehrere gleichzeitig, freiwillig und zusätzlich zur freien Notiz. Das Auswerteskript zählt, welche automatische Prüfung bei welchem Grund angeschlagen hat; daraus lassen sich später Trefferquoten der Qualitätskontrolle bestimmen.
- Schwierigkeiten: Die bisherigen Ablehnungen hatten weder Notiz noch Grund, die Prüfungen ließen sich deshalb nicht an echten Fehlern einstellen.
- Entscheidungen: Feste Liste statt Freitext, damit die Auswertung zählbar bleibt; Freigabe und Ablehnung bleiben reine Klicks ohne Tastenkürzel; Gründe gelten nur für Ablehnungen und bleiben in der Historie erhalten.
- Bildvorschläge: Ergebnisansicht mit ausgewählten Stichwort-Chips über dem Notizfeld.

## 2026-12-10 – Zwei Fehlalarme der Qualitätskontrolle behoben
- System: CachyOS Linux
- Werkzeuge: Claude Code, Python-Unittests, InsightFace (Gesichtserkennung auf der CPU), CLIP, Tesseract, eigenes Messskript an den vorhandenen Ergebnissen
- Ergebnis: Die Formatprüfung meldet keine falschen Abweichungen mehr bei Workflows, die ihre Bildgröße selbst festlegen (Video-Standbilder, Pose-Karten, Charakterbögen, Hochskalieren, Edits): Aus 53 Fehlalarmen wurden 0, echte Formatfehler bei normalen Bildern werden weiter gemeldet. Die Gesichtsprüfung vergleicht bei Charakterbögen nicht mehr den Hinterkopf der Rückansicht, sondern das passende Gesicht: Der betroffene Bogen steigt von 0,03 auf 0,85, alle anderen 199 Werte bleiben gleich.
- Schwierigkeiten: Im Bestand gibt es keine Szenen mit mehreren Personen und Charakter-Referenz; das Risiko, dass eine fremde Hauptperson durchrutscht, ließ sich deshalb nur mit künstlichen Tests und einer Gegenprobe mit fremden Gesichtern prüfen. Das Messskript hätte bei einer zweiten Messung am selben Tag alle Bilder übersprungen; das wurde mit behoben.
- Entscheidungen: Ausnahmen stehen als Eigenschaft im Workflow-Verzeichnis statt als Namensliste im Code. „Bestes Gesicht“ gilt nur für Bögen, in denen alle Gesichter dieselbe Person zeigen; in normalen Szenen zählt weiter die größte sicher erkannte Person.
- Bildvorschläge: Charakterbogen mit markierter Rückansicht (früher gewählt) und Vorderansicht (jetzt gewählt); Tabelle Formatprüfung vorher/nachher.

## 2026-12-10 – Kleidungswechsel für eine Figur aus der Kartei
- System: CachyOS Linux
- Werkzeuge: Claude Code, Studio-API, ComfyUI, FLUX.2 Klein 9B (Outfit-Bilder), Qwen Image 2.1 mit Outfit-Swap-LoRA (Tausch), MiniMax H3 Image (Szenen), Qwen-Image-Edit 2511 (Outfit herauslösen), InsightFace (Gesichtsvergleich)
- Ergebnis: Drei Outfits (Bühne, Abend, Winter) wurden als Produktfotos ohne Person erzeugt, in der Kartei abgelegt und der erfundenen Figur Jessy Fraser angezogen. Kleidung, Schuhe und Accessoires kommen vollständig an, Haare, Make-up und Tattoos bleiben. Das fertige Bild „Figur im Outfit“ trägt die Kleidung zuverlässig in eine neue Szene (U-Bahnsteig).
- Schwierigkeiten: Das Modell übernimmt alles, was auf dem Outfit-Foto zu sehen ist – auch die weißen Beine und Hände der Schaufensterpuppe. Ein Zusatz im Prompt behebt das; ein flach gelegtes Outfit auch, dann fehlen aber daneben gelegte Teile wie ein Blazer. Werden Figur und Outfit getrennt in die Szene gegeben, mischt das Modell alte und neue Kleidung.
- Entscheidungen: Bestehender Verfahrensvergleich wurde nicht wiederholt, nur die offenen Fragen getestet. Empfohlener Weg für eine spätere „Garderobe“: Outfit-Bild → Figur im Outfit (Freigabe per Klick) → dieses Bild als Referenz für Szenen.
- Bildvorschläge: Reihe Jessy in drei Outfits; Vergrößerung „Puppenbeine/Puppenhand“ als Fehlerbeispiel; Szene am Bahnsteig im Bühnen-Outfit.

