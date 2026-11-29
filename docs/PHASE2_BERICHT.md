# Phase 2 – Multi-Reference Engine: Bericht (CachyOS, 2026-11-29)

## Untersucht / geaendert
Neues Python-Paket `src/no0bz_studio/` (nur Standardbibliothek, Python >= 3.11, plattformneutral mit `pathlib`):

| Modul | Aufgabe |
|---|---|
| `comfy_client.py` | offizielle ComfyUI-HTTP-API: Status, Node-Liste, Upload, Queue, Warten, Abruf; verstaendliche deutsche Fehler (nicht erreichbar, Workflow abgelehnt mit Node-Name, Ausfuehrung fehlgeschlagen, Zeitueberschreitung) |
| `workflows.py` | `workflows/manifest.json` (ID, Version, Engine, Modus, Referenzzahl, Modelle, Nodes, Eingaben, Test-Stand); Platzhalter-Rendering, Auswahl nach Engine/Modus/Referenzzahl |
| `roles.py` | Referenzrollen (character, outfit, location, object, lighting, style), Referenzschutz-Standardlisten, Prompt-Aufbau ("Image N shows ... keep its ... identical") |
| `formats.py` | 16:9 und 9:16 (standard 1280x720, hd 1536x864; Kanten durch 16 teilbar) |
| `results.py` | Ergebnis + Sidecar-JSON (Workflow-ID/-Version, Seed, Prompt, Referenzen mit SHA-256, Status `unreviewed`); **exklusives Schreiben, Dateien werden nie ueberschrieben** (Versionszaehler) |
| `engine.py` | Orchestrierung, Vorab-Pruefung der ComfyUI-Nodes, max. 4 Bilder pro Aufruf (keine Schleifen), Freigabe bleibt beim Benutzer |
| `cli.py` | `python -m no0bz_studio.cli status | workflows | generate` |

Workflows (`workflows/`): `qwen/multiref_1..3`, `flux2/multiref_1..3`, `flux2/text_to_image`, `qwen/edit_2refs_keep_size`, `qwen/camera_angle_lora`, `qwen/segment_swap`. Begruendung der Architektur: `docs/architecture.md`.

## Tests
- **Unit** (`python3 -m unittest discover -s tests/unit`): 19 Tests, alle bestanden (Formate, Rollen/Prompt, jeder Workflow rendert und stimmt mit Manifest ueberein, Ergebnis ueberschreibt nie, Fehlermeldungen, Engine-Ende-zu-Ende mit simuliertem ComfyUI, Limit `count`, Pflicht-Variablen, fehlende Nodes).
- **Integration** (echtes ComfyUI, RTX 3060 Ti 8 GB, Material des Band-Projekts, nur lesend):

| Lauf | Workflow | Ergebnis |
|---|---|---|
| A: Kade + Bass + Dach, 16:9 | qwen.multiref.3 | Identitaet und Bass gut; Ort nur grob uebernommen (keine Backsteinmauer/Skyline), weniger genau als im Vortest |
| B: Kade allein, 9:16 | qwen.multiref.1 | Sehr gut |
| C: Kade + Bass, 16:9 | flux2.multiref.2 | Gesicht gut; Bass wirkt glitzernd statt matt, weniger referenztreu als Qwen |
| D: leerer Proberaum aus der Planung, 1536x864 | flux2.text_to_image | gut |
| E: Bass per Textmaske tauschen | qwen.segment_swap | Bass ersetzt, Rest unveraendert |
| Fehlerfall: ComfyUI aus | CLI | verstaendliche Meldung mit Hinweis auf Startskript, Exit-Code 1 |

## Was funktioniert / Grenzen (ehrlich)
- Funktioniert: ComfyUI-Anbindung, Referenzuebergabe mit Rollen, Generierung mit 0-3 Referenzen in 16:9 und 9:16, lokales Inpainting per Segment-Swap, nachvollziehbare Ergebnisverwaltung.
- **Nicht umgesetzt: Refinement** (Detail-/Upscale-Durchlauf) – nur als Ziel in der Architektur; Phase 2 ist damit **nicht vollstaendig abgeschlossen**, sondern bis auf diesen Punkt erfuellt.
- `flux2.multiref.2/3` und `qwen.multiref.1` sind frisch erzeugt; `flux2.multiref.3` ist nicht gelaufen (Manifest: `tested: false`).
- Ort-Referenzen werden von Qwen nicht immer exakt uebernommen; Text auf Kleidung ist unzuverlaessig (siehe `reports/system_audit.md`). Das gehoert in Phase 4 (QC).
- Studio-/Produktionsprojekt-Doppelspeicherung ist Phase 5; `data_dir` ist bisher ein Ordner.
- Seed-Verhalten: Mehrere Bilder pro Aufruf nutzen Seed, Seed+1, ...

## Entscheidungen / noetige Freigaben
- Qwen als Standard-Engine, FLUX Klein 4B fuer Entwuerfe/Sets (bestaetigt durch Test C).
- Keine neuen Downloads fuer Phase 2.

## Naechster Schritt
Refinement-Workflow ergaenzen (z. B. Upscale per vorhandenem Modell) und Phase 3 (Studio-Oberflaeche) beginnen. Vorher Freigabe/Priorisierung durch den Benutzer.
