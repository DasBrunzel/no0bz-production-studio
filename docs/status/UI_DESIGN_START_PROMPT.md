# Start-Prompt fuer den Design-Chat (Oberflaeche modernisieren)

```
Lies CLAUDE.md, PROJECT_STATUS.md und docs/UI.md. Erkenne das Betriebssystem, fuehre git pull --ff-only aus.

Auftrag: Modernisiere das Design der Studio-Oberflaeche komplett (hochmodern, ruhig, bildzentriert: Galerie, Kartei, Referenzen, Erzeugen, System). Arbeite NUR im Frontend. Ein Framework mit Build-Werkzeug (z. B. Vite + React/Svelte/Vue, Tailwind o. ae.) ist ausdruecklich erlaubt; Node/npm ist vorhanden. Regeln dafuer: Quellcode in src/no0bz_production_studio/ui/frontend/ (node_modules nicht versionieren, steht in .gitignore), das gebaute Ergebnis kommt nach src/no0bz_production_studio/ui/static/ und wird MITVERSIONIERT, damit scripts/linux/start.sh und scripts/windows/start.ps1 weiter ohne Node laufen (Betrieb lokal, kein Internet, keine CDN-Abhaengigkeit, Schriften lokal einbetten). Dev-Server mit Proxy auf die API (Port aus config/local.toml, Standard 8765) ist ok. Dokumentiere Build-Befehle in docs/UI.md und scripts (build_ui.sh/.ps1). npm-Pakete bewusst waehlen (wenige, bekannte), nichts Ungeprueftes.

Verbindlich (nicht aendern):
- Backend/API bleibt unveraendert (src/no0bz_production_studio/ui/app.py, cards.py, review.py, jobs.py, Endpunkte siehe docs/UI.md). Brauchst du etwas Neues in der API, notiere es als Wunsch statt es einzubauen.
- Funktionen bleiben vollstaendig: Erzeugen (Referenzen, Rollen, Engine, Workflow, Format, Prompt-Vorschau, Warnungen), Galerie mit Freigeben/Ablehnen (nur durch Klick des Benutzers), Gesichtsmetrik, Referenzen (Upload, Mehrfachauswahl, Gruppen, Filter), Kartei/Charakterkarten (Felder, Bildinfos, Hauptbild, Verwalten, Kategorie verschiebt), System.
- Keine Auto-Freigabe, keine Schleifen, Kade-Modus-Regeln, nie Originale ueberschreiben; Texte deutsch.
- Beim Umbau von app.js die vorhandene Logik erhalten; IDs/Funktionsnamen nur aendern, wenn alles konsistent bleibt.

Test: PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/unit (muss gruen bleiben); Oberflaeche mit scripts/linux/start.sh starten und im Browser auf allen vier Seiten pruefen (auch schmale Breite). Statusdateien (PROJECT_STATUS.md, CHANGELOG.md, WEBSITE-LOG.md) pflegen, am Ende committen und pushen. Keine ComfyUI-Starts ohne Freigabe.
```
