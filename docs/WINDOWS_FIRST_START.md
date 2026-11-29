# Erster Start unter Windows 11

Ziel: eigener lokaler Klon auf Windows, Synchronisation über das private GitHub-Repository. **Nie** direkt auf dem NAS arbeiten.

## Voraussetzungen installieren (einmalig, PowerShell)
```powershell
winget install --id Git.Git -e
winget install --id GitHub.cli -e
winget install --id Python.Python.3.12 -e
winget install --id OpenJS.NodeJS.LTS -e
```
Danach PowerShell neu öffnen. Claude Code installieren gemäß der offiziellen Anleitung von Anthropic.

## GitHub-Anmeldung
```powershell
gh auth login
```
(GitHub.com → HTTPS → Browser-Anmeldung.) Git-Identität setzen: `git config --global user.name "…"` und `git config --global user.email "…"`.

## Klonen (lokaler Ordner, z. B. unter dem Benutzerverzeichnis)
```powershell
cd $HOME
mkdir code -ErrorAction SilentlyContinue
cd code
gh repo clone <GITHUB-BENUTZER>/<REPO-NAME> no0bz-reference-studio
cd no0bz-reference-studio
git config core.autocrlf false
git config core.eol lf
git config pull.ff only
```
`<GITHUB-BENUTZER>/<REPO-NAME>` steht in `PROJECT_STATUS.md` (nach dem GitHub-Setup).

## Einrichten und prüfen
```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\windows\diagnose.ps1
```
Dann `config\local.toml` bearbeiten (ComfyUI-Pfad usw.; Schrägstriche `D:/KI/ComfyUI` sind erlaubt). Hinweis: Die PowerShell-Skripte wurden unter Linux geschrieben und noch **nicht auf Windows getestet**; Fehler bitte melden/beheben und in `WEBSITE-LOG.md` festhalten.

## Regeln
- Vor der Arbeit `git pull --ff-only`, am Ende committen und `git push`.
- Keine Force-Pushes. Bestehende ComfyUI-Installation nicht verändern.
- ccusage-Berichte unter `reports\ccusage\windows11\` ablegen (nicht mit Linux zusammenführen).
- Sitzung erst starten, wenn der CachyOS-Stand gepusht ist.

## Erster Prompt für Claude Code unter Windows
```text
Lies CLAUDE.md, PROJECT_STATUS.md, docs/WINDOWS_FIRST_START.md und beide Übergabedokumente. Erkenne das Betriebssystem (Windows 11), führe git pull --ff-only aus und prüfe mit scripts\windows\diagnose.ps1 die Umgebung. Teste setup.ps1 und diagnose.ps1, behebe Fehler in den Windows-Skripten, ermittle (nur lesend) vorhandene ComfyUI-Installationen, Python/GPU und trage die Windows-Daten in docs/SYSTEM_WINDOWS11.md ein. Ergänze PROJECT_STATUS.md, CHANGELOG.md und WEBSITE-LOG.md (Betriebssystem Windows 11 nennen), committe und pushe nach main. Ändere keine bestehenden Installationen.
```
