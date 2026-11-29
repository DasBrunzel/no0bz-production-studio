# PROJECT_STATUS

Zuletzt aktualisiert: 2026-11-29 (CachyOS, Phase 2)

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
- Windows: ComfyUI 0.46.0 neu installiert unter `D:\no0bz-reference-studio\ComfyUI` (Freigabe des Benutzers), eigene venv (Python 3.12.10, PyTorch 2.11.0+cu128, CUDA ok). API-Test erfolgreich. NAS-Modelle per `extra_model_paths.yaml` eingebunden (nur lesend, keine Downloads); FLUX.2-Klein-4B- und Qwen-Image-Edit-2511-Dateien vorhanden. Custom Node ComfyUI-GGUF installiert (Loader-Nodes sichtbar, Qwen-GGUF wird gefunden).
- CachyOS (2026-11-29): Frische ComfyUI 0.46.0 unter `~/no0bz-reference-studio-comfyui/ComfyUI` (Python 3.11.18-venv, PyTorch 2.11.0+cu128, CUDA ok). Modelle aus `~/ComfyUI_MiniMaxH3/ComfyUI/models/` per `extra_model_paths.yaml` eingebunden (nichts kopiert, NAS nicht nötig). ComfyUI-GGUF installiert; FLUX.2-Klein- und Qwen-GGUF-Dateien sichtbar. API-Test ok. Bestehende ComfyUI und Conda-Umgebungen unverändert.
- Phase 1 (CachyOS, 2026-11-29): Berichte in `reports/` (system_audit, comfyui_inventory, model_inventory), `docs/architecture.md`, Testworkflows FLUX.2/Qwen erfolgreich, ccusage gespeichert. Freigabe fuer Phase 2 erteilt.
- Phase 2 (CachyOS, 2026-11-29): Paket `src/no0bz_studio/` (Client, Manifest, Rollen, Formate, Ergebnisse, Engine, CLI), 11 Workflows, 21 Unit-Tests + Integrationslaeufe bestanden. Refinement-Workflow ergaenzt (`flux2.refine`), alle 11 Workflows real getestet, 21 Unit-Tests: **Phase 2 abgeschlossen**. Realismus-Verbesserung: Engine `flux2_9b` (Klein 9B, nicht-kommerziell) + `--realism`, siehe `reports/system_audit.md`. Phase-4-Vorarbeit: Gesichtsmetrik (`docs/QC_FACE.md`). Naechster Schritt: Phase 3 (Oberflaeche), vorher Freigabe. Bericht: `docs/PHASE2_BERICHT.md`.

## Offen
- Phase 1–6 gemäß Übergabedokument
- `npx ccusage@latest session --json` beim ersten Meilenstein ausführen

## Bekannte Probleme
- Windows: Alter Gerüst-Ordner `E:\ComfyUI-Easy-Install` bleibt unverändert und ungenutzt.
- Windows: Laufwerk C: nur ca. 19 GB frei – große Installationen/Modelle nicht auf C:.
- Windows: Standard-Python ist 3.14; die vorhandene `.venv` nutzt 3.14.3 (3.12 wäre mit `setup.ps1 -PythonVersion 3.12` möglich).
- Git-Identität war global nicht gesetzt; lokal im Repo Platzhalter `no0bz` / `no0bz@users.noreply.github.com` gesetzt (anpassbar, siehe unten).
- Das Standard-`python3` im PATH gehört zu Anaconda; `setup.sh` nutzt bewusst `/usr/bin/python3`.

## Entscheidungen (Benutzer)
- 2026-11-29: Kade-Bilder **ohne** Ref1/Ref2 (reale Fotos); nur freigegebene Kade-Bilder als Referenz (Begruendung und Messwerte: `docs/QC_FACE.md`).
- 2026-11-29: Klein 9B und Civitai-LoRAs nur privat/nicht-kommerziell nutzen.
- 2026-11-29: **Kein LoRA-Training.** Stattdessen sehr gute Referenz- und Startbilder erzeugen (Entscheidung des Benutzers).

## Wissensbasis
- Alle Modell-/LoRA-/Workflow-Tests stehen in `docs/knowledge/modelltests.md` (nachgetragen 2026-11-29, ab jetzt sofort nach jedem Test), Ideen/Recherchen in `docs/IDEEN_SAMMLUNG.md`.

## Erforderliche Benutzerfreigaben
1. (Erledigt 2026-11-29) Custom Node ComfyUI-GGUF freigegeben und installiert
4. Optional: echte Git-Identität (Name/E-Mail bzw. GitHub-noreply-Adresse)
5. Vor Phase 1 laut Übergabedokument: Freigabe nach dem Analysebericht, bevor etwas installiert/verändert wird

## GitHub-Synchronisation
**Eingerichtet.** Privates Repo `DasBrunzel/no0bz-reference-studio` (https://github.com/DasBrunzel/no0bz-reference-studio), Remote `origin`, `main` gepusht (2026-11-29).

## Nächste Schritte
0. (Erledigt 2026-11-29) Frische ComfyUI unter CachyOS installiert, siehe `docs/SYSTEM_CACHYOS.md`. Nächster Schritt: Phase 1 abschließen (Systemanalyse, Modellinventar, Text-Encoder-Passung per Testworkflow, Analysebericht), danach Freigabe einholen.
1. Windows: Phase 1 abschließen (`reports/system_audit.*`, Modellinventar, Architektur), danach Freigabe einholen
3. Phase 1 starten (nicht-invasiv; vorhandene ComfyUI unter dem Home-Verzeichnis nur lesen)
