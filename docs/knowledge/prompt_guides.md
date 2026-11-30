# Prompt-Leitfaeden je Modell (Quellen und Zusammenfassung)

Grundlage fuer den Prompt-Assistenten (`src/no0bz_production_studio/prompt_assistant.py`). Eigene Zusammenfassung; Erfahrungen aus
den eigenen Tests stehen in `docs/PROMPT_LEITFADEN.md` und `docs/knowledge/modelltests.md`. Stand 2026-11-30, bitte bei neuen Modellversionen pruefen.

## FLUX.2 Klein (4B/9B)
- Fliessende Saetze statt Stichwortlisten; Wichtiges zuerst: Motiv, Handlung, Stil, Umgebung, Details. Klein wertet Prompts nicht automatisch auf.
- Referenzen per Nummer benennen ("image 1", "image 2") und jeder Rolle zuweisen; beschreiben, was sich aendert und wie Elemente kombiniert werden, nicht was die Referenz zeigt. Hoechstens 4 Referenzen.
- Stil-/Stimmungsangaben am Ende halten Serien konsistent.
- Quellen: <https://docs.bfl.ai/guides/prompting_guide_flux2_klein>, <https://fal.ai/learn/devs/flux-2-klein-prompt-guide>, <https://docs.bfl.ai/guides/prompting_guide_flux2>

## Qwen-Image-Edit-2511
- Wie ein Arbeitsauftrag formulieren: was sich aendert und was gleich bleibt. Gut mit 1 bis 3 Eingabebildern; Rollen der Bilder benennen ("image 1/2/3"), bei Mehrfachbildern angeben, welches Element aus welchem Bild kommt.
- Kein offizieller Prompt-Leitfaden gefunden; Hinweise stammen aus Modellkarte, ComfyUI-Doku und Drittanbieter-Leitfaeden (nachpruefen).
- Quellen: <https://huggingface.co/Qwen/Qwen-Image-Edit-2511>, <https://docs.comfy.org/tutorials/image/qwen/qwen-image-edit-2511>, <https://replicate.com/qwen/qwen-image-edit-2511>

## MiniMax H3 (Bild)
- Referenzen als `<Picture N>`; klare, ausfuehrliche Saetze, Rollen und Handlungen je Figur zuordnen. Prompt-Hilfen aus der Community: <https://github.com/duckyshell/ComfyUI-MiniMaxH3-Prompt-Writer> (UI-Erweiterung, Ollama oder GGUF) und <https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI>; offizielle ComfyUI-Doku: <https://docs.comfy.org/tutorials/video/minimax/minimax-h3-prompt-guide>.
- Der Prompt-Assistent baut dieses Prinzip nach (Regeln plus optional lokales Sprachmodell), ohne die Erweiterungen zu benutzen.

## Regeln aus den eigenen Tests (Kurzfassung)
Siehe `docs/PROMPT_LEITFADEN.md`: Handlung zuordnen und Gegenteil ausschliessen; Ortsreferenzen ohne Personen; Filter-Woerter vermeiden; Kamera-LoRA fuer Einstellungsgroesse; stilisierte Figuren ohne Realismus-Text; ab 3 Figuren nicht Qwen.
