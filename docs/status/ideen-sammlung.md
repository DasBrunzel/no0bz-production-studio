# Status: Chat „Ideen Sammlung“

Stand: 2026-11-29, CachyOS (Claude Code, Desktop-App).

## 1. Auftrag/Thema
Ideen und Konzepte für die Weiterentwicklung sammeln und einordnen, keine Implementierung. Nebenbei: Projektstand aus `PROJECT_STATUS.md` zusammenfassen und die Wissensstruktur für Modelltests festlegen.

## 2. Fertig und getestet
- Ideen-Datei `docs/IDEEN_SAMMLUNG.md` angelegt (Namensänderung, Charakter-Modul, Videoeditor, NSFW-Regel, Recherche).
- Wissensbasis `docs/knowledge/modelltests.md` mit festem Eintragsformat angelegt; Regel „Wissensbasis Modelltests“ in `CLAUDE.md` ergänzt. Beides committet (Commit `7de050a`, nicht gepusht).
- Nichts davon ist Anwendungscode; es gibt nichts Automatisiertes zu testen.

## 3. Offen / funktioniert nicht
- Umbenennung in „no0bz Production Studio“ ist beschlossen, aber nicht umgesetzt (Repo, Doku, Website; wartet auf Freigabe).
- Charakter-Modul, Slider-LoRAs, Videoeditor: nur Konzept, nichts gebaut, keine LoRA heruntergeladen oder getestet.
- Offizielle MiniMax-H3-Doku zum Ref2Video-Bildlimit nicht gegengeprüft (Drittanbieter-Angaben widersprechen sich: 9 Bilder bzw. 12 Dateien insgesamt).
- `PROJECT_STATUS.md` (Abschnitte „Aktueller Stand“, „Nächste Schritte“) war zu Sitzungsbeginn veraltet; Aktualisierung liegt beim Chat mit den Modelltests.

## 4. Entscheidungen (Benutzer)
- Projektname: **no0bz Production Studio** (Dach mit Modulen Reference, Character, später Video).
- Zusätzliche Modelle/LoRAs dürfen bei Bedarf geladen werden (große Downloads weiter mit Freigabe nach `CLAUDE.md`).
- NSFW ist gewünscht (lokal, nur erwachsene Charaktere); Referenzen realer Personen werden technisch von NSFW getrennt; Mindestalter in Alters-Reglern fest.
- Videoeditor: weite Zukunft, nicht planen.
- Obsidian/Logseq vorerst nicht; Wissen bleibt als Markdown im Repo.
- Charakter-Editor als Auswahlverfahren mit 4–6 Varianten; Regler über Slider-LoRAs sollen geprüft werden.

## 5. Werkzeuge/Modelle
Websuche (nur Recherche), Git (ein Commit), Lesen/Schreiben von Markdown-Dateien. Keine Bildmodelle und kein ComfyUI in diesem Chat verwendet.

## 6. Schwierigkeiten
- Qwen-Edit 2511: kein passender Alters-/Körper-Slider gefunden; Flux.2 Klein 9B hat das beste Angebot (teils nur für Unterstützer des Autors, Lizenzen prüfen).
- Zwei Chats im selben Klon: Konflikte vermieden, indem nur eigene Dateien committet wurden.

## 7. Nächster Schritt
Nach Freigabe: Umbenennung durchführen; Slider-LoRA-Kandidaten für Klein 9B konkret auswählen (Freigabe vor Download); offizielle MiniMax-H3-Doku prüfen; später Phase 3 mit einhängbarer Modul-Struktur.

## 8. Bildvorschläge
Keine Bilder entstanden. Mögliche Grafik für den Beitrag (noch zu erstellen): Schema „Referenzen oder Editor -> Auswahl -> Charakterpaket -> Ref2Video“.
