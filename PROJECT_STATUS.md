# PROJECT_STATUS

Zuletzt aktualisiert: 2026-11-29 (Windows 11)

## Aktueller Stand
Projektinitialisierung abgeschlossen. Keine Anwendungslogik vorhanden. Entwicklungsphase: **vor Phase 1** (Phase 1 – Systemanalyse/ComfyUI-Bestandsaufnahme – ist der nächste Schritt).

## Vorhandene Dateien
- Übergabedokumente (Kopie vom NAS): `no0bz_Reference_Studio_Übergabedokument.md`, `no0bz_Reference_Studio_Autonomous_Development.md`
- `README.md`, `CLAUDE.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `WEBSITE-LOG.md`
- `.gitattributes`, `.gitignore`, `config/local.example.toml`
- `scripts/linux/*.sh`, `scripts/windows/*.ps1` (diagnose, setup funktional; start/stop/update Platzhalter, Exit-Code 2)
- `docs/WINDOWS_FIRST_START.md`, `docs/SYSTEM_CACHYOS.md`, `docs/WEBSITE_LOG_FORMAT.md`
- Ordner mit `.gitkeep`: `src/ tests/ workflows/ reports/ccusage/{cachyos,windows11}/ website-assets/`

## Erledigt
- System erfasst (siehe `docs/SYSTEM_CACHYOS.md`)
- Lokales Repo `~/code/no0bz-reference-studio`, Branch `main`, lokale Git-Konfiguration ohne Zeilenenden-Konvertierung
- Linux-Diagnose getestet (läuft)
- Windows 11 (2026-11-29): Klon unter `D:\no0bz-reference-studio\code\no0bz-reference-studio`, `git pull --ff-only` ok, `setup.ps1` und `diagnose.ps1` getestet (laufen); Skripte gehärtet, Exit-Codes korrekt
- Windows-Systemdaten und ComfyUI-Bestandsaufnahme (nur lesend) in `docs/SYSTEM_WINDOWS11.md`

## Offen
- Phase 1–6 gemäß Übergabedokument
- `npx ccusage@latest session --json` beim ersten Meilenstein ausführen

## Bekannte Probleme
- Windows: **keine funktionsfähige ComfyUI-Installation** (nur leeres Gerüst unter `E:\ComfyUI-Easy-Install`, ohne PyTorch/Modelle). `config\local.toml` zeigt auf einen leeren Ordner; `diagnose.ps1` meldet das als Problem.
- Windows: Laufwerk C: nur ca. 19 GB frei – große Installationen/Modelle nicht auf C:.
- Windows: Standard-Python ist 3.14; die vorhandene `.venv` nutzt 3.14.3 (3.12 wäre mit `setup.ps1 -PythonVersion 3.12` möglich).
- Git-Identität war global nicht gesetzt; lokal im Repo Platzhalter `no0bz` / `no0bz@users.noreply.github.com` gesetzt (anpassbar, siehe unten).
- Das Standard-`python3` im PATH gehört zu Anaconda; `setup.sh` nutzt bewusst `/usr/bin/python3`.

## Erforderliche Benutzerfreigaben
1. Windows: Wie soll ComfyUI genutzt werden? (a) Gerüst `E:\ComfyUI-Easy-Install` vervollständigen, (b) neue Installation, (c) Windows nur für Entwicklung/Skripte und ComfyUI über CachyOS. Keine Installation vor Freigabe.
4. Optional: echte Git-Identität (Name/E-Mail bzw. GitHub-noreply-Adresse)
5. Vor Phase 1 laut Übergabedokument: Freigabe nach dem Analysebericht, bevor etwas installiert/verändert wird

## GitHub-Synchronisation
**Eingerichtet.** Privates Repo `DasBrunzel/no0bz-reference-studio` (https://github.com/DasBrunzel/no0bz-reference-studio), Remote `origin`, `main` gepusht (2026-11-29).

## Nächste Schritte
1. Windows: ComfyUI-Entscheidung des Benutzers abwarten (siehe Freigaben)
3. Phase 1 starten (nicht-invasiv; vorhandene ComfyUI unter dem Home-Verzeichnis nur lesen)
