# no0bz Production Studio

Lokales KI-Bildproduktions-Studio auf Basis von [ComfyUI](https://github.com/comfyanonymous/ComfyUI). Dieses Repository ist das Modul **Reference Studio**: mehrere Referenzbilder (Ort, Charakter, Outfit, Objekt, Licht) werden kontrolliert zu einer Szene kombiniert, mit Qualitätsprüfung, Freigabe durch den Benutzer und Ausgabe in 16:9 und 9:16. Weitere Module (Character, Video) sind Teil des Studios.

Das Studio läuft **lokal** (Oberfläche nur auf `127.0.0.1`, Netzzugriff ist standardmäßig aus). Es nimmt keine Bilder automatisch frei: jede Freigabe ist ein Klick des Benutzers.

## Funktionen (Stand 2026-12-07)
- **Erzeugen** mit mehreren Referenzen, Rollen je Referenz, Prompt-Vorschau, Warteschlange, Fortschritt mit Live-Vorschau; Engines Qwen-Image-Edit, FLUX.2 Klein 4B/9B, MiniMax H3 Image, Krea 2 (Turbo und Raw), Qwen Image 2.1, SDXL (NoobAI-XL)
- **Galerie und Freigabe**, Gesichtsmetrik (InsightFace), Bilderkennung (CLIP), Übersetzer und Prompt-Assistent
- **Referenzen und Kartei** mit Charakter-, Orts- und Requisitenkarten
- **Charakter-Editor**: Referenzpaket aus einem Foto oder einer Beschreibung, Upscale, Export
- **Video**: Ref2Video, Ingredients, Nachbearbeitung (RIFE, VSR)
- **LoRA-Verwaltung** mit Katalog, Preflight und Protokoll; Pose-Transfer über Pose-Map
- **Qualitätsprüfung** (Format, Schärfe, Belichtung, Referenzvergleich) mit Korrekturlauf
- **Produktionsintegration**: Freigegebenes in ein Produktionsprojekt kopieren (SHA-256, Manifest, Archiv)

Die Inhaltsregeln stehen in [docs/CONTENT_POLICY.md](docs/CONTENT_POLICY.md). Den aktuellen Stand und offene Punkte zeigt [PROJECT_STATUS.md](PROJECT_STATUS.md), Änderungen das [CHANGELOG.md](CHANGELOG.md).

## Voraussetzungen
- Eine funktionierende **ComfyUI-Installation** (getestet mit 0.46.0, PyTorch mit CUDA). Das Studio liest sie nur und startet sie auf Wunsch über die Oberfläche.
- NVIDIA-GPU. Als Richtwert getestet auf 8 GB VRAM (CachyOS) und 16 GB VRAM (Windows). Mehr Referenzen und Video brauchen mehr VRAM und 32 GB RAM oder mehr.
- **Python 3.11 bis 3.13** (3.14 läuft unter Windows, ist aber weniger geprüft), **Git**. **Node.js** nur, wenn die Oberfläche neu gebaut werden soll (das gebaute Ergebnis liegt im Repository).
- Modelle werden **nicht** mitgeliefert. Der Katalog `workflows/models_catalog.json` nennt Quellen, Größen und Prüfsummen; die Modellprüfung der Oberfläche zeigt, was fehlt. Lizenzen der Modelle (z. B. FLUX nicht-kommerziell) gelten unverändert.

## Installation: Linux
```bash
git clone https://github.com/DasBrunzel/no0bz-production-studio.git
cd no0bz-production-studio
git config core.autocrlf false

scripts/linux/setup.sh                      # legt .venv an und kopiert config/local.example.toml nach config/local.toml
.venv/bin/python -m pip install -r requirements-ui.txt
scripts/linux/diagnose.sh                   # prüft System, Python und ComfyUI-Pfad
```
Optional (laden Modelle erst nach Klick in der Oberfläche):
```bash
.venv/bin/python -m pip install -r requirements-classify.txt   # Bilderkennung
.venv/bin/python -m pip install -r requirements-qc.txt         # Gesichtsvergleich
```
`config/local.toml` anpassen (siehe unten), dann starten:
```bash
scripts/linux/start.sh                      # Oberfläche unter http://127.0.0.1:8765
scripts/linux/start_comfyui.sh              # optional: ComfyUI von Hand starten (geht auch über die Oberfläche)
```
Ein anderer Python-Interpreter lässt sich mit `STUDIO_PYTHON=/pfad/zu/python scripts/linux/setup.sh` wählen. Die venv ist unabhängig von ComfyUI- und Conda-Umgebungen.

## Installation: Windows 11
In PowerShell:
```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
# PowerShell neu öffnen

git clone https://github.com/DasBrunzel/no0bz-production-studio.git
cd no0bz-production-studio
git config core.autocrlf false
git config core.eol lf

powershell -ExecutionPolicy Bypass -File scripts\windows\setup.ps1
.venv\Scripts\python.exe -m pip install -r requirements-ui.txt
powershell -ExecutionPolicy Bypass -File scripts\windows\diagnose.ps1
```
Optional:
```powershell
.venv\Scripts\python.exe -m pip install -r requirements-classify.txt
.venv\Scripts\python.exe -m pip install -r requirements-qc.txt
```
`config\local.toml` anpassen (siehe unten), dann starten:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\start.ps1
```
Danach `http://127.0.0.1:8765` öffnen. ComfyUI startet und beendet man über die ComfyUI-Steuerung der Oberfläche (Einstellungen). Eine ausführliche Anleitung für einen frischen Rechner steht in [docs/FRESH_INSTALL_WINDOWS.md](docs/FRESH_INSTALL_WINDOWS.md), der erste Start in [docs/WINDOWS_FIRST_START.md](docs/WINDOWS_FIRST_START.md).

## Konfiguration
`config/local.example.toml` nach `config/local.toml` kopieren (das Setup tut das). Die Datei wird **nicht** versioniert; keine Passwörter oder Tokens eintragen, die in Git landen könnten. Wichtigste Einträge:
```toml
[comfyui]
install_dir = "/home/<benutzer>/ComfyUI"   # Windows: "D:/KI/ComfyUI" (Schrägstriche sind erlaubt)
host = "127.0.0.1"
port = 8188

[paths]
data_dir = "/pfad/zu/studio-daten"          # Projekte, Referenzen, Ergebnisse (lokal, nicht im Git)

[ui]
port = 8765
```
Netzzugriff (Heimnetz, Tailscale) ist standardmäßig aus und nur mit Passwort möglich: [docs/NETWORK.md](docs/NETWORK.md).

## Tests
```bash
.venv/bin/python -m unittest discover -s tests          # Linux
.venv\Scripts\python.exe -m unittest discover -s tests  # Windows
```

## Stand der Plattformen
| | Linux (CachyOS) | Windows 11 |
|---|---|---|
| `setup`, `diagnose`, `start` | getestet | `setup`/`diagnose` getestet, `start` ab Version 2026-12 nicht erneut geprüft |
| `stop`, `update` | Platzhalter | Platzhalter (Exit-Code 2) |
| Neuere Funktionen (Pose, LoRA-Verwaltung, Ingredients, Produktionsintegration) | getestet | noch ungetestet |

Die genaue Liste offener Windows-Prüfungen steht in [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Struktur
`src/no0bz_production_studio/` Code und Oberfläche (Svelte-Quellen in `ui/frontend/`, gebautes Ergebnis in `ui/static/`) · `tests/` · `docs/` · `workflows/` ComfyUI-Workflows und Kataloge · `scripts/linux|windows/` · `config/` · `reports/`

## Weitere Dokumente
- [docs/UI.md](docs/UI.md) Oberfläche · [docs/architecture.md](docs/architecture.md) Architektur · [docs/PRODUKTION.md](docs/PRODUKTION.md) Produktionsintegration
- [docs/CHARAKTER_EDITOR.md](docs/CHARAKTER_EDITOR.md) · [docs/LORA_INTEGRATION.md](docs/LORA_INTEGRATION.md) · [docs/LTX_INGREDIENTS.md](docs/LTX_INGREDIENTS.md)
- [docs/knowledge/modelltests.md](docs/knowledge/modelltests.md) alle Modell- und Workflowtests
- [Übergabedokument](no0bz_Reference_Studio_Übergabedokument.md) · [Autonomous Development](no0bz_Reference_Studio_Autonomous_Development.md) · [CLAUDE.md](CLAUDE.md) Arbeitsregeln für Claude Code

## Lizenz
Der Code dieses Repositories steht unter der [MIT-Lizenz](LICENSE). Sie gilt **nicht** für Modelle, LoRAs und Custom Nodes, die das Studio nutzt: Dafür gelten deren eigene Lizenzen (z. B. ist FLUX.2 Klein 9B nur nicht-kommerziell nutzbar). Prüfe sie vor einer kommerziellen Nutzung.
