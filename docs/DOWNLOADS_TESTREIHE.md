# Downloads für die Testreihe (manuell, civitai braucht deine Anmeldung)

Ablage-Ordner des Studio-ComfyUI (`install_dir` aus deiner `config/local.toml`, hier als `<COMFY>` geschrieben):
`<COMFY>/models/loras/`. Workflow-Dateien (JSON) bitte in einen Ordner `Bilder/Downloads/` im Projekt legen (wird nicht versioniert).
Nichts überschreiben: gibt es die Datei schon, nicht erneut speichern. Sag mir danach Bescheid, ich prüfe Größe und Hash und fange an.

## Test 2: BFS – Best Face Swap für H3 Image (civitai)
Seite: https://civitai.com/models/2027766 – dort die Version **„H3 I. Multi Char. Swap“** (Basismodell MiniMax H3 Image, Version 3479493) wählen. Nicht die Versionen „H3 Character Swap …“ (die sind für das Video-Modell).

| Datei | Größe | Speichern in |
| --- | --- | --- |
| `minimax_h3_image_character_swap_multiple_by_color_fro_v0.1.safetensors` | 71,5 MB | `<COMFY>/models/loras/` |
| `minimax_h3_image_character_swap_multiple_by_color_workflow_v0.1.json` | 0,1 MB | `Bilder/Downloads/` |

Direktlink der Version: https://civitai.com/api/download/models/3479493 (liefert die Modelldatei; die Workflow-Datei auf der Seite unter „Files“ der Version einzeln laden).
Hinweis: Das Modell tauscht Figuren „nach Farbe“ (Markierung in der Quelle); der Test nutzt nur erfundene Figuren aus deiner Kartei, SFW.

## Test 4: Krea 2 Identity Edit – kein Download nötig
`krea2_identity_edit_v2.safetensors` liegt schon in `~/ComfyUI_MiniMaxH3/ComfyUI/models/loras/krea2/`, Krea 2 Turbo ebenfalls. Das Studio-ComfyUI sieht diesen Ordner nicht. Ich würde die Datei **in `<COMFY>/models/loras/` kopieren** (kopieren, nicht verschieben; der Original-Ordner bleibt unberührt). Bitte sag mir, ob das okay ist.
Optional zum Vergleich: der Workflow von Lonecat (https://civitai.com/models/2803688, Version „V8.0 ID Edit Upgrade“, Datei `Lonecat's Krea2 Identity Edit & Head Swap V8.0 (2).json`, 0,2 MB) nach `Bilder/Downloads/`. Er kann Custom Nodes verlangen; ich lese ihn nur und frage vorher, bevor ich etwas installiere.

## Danach (noch nicht nötig)
Test 3 und 6 brauchen die AusBoss-Nodes (Installation nur nach deiner Freigabe). Test 5 (Slider) und 7 (Qwen Image 2.1) kündige ich mit Größe und Links an, wenn sie dran sind.
