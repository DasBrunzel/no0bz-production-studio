# Prompt-Leitfaden (aus den Tests vom 2026-11-29)

Gilt fuer die lokalen Engines (Qwen-Image-Edit-2511, FLUX.2 Klein 4B/9B). Belege: `reports/system_audit.md`, `docs/QC_FACE.md`.

## Referenzen
- Jede Referenz mit Rolle und Nummer benennen ("Image 1 shows ..."; macht `roles.build_prompt`). Reihenfolge: Person(en), Objekt, Ort.
- **Handlungen explizit zuordnen und das Gegenteil ausschliessen** (Puppen-Duo-Test): "Puppe aus Bild 1 spielt Bass und hat KEIN Mikrofon; Puppe aus Bild 2 haelt das Mikrofon und hat KEIN Instrument". Ohne diese Zeile vertauschte Qwen Mikro/Bass, 9B gab beiden einen Bass.
- **Ortsreferenzen ohne Personen** verwenden; sonst werden Personen und Gegenstaende mit uebernommen (Drummer, Gitarre). Ortsmerkmale im Text nennen (Qwen uebernimmt Orte sonst nur grob).
- Objekte (Instrumente) bevorzugt mit Qwen / `qwen.segment_swap`; 9B verdoppelt Instrumente gelegentlich.
- Kade: nur freigegebene Kade-Bilder, **ohne Ref1/Ref2** (Entscheidung des Benutzers).
- Charakterboegen (mehrere Ansichten auf einem Bild) koennen **direkt als eine Referenz** dienen; Prompt: "Zeichne ein einzelnes Bild, nicht den Charakterbogen". Rueckansichten gelingen dank der Bogen-Ansichten. Gruener Hintergrund nicht noetig zu entfernen, wenn der ganze Bogen genutzt wird; bei Ausschnitten Gruen vorher durch Grau ersetzen.

- **Gruppen ab 3 Figuren:** Qwen vermischt Merkmale und dupliziert Figuren; 9B (bis 4 Refs) trennt besser, Fehler bei Instrumenten bleiben moeglich. Alternativ Figuren einzeln erzeugen und per Inpainting zusammensetzen.
- Marionetten-Effekte (Faeden, Spielleiste) lassen sich im Prompt ausdruecklich verlangen und gelingen mit Qwen.

- **Szene schrittweise aufbauen:** `qwen.edit.keep_size.2` (Szene als Bild 1, Charakterbogen als Bild 2) fuegt eine Figur ein und laesst den Rest stehen; Position genau beschreiben, sonst wird die Figur verdeckt.
- **Kontinuitaet ueber mehrere Einstellungen:** die erste Szene als weitere Referenz mitgeben haelt Buehne und Ausstattung konstant. **Einstellungsgroesse (Totale/Nahaufnahme) befolgt Qwen im Prompt kaum**; die Kamera-LoRA (`qwen.camera_angle`, z. B. `<sks> front view eye-level shot close-up` bzw. `wide shot`) steuert sie zuverlaessig.
- **Mund offen / Ausdruck aendern:** "Keep everything identical ... only change his expression" funktioniert gut (Lipsync-Referenzen).
- Qwen uebernimmt das Framing der Referenz (Portrait-Referenz -> Halbkoerper), "full body" wird ignoriert; fuer Ganzkoerper eine Ganzkoerper-Referenz zuerst geben oder 9B nutzen.

- **Lichtreferenz** (Rolle `lighting`): ein Bild mit der gewuenschten Lichtstimmung als Referenz funktioniert gut (Qwen).
- Der Ausschnitt folgt der **ersten Referenz**: Ganzkoerper-Bild zuerst geben, wenn ein Ganzkoerperbild gewuenscht ist.
- **Outfit-Tausch:** am besten mit **Klein 9B** (`flux2_9b.multiref.2`: Quellbild zuerst, Outfit-Referenz danach, "Replace the ... Keep everything else unchanged: face, ..."); Gesicht bleibt (0,93), Schnittform passt. `qwen.segment_swap` haelt alles ausserhalb der Maske pixelgleich, uebernimmt aber die alte Schnittform; fuer Objekte (Instrumente) gut, fuer Kleidung zweite Wahl. Qwen-Komplett-Edit fuer Outfits meiden (uebernimmt ganzes Outfit inkl. Brille/Hose).

## Gesichts-Korrektur (Test 2026-11-30)
- Per Ausschnitt mit **Klein 9B** ("Replace the face ... Keep everything else unchanged"); Qwen ungeeignet (uebernimmt das Framing der Referenz). **Keine Merkmale wie Bart, Brille, Tattoos im Prompt nennen**, sie werden hinzugezeichnet; Besonderheiten nur als Zusatzanweisung, wenn wirklich gewollt.
- Hilft nur bei deutlich abweichenden Gesichtern; passende Gesichter werden nicht besser.

## Natuerlicher Foto-Look (Realismus)
- Filter-Woerter vermeiden: cinematic, dramatic, golden hour, glowing, vibrant, moody, HDR, 8k, bokeh (das Studio warnt, `roles.FILTER_WORDS`).
- `--realism` haengt an: "Unedited candid smartphone snapshot, natural flat lighting, no filter, no HDR, no color grading, visible skin pores and imperfections, ordinary uncinematic framing."
- Engine-Wahl: **MiniMax H3 Image** (`h3image`, `<Picture n>`) fuer Szenen mit Ort + mehreren Figuren (4 Refs auf 8 GB, ca. 3-5 min/Bild); **Klein 9B** (`flux2_9b`) fuer fotografische Szenen (ca. 50 s); **Qwen** fuer exakte Referenz-/Objekttreue und fuer stilisierte Figuren (Puppen, Illustration); 4B fuer schnelle Entwuerfe, Sets, Refinement.
- Zweistufig: Qwen-Bild (neutraler Prompt) -> 9B mit "same pose and composition, flat overcast daylight, natural neutral colours" nimmt den Filter-Look.
- **Stilisierte Figuren: `--realism` NICHT verwenden.** Stilsatz im Prompt wiederholen ("stylised wooden jointed marionette puppet, glossy 3D toy look, not a real human").

## Kostueme und Schrift
- Fuer Kostuem-/Logo-Referenzen 9B verwenden (Schrift und "keine Stulpen" gelangen dort deutlich besser als mit Qwen). Buchstaben koennen von Haaren/Baerten verdeckt werden.

## Stilwechsel (Puppen-Version der Planung)
- Ein bestehender Prompt-Plan laesst sich in einen anderen Stil uebertragen, indem nur der **Stil-Schwanz** ersetzt wird (Foto -> "handgebaute Miniatur-Kulisse / glossy 3D toy look") und Personenbeschreibungen durch "Use the puppet ... (image 1 is its character sheet)" ersetzt werden (`scripts/make_puppet_plan.py`).
- Qwen mit Charakterbogen liefert Kostuem-Figuren mit lesbaren Logos; 9B liefert Miniatur-Sets; die Kette Set -> Auto -> Innenraum bleibt konsistent.
- Requisiten: "puppet-sized" allein reicht nicht; "tiny scale, macro photo of a handmade miniature prop" betonen.
