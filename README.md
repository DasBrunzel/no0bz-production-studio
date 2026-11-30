# no0bz Production Studio

Lokales KI-Bildproduktions-Studio (ComfyUI-basiert) von no0bz. Dachname: **no0bz Production Studio**; dieses Repository ist das Modul **Reference Studio** (Multi-Reference-Management, Studio-Oberfläche). Weitere Module (Character, später Video) folgen. Paket, Repository und Dateinamen heißen aus Kompatibilitätsgründen weiter `no0bz_production_studio` bzw. `no0bz-reference-studio`.

**Status:** Projektinitialisierung abgeschlossen, Anwendung noch nicht implementiert. Siehe [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Dokumente
- [Übergabedokument](no0bz_Reference_Studio_Übergabedokument.md)
- [Autonomous Development](no0bz_Reference_Studio_Autonomous_Development.md)
- [CLAUDE.md](CLAUDE.md) – Arbeitsregeln für Claude Code
- [docs/WINDOWS_FIRST_START.md](docs/WINDOWS_FIRST_START.md)

## Struktur
`src/` Code · `tests/` · `docs/` · `workflows/` ComfyUI-Workflows · `scripts/linux|windows/` · `config/` · `reports/` · `website-assets/`

## Plattformen
CachyOS Linux und Windows 11, je ein eigener Git-Klon; GitHub (privat) als zentrale Synchronisation, Branch `main`. Das NAS ist kein Git-Arbeitsverzeichnis.

## Skripte
Linux: `scripts/linux/{setup,start,stop,update,diagnose}.sh` · Windows: `scripts/windows/{setup,start,stop,update,diagnose}.ps1`.
Heute funktionieren nur `diagnose` und `setup` (venv anlegen); `start`/`stop`/`update` sind Platzhalter und melden das offen.

## Lokale Konfiguration
`config/local.example.toml` nach `config/local.toml` kopieren und anpassen (wird nicht versioniert).
