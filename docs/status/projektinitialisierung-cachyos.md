# Status: Projektinitialisierung (CachyOS)

Stand: 2026-11-29, Betriebssystem CachyOS Linux

## 1. Auftrag
Einrichtung des Projekts NO0BZ Reference Studio unter CachyOS: lokales Git-Repository, plattformneutrale Struktur (CachyOS/Windows 11), Arbeitsregeln, privates GitHub-Repository, Vorbereitung des Wechsels zu Windows 11.

## 2. Fertig und getestet
- Lokaler Klon mit Branch `main`, Git ohne Zeilenenden-Konvertierung konfiguriert.
- Struktur, `.gitattributes`, `.gitignore`, `CLAUDE.md`, `README.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `WEBSITE-LOG.md`, `config/local.example.toml`, `docs/WINDOWS_FIRST_START.md`.
- Beide Übergabedokumente übernommen (Kopie per Byte-Vergleich identisch).
- Linux-Diagnose-Skript ausgeführt, läuft. Syntaxprüfung aller Linux-Skripte bestanden.
- Privates GitHub-Repository angelegt, `main` gepusht, Sichtbarkeit PRIVATE bestätigt.
- Windows-Stand per `git pull --ff-only` geholt (Commit 4eeff91).

## 3. Offen / funktioniert nicht
- `start`, `stop`, `update` (Linux und Windows) sind bewusst Platzhalter (Exit-Code 2).
- `setup.sh` nur per Syntaxprüfung geprüft, nicht ausgeführt.
- Frische ComfyUI unter CachyOS noch nicht installiert (Auftrag an einen neuen Chat übergeben).
- Phase 1 bis 6 noch nicht begonnen. Keine Anwendungslogik vorhanden.
- ccusage-Auswertung noch nicht ausgeführt.

## 4. Entscheidungen
- Ein eigener Git-Klon pro Betriebssystem, GitHub als zentrale Quelle, das NAS ist kein Git-Arbeitsverzeichnis.
- Projektordner unter `~/code`, ohne feste Pfade im Code; lokale Pfade nur in nicht versionierter `config/local.toml`.
- Projekt-venv unabhängig von ComfyUI/Conda (`/usr/bin/python3` statt Anaconda-`python3`).
- Git-Identität im Repo ist ein Platzhalter (GitHub-noreply), keine echte E-Mail in Commits.
- Windows-Wunsch: frische ComfyUI unter CachyOS, bestehende Installation unverändert.

## 5. Werkzeuge / Modelle
Claude Code, Git 2.56.1, GitHub CLI 2.106.0 (pacman), Bash, Python 3.13.9, Node/npx. Hardware: NVIDIA RTX 3060 Ti (8 GB VRAM), 62 GB RAM, 16 Threads. Noch keine KI-Modelle verwendet.

## 6. Schwierigkeiten
- `gh` war nicht installiert; Installation und Anmeldung mussten durch den Benutzer erfolgen (sudo, Browser-Login).
- Git-Identität war nicht konfiguriert.
- Das Standard-`python3` im PATH gehört zu Anaconda.
- PowerShell-Skripte konnten unter Linux nicht getestet werden (später auf Windows getestet und gehärtet).

## 7. Nächster Schritt
Neue Sitzung im lokalen Klon: frische ComfyUI installieren, Modelle per `extra_model_paths.yaml` verknüpfen, ComfyUI-GGUF installieren, Doku aktualisieren; danach Phase 1.

## 8. Bildvorschläge
- Projektstruktur im Dateimanager oder Terminal.
- Ausgabe von `diagnose.sh` (ohne IP-Angaben).
- Das private GitHub-Repository mit dem ersten Commit (Sichtbarkeit „Private“ erkennbar).
