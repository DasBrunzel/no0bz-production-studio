# CLAUDE.md – Arbeitsanweisung für Claude Code

## Projekt
**no0bz Production Studio** (dieses Repository = Modul **Reference Studio**; früherer Name „NO0BZ Reference Studio“, Umbenennung vom Benutzer freigegeben 2026-11-30): lokales KI-Bildproduktions- und Multi-Reference-Management-System auf Basis einer bestehenden ComfyUI-Installation. Ziel: mehrere Referenzbilder (Location, Charakter, Outfit, Objekte, Licht) kontrolliert zu einer Szene kombinieren, mit Quality Control, Freigabe durch den Benutzer und Ausgabe in 16:9 und 9:16.

Verbindliche Quellen (immer zuerst lesen):
1. `no0bz_Reference_Studio_Übergabedokument.md` – Konzept, Architektur, Abnahmekriterien
2. `no0bz_Reference_Studio_Autonomous_Development.md` – Autonomie, Grenzen, sechs Phasen
3. `PROJECT_STATUS.md`, `CHANGELOG.md`, `docs/`

Die verbindlichen Projektentscheidungen (Übergabedokument, Abschnitt 2) dürfen nicht eigenmächtig geändert werden.

## Beginn jeder Sitzung
1. Betriebssystem erkennen (`uname -a` / `/etc/os-release` bzw. `$PSVersionTable`, `systeminfo`) und in der Sitzung benennen: **CachyOS** oder **Windows 11**.
2. `git status`, `git pull --ff-only` (Stand von GitHub holen).
3. `PROJECT_STATUS.md` lesen und an der dokumentierten Stelle weiterarbeiten.
Nichts annehmen, was nicht ermittelt wurde: keine erfundenen Pfade, Versionen, Modelle.

## Plattformen
Unterstützt: CachyOS Linux und Windows 11. Jedes System hat einen **eigenen lokalen Git-Klon**; GitHub (öffentlich) ist die zentrale Quelle. Das NAS ist **niemals** Git-Arbeitsverzeichnis, nur Quelle für Dokumente/große Assets (nur lesen).
- Python: Linux `python3`, Windows `py -3`/`python`; venv `.venv/bin/python` bzw. `.venv\Scripts\python.exe`.
- Die Projekt-venv ist unabhängig von ComfyUI-/Conda-Umgebungen.
- Skripte: `scripts/linux/*.sh`, `scripts/windows/*.ps1` (Batch/CMD nur mit CRLF).

## Plattformneutrale Entwicklung
- `pathlib` verwenden, keine festen Pfade (`/home/...`, `D:\...`) im Code.
- Systempfade nur in `config/local.toml` (nicht versioniert), Vorlage `config/local.example.toml`.
- Keine festen Ports/GPU-Namen. Zeilenenden: LF (md, py, json, yml, toml, sh, ps1), CRLF (bat, cmd) – siehe `.gitattributes`.
- Anwendungscode darf nicht davon ausgehen, dass er unter einem bestimmten OS läuft.

## Git-Arbeitsablauf
- Gemeinsamer Branch: `main`. Normalerweise arbeitet immer nur ein System.
- Vor der Arbeit `git pull --ff-only`, nach sinnvollen Schritten committen, am Sitzungsende **pushen**.
- **Keine Force-Pushes, keine ungefragten Resets/Löschungen.**
- Vor jedem Commit `git status` und `git diff --cached --stat` prüfen: keine Secrets, Modelle, Medien, lokalen Configs, privaten IPs.
- Das Repository ist seit 2026-12-08 auf Wunsch des Benutzers **öffentlich**: vor jedem Push besonders auf Secrets, Medien, lokale Configs, private IPs und persönliche Daten prüfen. Keine weiteren Repositories ohne Freigabe öffentlich anlegen.
- Commit-Nachrichten kurz, sachlich, im Imperativ.

