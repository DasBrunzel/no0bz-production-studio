# Architekturentwurf (Phase 1, Entwurf)
- Studio-Backend (Python) spricht ausschliesslich die ComfyUI-HTTP-API an (Referenz: `tests/integration/run_comfy_workflow.py`: Upload, `/prompt`, `/history`, `/view`). ComfyUI-URL konfigurierbar (`config/local.toml`).
- Workflows als JSON mit Platzhaltern ({{REF1}}, {{PROMPT}}, {{SEED}}, {{WIDTH}}, {{HEIGHT}}) unter `workflows/flux2/` und `workflows/qwen/`; je Workflow Manifest (ID, Version, Modelle, Nodes) folgt in Phase 2.
- Zwei Engines: FLUX.2 Klein (schnell, ReferenceLatent-Kette, Entwuerfe) und Qwen-Image-Edit-2511 GGUF + Lightning-LoRA (bis 3 Bilder nativ, bessere Referenztreue; Prioritaet laut "Referenztreue vor Geschwindigkeit").
- Ausgabe 16:9/9:16 ueber leeres Latent in Zielgroesse; Referenzrollen im Prompt Builder.
- QC (Phase 4): Gesichts-/Objektvergleich; vorhanden u.a. ultralytics-Modelle, SAM; Benutzer bestaetigt Korrekturen.
- VRAM 8 GB: beide Modelle laufen mit dynamischem Offloading (ComfyUI), nur ein grosses Modell gleichzeitig.
