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
