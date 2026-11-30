# Start-Prompt fuer den Design-Chat (Oberflaeche modernisieren)

```
Lies CLAUDE.md, PROJECT_STATUS.md und docs/UI.md. Erkenne das Betriebssystem, fuehre git pull --ff-only aus.

Auftrag: Modernisiere das Design der Studio-Oberflaeche komplett (hochmodern, ruhig, bildzentriert: Galerie, Kartei, Referenzen, Erzeugen, System). Arbeite NUR im Frontend: src/no0bz_studio/ui/static/ (index.html, style.css, app.js; Frameworks/Build nur nach Absprache, Betrieb bleibt lokal ohne Internet, keine CDN-Abhaengigkeit).

Verbindlich (nicht aendern):
- Backend/API bleibt unveraendert (src/no0bz_studio/ui/app.py, cards.py, review.py, jobs.py, Endpunkte siehe docs/UI.md). Brauchst du etwas Neues in der API, notiere es als Wunsch statt es einzubauen.
- Funktionen bleiben vollstaendig: Erzeugen (Referenzen, Rollen, Engine, Workflow, Format, Prompt-Vorschau, Warnungen), Galerie mit Freigeben/Ablehnen (nur durch Klick des Benutzers), Gesichtsmetrik, Referenzen (Upload, Mehrfachauswahl, Gruppen, Filter), Kartei/Charakterkarten (Felder, Bildinfos, Hauptbild, Verwalten, Kategorie verschiebt), System.
- Keine Auto-Freigabe, keine Schleifen, Kade-Modus-Regeln, nie Originale ueberschreiben; Texte deutsch.
- Beim Umbau von app.js die vorhandene Logik erhalten; IDs/Funktionsnamen nur aendern, wenn alles konsistent bleibt.

Test: PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/unit (muss gruen bleiben); Oberflaeche mit scripts/linux/start.sh starten und im Browser auf allen vier Seiten pruefen (auch schmale Breite). Statusdateien (PROJECT_STATUS.md, CHANGELOG.md, WEBSITE-LOG.md) pflegen, am Ende committen und pushen. Keine ComfyUI-Starts ohne Freigabe.
```