## ComfyUI und bestehende Daten
- Bestehende ComfyUI-Installationen **nur lesen**; nicht ändern, aktualisieren, starten oder beenden ohne ausdrückliche Freigabe. Keine zweite Installation, bevor die vorhandene geprüft wurde.
- Keine Änderungen an bestehenden Conda-/Python-Umgebungen, Treibern oder CUDA ohne Freigabe.
- Vorhandene Modelle wiederverwenden, nichts doppelt herunterladen, keine stillen Downloads/Installationen.
- Referenzbilder und Produktionsdateien sind Originaldaten: nie überschreiben oder löschen.
- Freigabepflichtig: Änderungen an ComfyUI/Umgebungen, Überschreiben/Löschen von Dateien, große Modelle/Abhängigkeiten, Treiber, Datenverlust-Risiken.

## Entwicklung (sechs Phasen, autonom)
Phase 1 Systemanalyse · 2 Multi-Reference Engine · 3 Studio-Oberfläche · 4 Quality Control · 5 Produktionsintegration · 6 Erweiterungen.
Eine Phase gilt erst als abgeschlossen mit: Implementierung, Tests, behobenen/dokumentierten Fehlern, aktueller Doku, erfüllten Abnahmekriterien. Danach selbstständig zur nächsten Phase. Nicht Funktionierendes klar kennzeichnen, keine falschen Erfolgsmeldungen. Keine automatische Freigabe von Bildern, keine unbegrenzten Generierungsschleifen.
Hinweis: Die „Erste Arbeitsanweisung“ des Übergabedokuments verlangt nach Phase 1 die Freigabe des Benutzers vor Installationen/Downloads.

## Test- und Dokumentationspflicht
Nach jedem Entwicklungsschritt testen (automatisiert wo sinnvoll, plus Integrationstest mit ComfyUI). Architekturentscheidungen in `docs/` begründen. Nach jeder Phase kurzer Bericht (untersucht/geändert, Tests, was funktioniert, Probleme, nötige Entscheidungen, nächster Schritt).

## Pflege der Statusdateien
- `PROJECT_STATUS.md`: aktuell halten (Phase, erledigt, offen, Probleme, Entscheidungen, Freigaben, nächste Schritte, GitHub-Sync). Am Sitzungsende immer aktualisieren – Wissen gehört in Dateien, nicht in den Chat.
- `CHANGELOG.md`: alle relevanten Änderungen (Keep-a-Changelog-Stil).
- `WEBSITE-LOG.md`: **verbindlich** bei relevanter Entwicklungsarbeit ergänzen. Sachlich und knapp; jeder Eintrag nennt das Betriebssystem, tatsächlich verwendete Werkzeuge, Ergebnisse, Schwierigkeiten, Entscheidungen und Bildvorschläge (Format: `docs/WEBSITE_LOG_FORMAT.md`). Keine Passwörter, Tokens, privaten IPs oder internen Serverinfos. Wird mit versioniert.

## Wissensbasis Modelltests
Jeder Modell-/LoRA-/Workflow-Test wird **sofort nach dem Test** in `docs/knowledge/modelltests.md` eingetragen (Format dort, neuester Eintrag oben). Auch Fehlschläge und „nicht geeignet“ gehören hinein. Vor dem Testen eines Modells zuerst dort nachlesen, ob es schon getestet wurde. Ideen und Recherchen: `docs/IDEEN_SAMMLUNG.md`.

## ccusage
Bei relevanten Meilensteinen auf dem jeweils benutzten Rechner:
`npx ccusage@latest session --json`
Ergebnis speichern in `reports/ccusage/cachyos/` bzw. `reports/ccusage/windows11/` (Dateiname mit Datum, z. B. `session_2026-11-29.json`). Auswertungen sind rechnerlokal und werden **nie** zusammengeführt. Vor dem Commit auf sensible Daten prüfen (Pfade, Projektnamen, Prompts).

## Wiederaufnahme nach Chat-/Systemwechsel
`git pull --ff-only` → Dokumente in der Reihenfolge der Übergabe lesen → `PROJECT_STATUS.md` → weitermachen. Windows-Erststart: `docs/WINDOWS_FIRST_START.md`.
