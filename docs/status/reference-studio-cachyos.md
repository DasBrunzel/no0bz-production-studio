# Status: Reference Studio (CachyOS), Stand 2026-11-29

## 1. Auftrag / Thema
Lokales KI-Bildproduktions- und Multi-Reference-System (NO0BZ Reference Studio) auf Basis einer frischen ComfyUI-Installation. Erarbeitet wurden Systemanalyse (Phase 1), Multi-Reference-Engine (Phase 2), umfangreiche Modelltests mit Material aus dem Band-Projekt und einem Puppen-Projekt sowie eine Wissensbasis der Tests.

## 2. Fertig und getestet
- Frische ComfyUI 0.46.0 (eigener Ordner, Python 3.11, torch 2.11 cu128, ComfyUI-GGUF); bestehende Installationen unverändert, Modelle per extra_model_paths.yaml eingebunden; Startscript.
- Studio-Paket `src/no0bz_studio`: ComfyUI-Client, Workflow-Manifest mit Platzhaltern, Rollen (Charakter/Outfit/Location/Objekt/Licht/Stil), Formate (16:9, 9:16, 4:3, 3:4, 1:1), Ergebnisablage ohne Überschreiben mit Sidecar-JSON, CLI (status/workflows/generate/qc-face). 27 Unit-Tests bestanden.
- Engines mit Workflows: Qwen-Image-Edit-2511 (GGUF + Lightning), FLUX.2 Klein 4B, FLUX.2 Klein 9B (+ Realismus-LoRAs), MiniMax H3 Image (max. 4 Referenzen auf 8 GB), SAM3.1-Segmentierung, Kamerawinkel-LoRA, Refinement.
- Gesichtsmetrik (InsightFace ArcFace, Schwellwerte kalibriert).
- Wissensbasis `docs/knowledge/modelltests.md` mit 39 Einträgen (auch Fehlschläge), `docs/IDEEN_SAMMLUNG.md`, Leitfaden, Berichte unter `docs/` und `reports/`.
- Puppen-Variante des Referenzbildplans (59 Abschnitte) per Skript erzeugt.

## 3. Offen / funktioniert nicht
- Phase 3 (Studio-Oberfläche) nicht begonnen, nicht freigegeben. Phasen 4 bis 6 offen.
- Text auf handgeschriebenen Requisiten (CD-R) bleibt unzuverlässig.
- Reste von Beschriftungen aus Charakterbögen in einem Kostümbild; Requisiten wirken teils wie Makrofotos statt puppengroß.
- H3 Image mit 5 Referenzen: Speicherfehler auf 8 GB; mit größerer GPU ungetestet.
- OmniGen2 und die geladenen Civitai-Workflows waren nicht nutzbar.
- Qwen vermischt Figuren ab 3 Referenzen.
- Laufzeit einzelner Tests nicht gemessen (so eingetragen).

## 4. Entscheidungen
- Kade-Bilder ohne Zusatzreferenzen (Gesichtsmetrik zeigte Abweichung).
- Kein LoRA-Training; Fokus auf sehr gute Referenz- und Startbilder.
- Ausgabe privat/nicht kommerziell (Klein 9B nicht-kommerzielle Lizenz akzeptiert).
- Für jeden Zweck das passende Modell, nicht an ein Modell gebunden; Qualität vor Geschwindigkeit.
- Jeder Test wird sofort in die Wissensbasis eingetragen.

## 5. Werkzeuge / Modelle
ComfyUI, ComfyUI-GGUF, Qwen-Image-Edit-2511, FLUX.2 Klein 4B/9B, MiniMax H3 Image, SAM3.1, RealESRGAN, Multiple-Angles-LoRA, Realismus-LoRAs (Civitai), InsightFace buffalo_l, Python 3.11, Git. Hardware: RTX 3060 Ti 8 GB, 62 GB RAM.

## 6. Schwierigkeiten
Civitai-Downloads nur über angemeldeten Browser; H3-Speicherlimit; unfairer Engine-Vergleich durch unterschiedliche Gesichtsgröße/Ausschnitt; KI-Look vor allem durch Prompt-Wörter; Outfit-Tausch zunächst schwach (mit 9B-Edit verbessert); mehrere Shell-/JSON-Fallstricke (dokumentiert).

## 7. Nächster Schritt
Vorschlag: standardisierte Testmatrix mit mehreren Seeds und gleichem Bildausschnitt, danach gezielte Behebung der offenen Schwächen (Text auf Requisiten, Maßstab, Beschriftungsreste). Phase 3 erst nach Freigabe durch den Benutzer.

## 8. Bildvorschläge
- Vergleich Qwen vs. Klein 9B bei gleicher Szene (Realismus).
- Vorher/Nachher Outfit-Tausch.
- Puppen-Charakterbogen und daraus erzeugte Band-Szene.
- Referenzkette Set, Auto, Innenraum aus dem Video-Plan.
- Kontaktbogen der Gesichtsmetrik-Ergebnisse.
