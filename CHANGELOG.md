# Changelog

## [Unreleased]

### Added (2026-12-10, CachyOS, Kleidungswechsel-Test)
- `docs/knowledge/modelltests.md`: Test Kleidungswechsel für eine Kartei-Figur (Outfit erzeugen, Qwen 2.1 + Outfit-Swap-LoRA, Gegenmittel gegen übernommene Puppenteile, Look als Referenz in Szenen, Outfit herauslösen). Kein Code geändert.

### Changed (2026-12-10, CachyOS, Kleidungswechsel-Test)
- `PROJECT_STATUS.md`, `docs/IDEEN_SAMMLUNG.md`: veralteter Vermerk „Outfit-Swap-LoRA nicht getestet“ korrigiert.

### Fixed (2026-12-10, CachyOS, QC-Fehlalarme Format und Gesicht)
- `qc/checks.py` `check_format`: neuer Parameter `size_from` (Manifest-Eigenschaft des Workflows). Workflows mit eigener Ausgabegröße (`reference1`, `workflow`: Video-Standbilder, Pose-Karten, Charakterbögen, Hochskalieren, Edits) → „nicht geprüft“ mit Hinweis statt „weicht ab“; `format` und unbekannte Workflows werden wie bisher geprüft. Aufrufer `POST /api/qc/check` und `scripts/qc_eval_real.py`. Nachmessung: 53 „weicht ab“ → 0, 454 ok, 76 nicht geprüft.
- `qc/face.py`: Gesichtswahl nimmt das größte Gesicht mit Erkennungswert ≥ 0,65 (`MIN_DET_SCORE`, `pick_face`); bei Workflows mit `faces_same_person` (Charakterbogen, Close-ups) das Gesicht mit der höchsten mittleren Ähnlichkeit. Ergebnis zusätzlich mit `face_index`, `face_px`, `face_det`, `face_rule`. Charakterbogen mit Hinterkopf als größtem „Gesicht“: 0,03 → 0,85; alle anderen 199 Werte unverändert. Begründung `docs/QC_FACE.md`.

### Added (2026-12-10, CachyOS, QC-Fehlalarme Format und Gesicht)
- `workflows/manifest.json`: Eigenschaft `faces_same_person` für `h3.charsheet.1` und `h3.charsheet_closeups.2`; `WorkflowRegistry.spec_for(meta)` findet den Workflow eines Ergebnisses aus dem Sidecar.
- Tests: `tests/unit/test_qc_face_pick.py`, Formatfälle und Manifest-Prüfung in `tests/unit/test_qc_checks.py`, `--neu`-Dateiname in `tests/unit/test_qc_eval_reasons.py`.

### Changed (2026-12-10, CachyOS, QC-Fehlalarme Format und Gesicht)
- `scripts/qc_eval_real.py --neu` legt immer eine freie neue Datei an (`rohdaten_<Datum>_2.jsonl` usw.), statt eine vorhandene Datei vom selben Tag weiterzuführen (das hätte alle Bilder übersprungen); Fortsetzen geht ohne `--neu`. Gesichtszeile der Rohdaten mit `det` und `rule`.

### Added (2026-12-10, CachyOS, Ablehnungsgründe)
- Ergebnisansicht: „Ablehnungsgrund“ als anklickbare Stichwörter (Mehrfachauswahl, freiwillig: Text, unscharf, Gesicht falsch, abgeschnitten, Hände/Anatomie, Ort falsch, Kleidung falsch, Objekt falsch, Stil, Belichtung, Geschmack, Sonstiges) neben der freien Notiz; gespeichert nur beim Klick auf „Ablehnen“, keine Tastenkürzel.
- `review.py`: `REJECT_REASONS`, Feld `reasons` in `.review.json` (und im Historien-Eintrag der Ablehnung); `POST /api/review` nimmt `reasons` an und weist unbekannte Stichwörter mit 400 ab. Bei Freigabe/„ungeprüft“ wird das Feld geleert. Alte Dateien ohne Feld liefern `reasons: []`.
- `scripts/qc_eval_real.py`: Zusammenfassung zählt die Stichwörter (`reasons`, `rejected_without_reason`) und jede Prüfung je Stichwort (`grund:<Stichwort>`, `face_nach_grund`, `reference_nach_grund`).
- Tests: Unit-Tests für Speicherung, Prüfung, alte Dateien, API, Gleichheit der Listen in Python und `labels.js` sowie die Auswertung im Skript (`tests/unit/test_qc_eval_reasons.py`); Klick-Test im Browser an einer eigenen Testausgabe.

### Changed (2026-12-10, CachyOS, Klick-Test neuer Prompt)
- `POST /api/qc/clean-text`: Vermerk `qc_text_fix` speichert zusätzlich den verwendeten `prompt`, damit nachvollziehbar ist, mit welcher Anweisung ein Bild entstand. Unit-Test `test_qc_clean_text_queues_job_and_keeps_original` angepasst. Klick-Test des neuen Prompts (nur Hauptzeile): „JAZZ NIGHT“ genau einmal, Fußzeile bleibt, Originalgröße, außerhalb der Maske pixelgleich, 57 s.

### Fixed (2026-12-10, CachyOS, doppelter Wunschtext)
- `qc/checks.py` `text_clean_prompt`: Ersetzen-Prompt ändert nur noch die **Hauptzeile** je Objekt („Replace only the main headline on each poster … All other text on the poster stays exactly as it is“) statt „all lettering“. Ursache des doppelten „JAZZ NIGHT“: Im 1.2.0-Ausschnitt sind Überschrift und Fußzeile des Plakats groß lesbar, „all lettering“ ersetzte beide (5 von 5 Seeds; 1.1.0 mit bytegleicher Maske nie). Neuer Prompt: 6 von 7 Läufen genau einmal, Schärfe unverändert. Unit-Test `test_text_clean_prompt` erweitert. Wirkt nach Neustart des Studios.

### Tests (2026-12-10, CachyOS, Trefferwahl im echten Lauf)
- „Schrift entfernen oder ersetzen“ per Klick mit 1 und 8 Treffern (Plakat → „JAZZ NIGHT“): Originalgröße, außerhalb der Maske pixelgleich, Vermerk `qc_text_fix.max_objects` 1 bzw. 8, 67 s / 51 s; Laplace-Varianz im Plakat 2088 gegen 434 (Original 3077). Seed-Reihe 1.2.0 gegen 1.1.0 (4 Seeds) und zwei Prompt-Fassungen (je 7 Läufe), Details `docs/knowledge/modelltests.md`.

### Changed (2026-12-10, CachyOS, QC an echten Ergebnissen)
- `qc/checks.py`: Ortsvergleich nutzt das Maximum aus Gesamtbild und bestem Ausschnitt (`method: clip-best`), Schwellen 0,80/0,88 unverändert. Gemessen an echten Ergebnissen: passende Orte „weicht ab“ 11 → 3 von 29, fremde Orte weiter 0 „passt“ (203 Paare). Hinweistext der Schärfeprüfung nennt glatte Flächen und flache Zeichenstile.

### Added (2026-12-10, CachyOS, QC an echten Ergebnissen)
- `scripts/qc_eval_real.py --neu`: misst alle Bilder frisch in eine neue Datei mit Datum (alte Rohdaten bleiben). Nachmessung der Ortsregel: 20 passt, 6 unsicher, 30 weicht ab (27 davon Platzhalter-Referenz); vorher 17/1/38.
- `scripts/qc_eval_real.py`: misst alle QC-Prüfungen und die Gesichtsmetrik an den Ergebnissen unter `Bilder/Data/` (nur Lesen, NSFW nur gezählt, Rohdaten lokal, Wiederaufnahme). Auswertung in `docs/QC_ERWEITERT.md` und `docs/QC_FACE.md`; Unit-Test `test_location_uses_best_of_whole_and_tiles`.

### Changed (2026-12-10, CachyOS, Nachtest Stil-LoRAs)
- `workflows/lora_catalog.json`: Amano, JoeyRex, Marathon und h3paint nach Nachtest (3 Seeds × 3 Stärken, 99 Läufe) mit neuen Notizen und `strength.tested` (Amano 1,0, JoeyRex 0,7, Marathon 1,0, h3paint 0,7); h3paint mit Trigger `h3paint_style` aus den Datei-Metadaten. Nichts umgestuft.

### Removed (2026-12-10, CachyOS, Entscheidung des Benutzers)
- LoRA Marathon Art Style entfernt: Kopie im Studio-LoRA-Ordner gelöscht (Original bleibt im Download-Ordner), Katalogeintrag entfernt, damit nicht freigegeben. Grund: im Nachtest nur bei Sci-Fi wirksam, schreibt „MARATHON“ ins Bild. Test `test_removed_by_user_not_released` erweitert.

### Added (2026-12-10, CachyOS, Trefferwahl Schrift-Korrektur)
- „Schrift entfernen oder ersetzen“: Auswahl „Wie viele Treffer je Stichwort?“ (1–8, Standard 8) in der Oberfläche, `max_objects` in `POST /api/qc/clean-text` (geprüft, im Vermerk `qc_text_fix`). Mit 1 Treffer bleibt der Ausschnitt klein und der Bereich scharf (siehe Segment-Workflows 1.2.0). Unit-Test `test_qc_clean_text_segment_var_per_max_objects`, Klick-Test im Browser.

### Changed (2026-12-10, CachyOS, Segment-Workflows 1.2.0)
- `qwen.segment_clean.1` und `qwen.segment_swap` 1.2.0: Qwen bearbeitet nur noch einen **Ausschnitt** um die SAM3-Maske (Rand `context_factor` 1,5 + 64 px, ca. 1 MP) statt des ganzen Bildes; `AUSBOSS_NODES_CropForInpaint` / `AUSBOSS_NODES_StitchInpaint` (AusBoss 2.30, bereits installiert) ersetzen `GetImageSize`, `ImageScale`, `ImageBlur`, `ImageToMask`, `ImageCompositeMasked`. Ausgabe weiter in Originalgröße, außerhalb der Maske pixelgleich; leere Maske gibt das Original unverändert zurück. Gemessen: Plakat mit 1 Treffer Laplace-Varianz 885 → 2445 (Original 3114); weit verteilte Treffer ohne Gewinn.
- `scripts/segment_clean_test.py`: Optionen `--swap` (Segment-Swap), `--tag`, `--workflows` (A/B gegen eine alte Workflow-Version).

### Tests (2026-12-10, CachyOS, Segment-Workflows 1.2.0)
- Neu `tests/unit/test_segment_crop.py` (Verdrahtung Maske → Ausschnitt → Qwen → Stitch, Knotenliste = Datei), `test_segment_workflows_keep_original_size` angepasst. 399 Tests grün.

### Changed (2026-12-10, CachyOS, Segment-Workflows)
- `qwen.segment_clean.1` und `qwen.segment_swap` (1.1.0): Ergebnis in **Originalgröße** statt 1 MP. SAM3 maskiert das Original, das Qwen-Ergebnis wird auf Originalgröße skaliert und nur im Maskenbereich ins Original gesetzt (außerhalb pixelgleich). Neue Knoten `GetImageSize`, `ImageScale`.
- Korrekturlauf (Segment-Swap): `max_objects` (1–8) in `POST /api/qc/fix` und Auswahl „Wie viele Treffer je Stichwort?“ in der Oberfläche.

### Tests (2026-12-10, CachyOS, Klick-Test Trefferauswahl)
- Auswahl „Wie viele Treffer je Stichwort?“ im Browser per Klick geprüft (ohne ComfyUI, Warteschlange angehalten). Neuer Unit-Test `test_qc_fix_segment_var_per_max_objects`: `SEGMENT` im eingereihten Auftrag ist `book:3` bzw. bei einem Treffer `book`.

### Fixed (2026-12-10, CachyOS, Segment-Workflows)
- `sam3_mask_prompt` mit einem Treffer schickt nur das Stichwort: ein einzelnes `chair:1` reicht ComfyUI samt Suffix an den Text-Encoder weiter, SAM3 fand dann nichts.

### Fixed (2026-12-10, CachyOS, Aufräumblock)
- Meldungen erschienen bei offenem Fenster doppelt (z. B. „Schrift-Korrektur gestartet“ im Ergebnis-Dialog): Seite und jedes Fenster hatten einen eigenen Meldungsbereich. Jetzt zeigt nur das oberste Fenster (oder ohne Fenster die Seite) Meldungen an (`ui.dialogs`, `Toasts owner`).
- `tests/unit/test_model_paths.py`: Raw-Strings statt ungültiger Escape-Sequenz (`SyntaxWarning` weg).
- Klick-Test der LoRA-Auswahl mit Haken NSFW im Browser nachgeholt (keine Codeänderung nötig).

### Removed (2026-12-10, CachyOS, auf Wunsch des Benutzers)
- LoRAs Mystic XXX v4, nud3 (BetterNudes) und Linestyle entfernt: Kopien im Studio-LoRA-Ordner gelöscht (Originale bleiben im Download-Ordner des Benutzers), Katalogeinträge entfernt, damit gelten sie als „nicht freigegeben“. Test `test_removed_by_user_not_released` ergänzt.

### Changed (2026-12-10, CachyOS, Erwachsenen-LoRAs getestet)
- Die sieben `adult`-LoRAs mit Erwachsenen-Prompt getestet (34 Läufe über `krea2(.raw).identity_lora.2`, nur erfundene erwachsene Karte, jeder Auftrag durch `content_policy.check_request`); Katalog `strength.tested` und `notes` ergänzt, Ergebnisse in `docs/knowledge/modelltests.md`. Befund: Die Identity-LoRA übernimmt Kleidung aus dem Referenzbild; wirksam ist vor allem der NSFW-Helper bei +4.

### Added (2026-12-10, CachyOS, Krea 2 Anime)
- Bildmodell **Krea 2 Anime** (Bartablo Voltage Anime v0.1, Krea-2-Turbo-Fine-Tune, 13,5 GB, aus dem Download des Benutzers kopiert, Prüfsumme wie bei Civitai): Engine `krea2_anime`, Workflow `krea2_anime.text_to_image` (10 Schritte, CFG 1, ER SDE, LoRA-Slot Basis `krea2`), wählbar bei Requisit, Ort und Text zu Bild. 4 echte Läufe ohne Fehler, 391 Tests grün.

### Added (2026-12-10, CachyOS, LoRA-Paket des Benutzers)
- 29 LoRAs aus dem Download-Ordner des Benutzers ins Studio-ComfyUI kopiert (`loras/krea2/`, `loras/minimax_h3/`) und mit Trigger, Stärke, Quelle (Civitai-API) und SHA-256 in `workflows/lora_catalog.json` eingetragen; alle 29 getestet.
- Neue Inhaltsklasse `adult` im LoRA-Katalog: nur mit Haken Erwachsenen-Inhalt wählbar (`/api/loras?nsfw=true`, Engine prüft `req.nsfw`); Abzeichen „Erwachsenen-Inhalt“ in der LoRA-Auswahl, Auswahl bleibt beim Umschalten erhalten. Sieben LoRAs so eingestuft (vier NSFW-LoRAs, dazu Khyle, Linestyle, Snegovski nach dem Test).
- LoRA-Slot für `h3image.text_to_image` (höchstens 2); neue Workflows `krea2.identity_lora.2` und `krea2_raw.identity_lora.2` (Identity Edit mit LoRA-Slot, nicht `youth_safe`).
- Testskript `scripts/lora_batch_test.py` (Reihentest per JSON-Plan). Tests ergänzt (390 grün), u. a. „kein youth_safe-Workflow hat einen LoRA-Slot“.

### Changed (2026-12-10, CachyOS, Bedienung Workflow-Variablen)
- Manifestfeld `var_ui`: Workflow-Variablen bekommen auf „Erzeugen“ eine Auswahlliste (`choices`) oder ein Zahlenfeld (`type: number`, `min`/`max`/`step`) mit deutscher Beschriftung und Hinweis statt eines freien Textfelds (`generate/VarField.svelte`). Das Studio prüft die Werte vor dem Auftrag (`WorkflowSpec.check_vars`, auch in der Vorschau). Genutzt für Platzierung und Ref-Boost der Krea-Edit-Workflows.
- Abzeichen „Experimentell“ zeigt das Testdatum statt „noch ungetestet“, wenn der Workflow getestet ist.
- Statistik mit 24 weiteren Läufen in `docs/knowledge/modelltests.md`. Tests ergänzt (371 grün).

### Added (2026-12-10, CachyOS, Krea 2 offene Tests)
- Workflows `krea2.general_edit.2` und `krea2_raw.general_edit.2` (General-Edit-LoRA v2, Bearbeitung per Anweisung, 1 Referenz, experimentell); LoRA aus der alten Installation ins Studio kopiert, Katalogeinträge ergänzt.
- Variable `BOOST` (Ref-Boost, Standard 4) in den Krea-Identity- und General-Edit-Workflows.
- „Erzeugen“: Hinweis unter der Größenauswahl, wenn der Workflow eine größte Kantenlänge hat (`max_edge`, z. B. Krea 2 Raw); `/api/workflows` liefert `max_edge`.
- 20 echte Läufe (Seeds, Ref-Boost, Platzierung beim Umstellen, General Edit, Klick-Test) in `docs/knowledge/modelltests.md`.

### Changed (2026-12-10, CachyOS, Krea-2-Nodes 2.0.0)
- Studio-ComfyUI: Node-Paket `comfyui-krea2edit` mit Freigabe von 1.2.3 auf 2.0.0 aktualisiert (alte Version gesichert). `krea2.identity_edit.2` und `krea2_raw.identity_edit.2` haben die Variable `PLACE` (Platzierung der Person: `aligned (trained)` Standard, `beside (right of target)`). Echter Vergleich in `docs/knowledge/modelltests.md`; Standard unverändert.

### Added (2026-12-10, CachyOS, Krea 2 Raw)
- Bildmodell **Krea 2 Raw** (Grundmodell ohne Turbo, `krea2_raw_fp8_scaled.safetensors` von Comfy-Org/Krea-2, 13,1 GB, mit Prüfsumme ins Studio-ComfyUI geladen): Workflows `krea2_raw.text_to_image` (52 Schritte, CFG 3,5, optionaler LoRA-Slot Basis `krea2`) und `krea2_raw.identity_edit.2` (Identity-Edit-LoRA v2, 2 Referenzen, 20 Schritte, CFG 3), beide experimentell. Neue Engine `krea2_raw` auf „Erzeugen“; Modell „Krea 2 Raw“ bei Text zu Bild, Requisit und Ort.
- Manifestfeld `max_edge` (größte Kantenlänge, `formats.cap_edge`): Raw rechnet höchstens 1024 px je Seite. Tests ergänzt (370 grün), 7 echte Läufe ohne Fehler (`docs/knowledge/modelltests.md`).

### Added (2026-12-10, CachyOS, Schrift auf Orten)
- Korrekturlauf „Schrift entfernen oder ersetzen“: neuer Workflow `qwen.segment_clean.1` (SAM3-Textmaske + Qwen-Edit nur im Maskenbereich, experimentell), API `POST /api/qc/clean-text {path, segment?, text?, seed?}`, Abschnitt im Block „Qualitätsprüfung“ des Ergebnis-Dialogs (nur nach Bestätigung, neues ungeprüftes Bild, Original bleibt; offen, wenn die Textprüfung „unsicher“ meldet). Standard-Stichwörter „lettering, shop sign, text“, je bis 8 Treffer.
- Manifest-Feld `pick_output` (welches Ausgabebild das Ergebnis ist) statt fester Sonderregel für `qwen.segment_swap`. Testskript `scripts/segment_clean_test.py`. Tests ergänzt (368 grün).

### Added (2026-12-10, CachyOS, H3 Image ohne Referenz)
- Workflow `h3image.text_to_image` (MiniMax H3 Image ohne Referenzbild, experimentell) und Modell „MiniMax H3 Image“ in der Auswahl von Text zu Bild, Requisit und Ort (ohne LoRA-Slot). Test ergänzt.

### Fixed (2026-12-10, CachyOS, Stil-LoRA bei Requisiten)
- Requisit mit Stil-LoRA: Die Foto-Vorlage des Moduls überstimmte den Stil. Neues Modulfeld `style_prompt_template`, das bei einer aktiven LoRA vom Katalog-Typ `style` statt `prompt_template` gilt; Requisit hat eine Stil-Vorlage. Die Oberfläche zeigt unter „So wird dein Text ergänzt“ die jeweils gültige Vorlage. Test ergänzt.

### Fixed (2026-12-10, CachyOS, LoRA-Auswahl bei Stärke 0)
- LoRAs, die eine Workflow-Vorlage nur mit Stärke 0 enthält (z. B. HighDetail im Klein-9B-LoRA-Workflow), gelten nicht mehr als „fest“ und sind in der LoRA-Auswahl wählbar (`fixed_loras` liest die Vorlage als JSON). Tests ergänzt bzw. angepasst.

### Tested (2026-12-10, CachyOS, Modell- und LoRA-Wahl)
- Erster echter Lauf von „Text zu Bild“, Requisit und Ort mit allen vier Modellen, mit und ohne LoRA: 11 Aufträge ohne Fehler. Details in `docs/knowledge/modelltests.md`.

### Fixed (2026-12-09, Windows 11, verwaister Charakter-Entwurf)
- Wurde die Karte einer fixierten Figur in der Kartei gelöscht, zeigte die Seite Charakter weiter die Kachel „… (fixiert)“, die zu „Unbekannte Karte“ führte, und der Entwurf ließ sich nicht verwerfen. Entwürfe tragen jetzt `card_missing`; die Kachel heißt „(Karte gelöscht)“, öffnet den Entwurf und der lässt sich verwerfen. Test `test_orphan_draft_after_card_deleted`.

### Added (2026-12-09, Windows 11, Modell- und LoRA-Wahl, Text zu Bild)
- Requisit und Ort: Auswahl des Modells (FLUX.2 Klein 9B/4B, Krea 2 Turbo, NoobAI-XL) und bis zu drei LoRAs; angezeigt werden nur LoRAs der Basis des Modells (`lora_slot.base`). Ohne LoRA läuft wie bisher der normale Workflow, mit LoRA der jeweilige `*.lora_t2i`-Workflow (`ui/frontend/src/lib/t2i.js`).
- Neues Modul `t2i` („Text zu Bild“, Seite `text-zu-bild`): freier Text-zu-Bild-Generator mit derselben Modell- und LoRA-Wahl, ohne Prompt-Vorlage.
- `LoraPicker` nimmt einen eigenen Zustand (`target`) und kann die Manifest-Vorauswahl abschalten (`preselect`). Neuer Test `test_props_with_lora_and_t2i_module`.

### Added (2026-12-09, CachyOS, LTX Deblur als Studio-Workflow)
- Workflow `ltx.deblur.1` (`workflows/ltx/ltx_deblur_1.json`, Engine `ltx`): schärft einen unscharfen Studio-Clip mit der Deblur-LoRA. Neues Manifest-Feld `source_fit`: Größe und Länge kommen aus dem Quellclip (`ref_video.fit_clip`, `probe` liefert jetzt auch die Bildrate). Katalogeinträge (LoRA, manuelles Modell), Seite Video: Abschnitt „Unscharfen Clip schärfen“. 8 neue Tests (`tests/unit/test_deblur.py`), insgesamt 359.

### Added (2026-12-09, CachyOS, LTX Deblur)
- `scripts/ltx_deblur_test.py`: Testskript für die LTX-2.3-IC-LoRA Deblur (Clip → Clip, distilled int8). Ergebnis im Eintrag von `docs/knowledge/modelltests.md`; kein Studio-Workflow, kein Katalogeintrag.

### Removed (2026-12-09, CachyOS, bisherige Oberfläche)
- Die bisherige Oberfläche (alter `frontend/`-Code und `static/`) ist entfernt; `lib/` und das Symbol-Bauteil wurden in die neue übernommen, die jetzt `ui/frontend/` und `ui/static/` heißt. `/next/` und `/alt/` leiten auf `/` um. Details: `docs/FRONTEND_NEXT.md`.

### Changed (2026-12-09, CachyOS, neue Oberfläche wird Standard)
- Die neue Oberfläche wird unter `/` ausgeliefert, die bisherige als Rückfall unter `/alt/`; `/next/` leitet auf `/` um. Details: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Referenzen, Charakter, Requisit, Ort, Video, Einstellungen, System, Gesicht korrigieren)
- `frontend-next`: alle übrigen Seiten und der Dialog „Gesicht korrigieren“ nachgebaut; Checkliste der Parität vollständig. Neue Bausteine `Page`, `Switch`, `Progress`, `Pre`. Schreibaktionen sind nicht an echten Daten geprüft. Details und Prüfstand: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Ansichten Karte und Referenz)
- `frontend-next`: Kartenansicht (Bilder, Angaben, Bearbeiten, Upload, Dateiverwaltung, Papierkorb, Bildinfos) und Referenzansicht; `Stage` mit Bildleiste. Schreibaktionen sind nicht an echten Daten geprüft. Details: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Seite Kartei)
- `frontend-next`: Seite Kartei (Reiter, Suche, Gruppen, Kartenraster, Mehrfachauswahl, Neue Karte, Karten in den Papierkorb) und Baustein `TypedConfirm`. Kartenansicht öffnet vorerst die bisherige Oberfläche. Details und Prüfstand: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Seite Warteschlange)
- `frontend-next`: Seite Warteschlange (Pause, Verschieben, Markieren, Entfernen, Verlauf). Details und Prüfstand: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Vergleichsansicht)
- `frontend-next`: Vergleichsansicht (`result/CompareView.svelte`) nebeneinander und übereinander, Freigeben/Ablehnen nur per Klick; Galerie und „Mit Original vergleichen“ öffnen sie in der neuen Oberfläche. Details und Prüfstand: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Seite Galerie)
- `frontend-next`: Seite Galerie (Raster, Filter, Mehrfachauswahl, Export- und Bereitstellungs-Dialog, Papierkorb); Vergleichen verweist vorerst auf die bisherige Oberfläche. Details und Prüfstand: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Ansicht Ergebnis)
- `frontend-next`: Detailansicht Ergebnis (Prüfen, Freigeben/Ablehnen nur per Klick, Notiz, Gesichtsmetrik und -vergleich, Qualitätsprüfung, Referenz ablegen, Papierkorb) mit Vollbild-Bühne, Blättern und Tastenhilfe; neue Bausteine `Viewer`, `Stage`, `ShortcutHelp`, `Facts`, `Section`, `Mark`, `Dialog` mit `full`. Gesichtskorrektur-Dialog und Vergleichsansicht fehlen noch (Link zur bisherigen Oberfläche). Details und Prüfstand: `docs/FRONTEND_NEXT.md`.

### Added (2026-12-09, CachyOS, neue Oberfläche: Seite Erzeugen)
- `frontend-next`: Seite Erzeugen (alle Funktionen der bisherigen Seite), neue Formular-Bausteine (`ui/Field`, `Input`, `Select`, `Textarea`, `Checkbox`, `Segmented`, `Note`, `Dialog`), `generate/` (Referenzauswahl, Szene-Werkzeuge, LoRAs, Größe, Auftragsanzeige) und ein Ersatzdialog für noch nicht gebaute Detailansichten. Abweichungen und Prüfstand in `docs/FRONTEND_NEXT.md`. Neu gebaut in `ui/static-next/`.

### Added (2026-12-09, CachyOS, neue Oberfläche im Aufbau)
- `ui/frontend-next/` (Svelte 5, Vite 8, Tailwind 4) neben der bisherigen Oberfläche; Build in `ui/static-next/`, Auslieferung unter `/next/` (`ui/app.py`: zusätzlicher Mount, nur wenn der Ordner existiert; `index.html` ohne Cache). Die bisherige Oberfläche unter `/` ist unverändert. Fundament: Design-Tokens, Bausteine, Seitenleiste, Befehlspalette (Strg+K), Startseite neu; übrige Seiten verweisen auf die bisherige Oberfläche. Logik (`lib/`) wird aus dem alten Frontend mitbenutzt. Neuer Test in `tests/unit/test_ui.py` (51 ok). Details und Paritäts-Checkliste: `docs/FRONTEND_NEXT.md`. Neue Entwicklungsabhängigkeiten nur im neuen Ordner: `tailwindcss` und `@tailwindcss/vite` 4.3.5.

### Added (2026-12-09, CachyOS, Workflow-Schwächen)
- Vorschau-Hinweis bei Qwen/Qwen 2.1: zwei Personenbilder aus demselben Ordner (also dieselbe Person) → Warnung, dass die Person oft doppelt erscheint (bekannt aus `qwen21.edit_lora.2`); Test in `tests/unit/test_ui.py`, 347 ok. Der Close-up-Prompt von `h3.charsheet_closeups.2` wurde nicht geändert (siehe PROJECT_STATUS), Text auf Requisiten bleibt offen.

### Added (2026-12-09, CachyOS, QC Text mit Bildmodell)
- QC „Text“ optional über ein lokales Vision-Modell (Ollama, `qwen3-vl:4b`): Einstellung `qc_vision_model` (Einstellungen → Sprache und Erkennung), Bilder nur an Loopback, Modell wird nach jeder Prüfung entladen, Rückfall auf Tesseract. API `/api/llm/status` liefert `qc_vision_model`, `vision_models`, `vision_reachable`. 3 neue Tests (Scheinserver), 351 ok; Messwerte in `docs/knowledge/modelltests.md`.

### Changed (2026-12-09, CachyOS, Bildmodell geladen lassen)
- Das Bildmodell der Textprüfung bleibt 10 Minuten geladen (`keep_alive`), Folgeprüfungen 2–4 s statt 5–31 s; beim Start eines Auftrags (`run_job`) wird es automatisch entladen (`unload_vision`, nur Loopback). Test mit Scheinserver, 352 ok; real mit `ollama ps` geprüft.

### Changed (2026-12-09, CachyOS, QC Text)
- QC-Prüfung „Text“: zweiter Durchgang mit 3×3 vergrößerten Kacheln, wenn das Ganzbild nichts findet. Gemessen an Requisiten-/Orte-Testbildern und 30 echten Bildern; Einzelbuchstaben und verzerrte Schilderschrift bleiben unerkannt (Lockerung ergab Fehlalarme), Details in `docs/QC_ERWEITERT.md`.

### Tested (2026-12-09, CachyOS, Orte-Vorlage)
- Orte-Vorlage mit drei Prompt-Varianten (18 Bilder): „no text“ ohne Einfluss, „blank and unprinted“ erzeugt weiße Platzhalter; Vorlage unverändert (`docs/knowledge/modelltests.md`).

### Changed (2026-12-09, CachyOS, Requisiten)
- Requisiten-Vorlage: „no text“ ersetzt durch „minimalist plain design with smooth unprinted blank surfaces“ (die Verneinung erzeugte Buchstaben: 5 von 8 Bildern, neu 0 von 8). Test in `tests/unit/test_qc_checks.py`.

### Tested (2026-12-09, CachyOS, Close-ups)
- `h3.charsheet_closeups.2` mit dem Editor-Prompt (Jessy, 3072x768): vollständige Köpfe, Windows-Befund „bis zur Nase“ nicht reproduzierbar; Eintrag in `docs/knowledge/modelltests.md`.

### Tested (2026-12-09, CachyOS)
- `h3.style_transfer.1` mit Anime-Vorlage (73 Bilder, ca. 70 s): Stil deutlich übernommen, Haarmerkmale der Vorlage gehen über; Eintrag in `docs/knowledge/modelltests.md`.

### Added (2026-12-09, CachyOS, QC-Lücken)
- QC: neue Prüfungen „Kompression“ (JPEG-Blockraster, kalibriert an 60 Bildern und künstlichen JPEG-Stufen) und „Text“ (Tesseract, Hinweis auf mögliche Textreste, ohne Tesseract „nicht geprüft“) in `qc/checks.py`; 4 neue Tests, 346 ok. Rauschen und Anatomiefehler bewusst nicht umgesetzt, Begründung und Messwerte in `docs/QC_ERWEITERT.md`.

### Added (2026-12-09, CachyOS, H3 Stil-Clip)
- Workflow `h3.style_transfer.1` (Engine `h3image`, `workflows/h3/h3_style_transfer_1.json`, Generator `h3_style_video()` in `scripts/make_test_workflows.py`): ein Stilbild + Inhalt -> Clip im Stil des Bildes, H3 Ref2VA mit Turbo-LoRA v0.1 und Style-Transfer-LoRA (Stärke 1,0, 8 Schritte), Trigger fest im Prompt. Katalogeinträge: Modellkatalog (`Ashmotv/H3-Style-Transfer-LoRA`, Größe und SHA-256 gegen Hugging Face geprüft), LoRA-Katalog (nicht frei wählbar). Neuer Abschnitt „Stil-Clip“ auf der Seite Video (genau ein Stilbild, 3 s oder 5 s, quer oder hoch, 672 x 384). Test `tests/unit/test_h3_style.py` (6), 342 Tests ok; echter Lauf über die Oberfläche (3 s und 5 s, 95-99 s). Details: `docs/knowledge/modelltests.md`.

### Fixed (2026-12-09, CachyOS, Produktionsprojekte)
- `production.build_plan`: Bei flachen Ergebnisordnern (`<Projekt>/<Name>.png`) war der Elternordner zugleich „Datum“, der Ordnername stand doppelt im Dateinamen. Jetzt entfaellt das Datum, wenn es dem Projekt entspricht (auch in `source.date` und in der Szenendatei). Datierte Ordner (`<Projekt>/<Datum>/<Name>.png`) bleiben unveraendert benannt. Neuer Test `test_flat_folder_has_no_doubled_name` (336 Tests ok).

### Changed (2026-12-09, CachyOS, Kopier-Dialog)
- `ProductionDialog.svelte`: Im Dialog „In Produktionsprojekt bereitstellen“ ist kein Zielprojekt mehr vorausgewaehlt („Bitte Projekt waehlen …“); „Vorschau anzeigen“ bleibt gesperrt, bis der Benutzer eines waehlt. Vorher stand das erste verbundene Projekt (das echte) vorn. Frontend neu gebaut.

### Fixed (2026-12-09, CachyOS, Konsole)
- `Console.svelte`: `scrolled()` prueft jetzt, ob das Element noch existiert. Beim Verlassen der Seite System warf ein spaetes Scroll-Ereignis `Cannot read properties of null (reading 'scrollHeight')` in die Konsole (ohne sichtbare Folge). Frontend neu gebaut (`ui/static`).

### Tested (2026-12-09, CachyOS, Oberflaechen-Luecken)
- Seite Erzeugen bei 375 px ohne Fehler; Kopie eines Videoclips in ein Produktionsprojekt im Browser geprueft (Hash identisch); Hochskalieren (SeedVR2) im Charakter-Editor mit echtem ComfyUI geprueft (1792x2400 -> 3584x4800, 30 s). Details: `PROJECT_STATUS.md`.

### Added (2026-12-08, Windows 11, Modell-Download mit Hugging-Face-Token, Kopieren aus anderer ComfyUI)
- Einstellungen → Modelle: Feld für den **Hugging-Face-Token** (`hf_token.py`, lokal in `config/hf_token.local.json`, nicht versioniert; auch `HF_TOKEN` aus der Umgebung). Er wird nur an huggingface.co gesendet und bei Weiterleitungen auf CDN-Server entfernt, nie angezeigt oder geloggt. Verständliche Meldungen bei 401/403/404/429.
- **Eigene Hugging-Face-Adresse laden** (`POST /api/models/download` mit `url` + `folder`): nur Datei-Links von huggingface.co, nur `.safetensors`/`.gguf`/`.sft`, feste Zielordner, ohne Prüfsumme, nach Rückfrage, nie überschreibend. Speicherplatz wird jetzt auch anhand der Server-Größe geprüft.
- **Modelle aus anderer ComfyUI kopieren** (`model_copy.py`, `/api/models/copy[/scan|/cancel]`, CLI `copy-models`): echte Kopie, Quelle nur gelesen, vorhandene Dateien (auch über `extra_model_paths.yaml`) werden nie überschrieben, Kopie über `.part` mit SHA-256-Vergleich gegen das Original, Platzprüfung, Fortschritt, Abbruch. Tests `tests/unit/test_model_copy.py` (19).

### Added (2026-12-07, CachyOS, Bilder aus Charakterkarte für Ingredients)
- `ingredients_sheet.suggest_parts/suggest_export`, API `POST /api/character/ingredients-suggest` und Knopf „Bilder aus Karte vorschlagen“ auf der Seite Video: zwei Nahaufnahmen + Oberkörper aus dem freigegebenen Referenzpaket einer Karte als neue Dateien in `Export_Ingredients[_n]` (Originale unverändert, `card.json` mitkopiert, keine Freigabe). Tests `tests/unit/test_ingredients_suggest.py`.

### Changed (2026-12-07, CachyOS, Doku)
- `docs/IDEEN_SAMMLUNG.md`: Statusmarken (SDXL, Illustrious-LoRAs, Video-LoRAs); `docs/LTX_INGREDIENTS.md` und `docs/knowledge/modelltests.md`: Seed-Tests (5 Seeds je Konfiguration), 97 Bilder, Hintergrund, Nachbearbeitung.

### Added (2026-12-07, CachyOS, LTX Ingredients im Studio)
- Workflows `ltx.ingredients.2`, `.3`, `.4` (Engine `ltx`): Das Studio baut aus 2 bis 4 Bildern einen Referenzbogen im Seitenverhältnis des Clips (`ingredients_sheet.py`, Original unverändert, Bogen mit dem Ergebnis in `_sheets/` aufbewahrt) und erzeugt daraus einen Clip mit LTX-2.3 IC-LoRA Ingredients. Neuer Abschnitt „Clip aus Referenzbogen“ auf der Seite Video, Modellkatalog-Eintrag der gesperrten LoRA (`manual`), Tests `tests/unit/test_ingredients.py` (13), Doku `docs/LTX_INGREDIENTS.md`. 312 Tests ok, echter Lauf über die Studio-API (85 s).

### Added (2026-12-07, CachyOS, LTX Ingredients)
- `scripts/ltx_ingredients_test.py` (Referenzbogen → Clip mit LTX-2.3 IC-LoRA Ingredients, direkt an ComfyUI), Katalogeintrag `ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors` (nicht frei wählbar). Test: funktioniert; mit großen Gesichtern auf dem Bogen deutlich bessere Gesichtstreue (Median 0,59–0,73 statt 0,22–0,26), siehe `docs/knowledge/modelltests.md`.

### Changed (2026-12-07, CachyOS, Custom Node ComfyUI-LTXVideo, mit Freigabe)
- Custom Node `ComfyUI-LTXVideo` (Lightricks, Version 1.1.1, Commit ced6bad) nach `~/no0bz-reference-studio-comfyui/ComfyUI/custom_nodes/` geklont; in der ComfyUI-venv zusätzlich `colour-science` 0.4.7, `diffusers` 0.43.0, `ninja` 1.11.1.4, `OpenImageIO` 3.2.3.0 (Torch 2.14.0+cu130 unverändert, vorher mit `pip --dry-run` geprüft). ComfyUI startet damit ohne Importfehler; die Knoten `LTXAddVideoICLoRAGuide`, `LTXICLoRALoaderModelOnly`, `GemmaAPITextEncode` sind vorhanden (66 LTX-Knoten). Wartet auf die Datei LTX-2.3 IC-LoRA Ingredients (Hugging-Face-Zustimmung des Benutzers).

### Added (2026-12-07, CachyOS, SDXL-LoRA-Slot)
- Workflow `sdxl.noobai.t2i.1` hat einen LoRA-Slot (Basis `sdxl_illustrious`, bis 3 LoRAs, nur Modell-Anteil); neue Katalog-Basis, Eintrag `illustrious_cartoon_style_beta.safetensors` (Civitai 1745229, Hash geprüft), `scripts/sdxl_lora_test.py`. Tests: Cartoon Styles mäßig, Flat Color v2 gut, Add Micro Details v7 gut mit Einschränkung (je ein Katalogeintrag), siehe `docs/knowledge/modelltests.md`.

### Added (2026-12-06, CachyOS, Video-LoRA-Tests)
- `scripts/h3_turbo_compare.py` (Turbo v0.1 gegen v1.1) und `scripts/h3_style_test.py` (H3 Style Transfer); Testergebnisse in `docs/knowledge/modelltests.md`. Geladen (Freigabe, Hash geprüft): `minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16`, `h3_style_transfer_DS_step1080` (nur in `models/loras`, nicht im Katalog).

### Added (2026-12-06, CachyOS, Video-LoRA-Recherche)
- `docs/VIDEO_LORA_KANDIDATEN.md`: Recherche zu LTX-2.3-IC-LoRAs, MiniMax-H3-Video-LoRAs und Wan 2.2 (Größe, Lizenzfeld, Nodes, Machbarkeit, Inhaltsregeln) mit Empfehlung für höchstens drei spätere Tests; nur gelesen, nichts geladen oder getestet. Verweis in `docs/IDEEN_SAMMLUNG.md`.

### Added (2026-12-06, CachyOS, SDXL-Engine)
- Engine `sdxl` mit Workflow `sdxl.noobai.t2i.1` (NoobAI-XL v1.1, 7,1 GB, mit Freigabe geladen, Hash geprüft), Katalogeintrag, `scripts/sdxl_test.py`; getestet (10 s je Bild), siehe `docs/knowledge/modelltests.md`.

### Added (2026-12-06, CachyOS, Ideen-Sammlung: Protokoll und Pose-Transfer)
- Protokoll `meta["prompt_assist"]` (Anbieter, Übersetzer, Ollama-Modell, Regelversion, Originaltext) für übernommene Vorschläge des Prompt-Helfers; der Server vermerkt es nur, wenn der Text unverändert im Szenenfeld steht (`prompt_assistant.protocol_note`, Test).
- Workflow `h3image.pose_transfer.1` mit LoRA `minimax-h3-image_pose-transfer_v2` (298 MB, Apache-2.0, mit Freigabe geladen), Katalogeinträge, `scripts/pose_transfer_test.py`; Testergebnis in `docs/knowledge/modelltests.md` (Stehposen gut, sitzende nicht).

### Added (2026-12-06, CachyOS, Produktionsintegration Phase 5)
- `production.py`: Produktionsprojekte registrieren (`config/production_projects.json`), verbinden (nur `reference_studio/`), Trockenlauf und Kopieren freigegebener Bilder mit SHA-256, Konfliktregel (nie ueberschreiben, Zaehler im Namen), `manifest.json`, Begleitdaten ohne lokale Pfade, Referenzen (Fotos realer Personen nur mit Haken), Szenenbeschreibung, Archiv-ZIP mit Liste; API `/api/production/*`; `production`-Vermerk in `.review.json` und Ergebnisliste; Oberflaeche: Einstellungen/Produktion, Dialog "Bereitstellen" mit Vorschau, Etikett "in Produktion", Warnung bei spaeter abgelehnten Bildern, Block im Ergebnis-Dialog; 20 neue Tests (298 gesamt). Doku `docs/PRODUKTION.md`.

### Added (2026-12-06, CachyOS, QC abgerundet)
- QC: Pruefung "Komposition" (Gesicht am Bildrand abgeschnitten, braucht InsightFace, sonst "nicht beurteilt"), Hinweistexte mit Umlauten und deutschem Dezimalkomma, Schaerfe-Schwellen an kuenstlich verschlechterten Bildern bestaetigt (`docs/QC_ERWEITERT.md`), Oberflaeche bei Abweichung, 375 px, hell und Korrekturdialog bei 375 px geprueft; 278 Tests. Frisur bewusst nicht umgesetzt.

### Added (2026-12-06, CachyOS, QC ueber das Gesicht hinaus)
- `qc/checks.py`: Ausgabeformat, Schaerfe, Belichtung, Referenzvergleich Ort (CLIP, Urteil), Objekt/Kleidung (CLIP, nur Wert), Licht/Stil (Farbwerte, grob) mit Korrekturvorschlaegen als Text; `Classifier.embed()` fuer Bildvektoren; CLI `qc-check`, API `POST /api/qc/check` (Ergebnis in `.review.json` unter `qc_check`, Status unveraendert); 8 neue Tests (273 gesamt); Doku `docs/QC_ERWEITERT.md`. Oberflaeche: Block "Qualitaetspruefung" im Ergebnis-Dialog (`QcCheck.svelte`, `ui/static` neu gebaut). Korrekturlauf nach Bestaetigung: `POST /api/qc/fix` (Segment-Swap, neues ungeprueftes Bild, Original unveraendert), 4 neue API-Tests; mit echtem ComfyUI getestet (Buch durch Tasse, 74 s).

### Added (2026-12-06, CachyOS, Testmatrix core-v2)
- `workflows/testmatrix_v2.json`: zusaetzliche Szene "Kopf gedreht", Gesichtsmetrik gegen das Maximum ueber alle drei Jessy-Referenzen (`testmatrix.score_faces`, Felder `sim_by_ref`/`sim_ref`); `scripts/testmatrix.py rescore [--from ALT]` bewertet vorhandene Bilder ohne ComfyUI neu, Standard-Konfiguration ist jetzt v2. 265 Tests.

### Added (2026-12-06, CachyOS, Testmatrix)
- Standardisierte Testmatrix: `workflows/testmatrix.json` (Version `core-v1`: 4 Workflows x 3 Szenen x 4 Seeds, feste Jessy-Referenzen), Logik `src/no0bz_production_studio/testmatrix.py`, Skript `scripts/testmatrix.py` (`run` fortsetzbar, `report` mit Markdown-Tabellen und Kontaktboegen, nichts wird ueberschrieben). `tests/unit/test_testmatrix.py` (263 Tests). Ergebnisse und Wiederholung: `docs/knowledge/testmatrix.md`.

### Added (2026-12-06, CachyOS, Anzeige Umgebung und Modelle)
- Ergebnis-Dialog: neuer Block „Technik“ (eingeklappt) mit ComfyUI-/PyTorch-/Python-Version, benutzten Custom Nodes (Kurz-Commit) und Modellen mit Groesse und SHA-256 (gekuerzt, voller Hash als Tooltip, Herkunft „Katalog, Groesse passt“ / „berechnet“); bei aelteren Bildern ein Hinweis, dass keine Angaben gespeichert wurden. Frontend neu gebaut.

### Added (2026-12-06, CachyOS, Modell-Hashes im Protokoll)
- Protokoll `meta["model_files"]` (`model_info.py`): je Modelldatei des Workflows Groesse auf der Platte, SHA-256 und `hash_source`. Passt die Groesse zum Katalogeintrag, gilt dessen Hash (`catalog+size`, kein Hashen vor dem Auftrag); sonst wird bis 3 GB gehasht (`computed`, Zwischenspeicher `.cache/model_hashes.json` nach Pfad/Groesse/Zeit), groessere Dateien ohne passenden Katalog-Hash bleiben ohne Hash mit Hinweis. `meta["models"]` (Namensliste) bleibt unveraendert. `tests/unit/test_model_info.py` (256 Tests).

### Added (2026-12-06, CachyOS, Protokoll-Umgebung)
- Protokoll `meta["environment"]` (`comfy_env.py`): ComfyUI-Version, PyTorch, Python und die vom Workflow benutzten Custom Nodes mit vollem Git-Commit (aus `.git` gelesen, ohne `git`-Aufruf); eingebaute Nodes gehoeren zur ComfyUI-Version. Fehlt ein Wert, steht `null` statt einer Annahme; ein Fehler dabei bricht nie einen Auftrag ab. `Engine(..., comfy_dir=)` wird von Oberflaeche und CLI gesetzt. `tests/unit/test_comfy_env.py` (251 Tests).

### Changed (2026-12-06, CachyOS, Klein Base)
- `flux2_9b_base.pose_ref.2`: Standardwert `STEPS` von 28 auf 14 (Test: kein sichtbarer Qualitaetsunterschied, ca. 190 s statt 372 s je Bild); Test und `docs/architecture.md` angepasst.

### Fixed (2026-12-06, CachyOS, 375-px-Test)
- LoRA-Liste auf der Seite Erzeugen verbreiterte die Seite bei 375 px auf 467 px (lange Dateinamen und Notizen); jetzt Umbruch in `LoraPicker.svelte`, Frontend neu gebaut.

### Added (2026-12-06, CachyOS, Verkettung Foto -> Pose-Map -> Pose-Workflow)
- Pose-Quelle: Bei Workflows mit `needs: pose_map` waehlt man auf Erzeugen ein normales Foto; das Studio erzeugt die Pose-Map automatisch (`Engine.extract_pose`, `pose.extract.1`), speichert sie als Zwischenergebnis und nutzt sie als Bild 1. Protokoll `meta["pose_chain"]`; leere Pose-Map -> klare Fehlermeldung. API `pose_source`, `needs`, `pose_map` im Auftrag; Oberflaeche: Block Pose-Quelle, Zwischenbild im Auftrag. 4 neue Tests (247 ok).

### Fixed (2026-12-06, CachyOS)
- `ComfyProcess.venv_python` bevorzugt `venv-cu130-t214` wie `start_comfyui.sh`; vorher fehlte nach dem Start ueber die Oberflaeche der Pose-Node (matplotlib fehlte in `venv`).

### Changed (2026-12-06, CachyOS, Pose-Map-Pruefung)
- Pose-Workflows lehnen eine leere Pose-Map (Foto ohne Person, praktisch schwarz) mit klarer Fehlermeldung ab (`engine.pose_map_is_empty`); die Vorschau warnt vorher. Hinweistext nennt `pose.extract.1`. Test in `test_pose.py` (243 Tests).

### Added (2026-12-06, CachyOS, Pose-Map und Klein-Base)
- Workflow `pose.extract.1` (Engine `pose`, DWPose-TorchScript, nur Koerper) und `flux2_9b_base.pose_ref.2` (Klein-Base-9B Q8, 28 Schritte, CFG 4); Katalogeintraege fuer `flux-2-klein-base-9b-Q8_0.gguf`, `yolox_l.torchscript.pt`, `dw-ll_ucoco_384_bs5.torchscript.pt`; `scripts/pose_base_test.py`; `tests/unit/test_pose.py` (242 Tests).
- Modellkatalog: Ordner `(Custom Node) <Pfad>` wird fuer Pruefung und Zielordner unter `custom_nodes/` aufgeloest.
- Installiert (mit Freigabe): Custom Node `comfyui_controlnet_aux` (c2655d2), Klein-Base-9B Q8_0, DWPose-Modelle; Pose-LoRA-Eintrag aktualisiert (getestet mit echten Pose-Maps, distilled als Standard empfohlen).

### Added (2026-12-06, CachyOS, LoRA-Verwaltung)
- `workflows/lora_catalog.json` (32 LoRAs des Studio-Ordners mit Basis, Trigger, Staerke, Lizenz, SHA-256, Teststatus; neu: `dx8152_flux2_klein9b_consistency_v2`, `refcontrol_klein9b_pose_v2`, `qie2511_anylight`) und Loader `loras.py` (`LoraCatalog`, Auswahlpruefung, Header-/Hash-Abgleich); `scripts/lora_catalog_tool.py` (`check`, `hash`).
- Protokoll `meta["loras"]` (file, sha256, strength, trigger, base, license, order, source) und `lora_catalog_version`; `cards.py` liest die Liste (aeltere Protokolle bleiben lesbar).
- LoRA-Slot (`lora_slot` im Manifest, Kette `LoraLoaderModelOnly`, hoechstens 3) fuer `flux2_9b.lora_t2i.0`, `krea2.lora_t2i.0`, `flux2_9b.multiref.1`; Preflight (Datei in ComfyUI, Basis, Teststatus, Lizenz/Inhalt, Konflikte); API `GET /api/loras`, `loras`/`commercial` in `/api/generate` und `/api/preview`.
- Oberflaeche: Block "LoRAs" auf Erzeugen (Ein/Aus, Staerke, Trigger-Knopf, Lizenz-/Konfliktanzeige).
- Workflow `flux2_9b.pose_ref.2` (Modus `pose`, experimentell, ungetestet) mit Katalogeintrag und `models_catalog.json`; `scripts/lora_pilot_test.py`.
### Changed (2026-12-06, CachyOS)
- Migration: `flux2.lora_t2i.0`, `flux2_9b.lora_t2i.0`, `krea2.lora_t2i.0`, `qwen21.edit_lora.1/.2` nutzen den LoRA-Slot statt `LORA`/`STRENGTH` (Manifest `slot.default`/`required`, Version 1.1.0); Testmodus bietet sie nicht mehr an; `scripts/outfit_tests.py` angepasst. 239 Tests ok.

### Added (Tests)
- 32 neue Tests (236 gesamt); Pilot und Pose-Test in `docs/knowledge/modelltests.md`.

### Added (2026-12-06, CachyOS)
- `scripts/lora_consistency_test.py`; LoRAs `dx8152_flux2_klein9b_consistency_v2`, `refcontrol_klein9b_pose_v2`, `qie2511_anylight` (mit Freigabe geladen, nur Konsistenz getestet).
- `scripts/lora_inventory.py` (nur lesend), `docs/LORA_INVENTAR.md`, `docs/LORA_INTEGRATION.md` (Entwurf), `docs/LORA_KANDIDATEN.md` (Recherche, keine Downloads).

### Tested (2026-12-06, CachyOS)
- Oberflaeche mit 3 Referenzen (qwen.multiref.3): Auswahl, Rollen, Prompt-Vorschau, Lauf ok.
- Engine-Durchlauf: 10 Workflows (Qwen, Klein 4B/9B, H3, Krea 2, Qwen 2.1) mit Referenz, alle fehlerfrei.
- Oberflaeche mit echtem ComfyUI: Start/Stopp, Erzeugung mit Live-Vorschau, Abbrechen (siehe `docs/knowledge/modelltests.md`).

### Fixed (2026-12-06, CachyOS)
- `/api/restart` lehnt den Neustart ab, solange ein Modell-Download laeuft (sonst bleibt eine halbe Datei zurueck); Test ergaenzt, 204 Tests ok.

### Fixed (2026-12-02, Windows 11)
- `scripts/windows/start.ps1` zeigt bei fehlenden Paketen wieder den Hinweis statt mit `NativeCommandError` abzubrechen.
- `setup.ps1` nennt die vorhandenen Requirements-Dateien; Meldung bei nicht erreichbarem ComfyUI verweist nicht mehr nur auf ein Linux-Skript.
- Unit-Tests laufen unter Windows (venv-Pfad, Pfadschreibweise, POSIX-Rechte): 203 Tests ok, 1 uebersprungen.
- Modelle in Unterordnern (`LTX2.3/...`, `krea2/...`) werden unter Windows erkannt und mit der Schreibweise des Servers an ComfyUI gesendet (vorher 28 Workflows als fehlend gemeldet).

### Added (2026-12-02, Windows 11)
- Studio-ComfyUI (mit Freigabe): `comfyui-krea2edit`, `comfyui-frame-interpolation` mit `rife49.pth`, `comfyui_nvidia_rtx_nodes`, `nvidia-vfx`, `opencv-contrib-python`.
- Projekt-venv: Pakete aus `requirements-classify.txt` und `requirements-qc.txt`; Modelle fuer Bilderkennung, Uebersetzer und Gesichtsmetrik.

### Changed (2026-12-02, CachyOS, Website)
- brunzel.info: theoretische Bild- und Videokosten des Studios je Modell mit fal.ai-Preisen und Gesamtkosten veroeffentlicht (Website-Commits 55ce650, a29a973: Build unter Python 3.11 repariert).

### Fixed (2026-11-30, CachyOS)
- Ungueltige `config/local.toml` (z. B. `allowed_hosts` mit Adressen ohne Anfuehrungszeichen) bricht den Start nicht mehr mit Python-Traceback ab, sondern mit verstaendlicher deutscher Meldung und Beispiel.

### Changed (2026-12-01, CachyOS, Kinder-/Jugend-Karten: alle Editor-Schritte)
- **Kinder-/Jugend-Karten koennen jetzt alles, was Erwachsene im Editor koennen** (ausser Koerper-Regler, Make-up, Tattoos): Ausdruecke, Hochskalieren, Ref2Video-Clips (Prompt je Stil, Handlung streng geprueft), "Mehr davon" (kindgerechte Anweisung), Gesichts-Korrektur (Bild und Clip, nur Foto-Stil, nur Ergebnisse aus dem Jugend-Bereich, ohne Zusatzanweisung), Export. Elf Workflows `youth_safe` + neu `youth_only` (nur mit Modul `character_youth`, `ensure_allowed`). Alles live mit echten Bildern geprueft (`docs/knowledge/modelltests.md`). 186 Tests.
- **Gesichts-Korrektur (Einzelbild) optimiert**: Referenz nur noch ein Portraet (einzelnes, grosses Gesicht) oder das Gesichts-Close-up des Editors statt Ganzkoerperfoto/Bogen/Reihe (lieferte verzerrte Gesichter); Warnung, wenn im Ergebnis kein Gesicht mehr erkannt wird; klare Meldung bei Illustrationen.

### Added (2026-12-01, CachyOS, Gesichts-Korrektur fuer Clips)
- **Gesichts-Korrektur fuer Clips**: Bilder des Clips einzeln nach einem Portraet korrigieren (Klein 9B, wie die Einzelbild-Korrektur) und neu zusammensetzen, Knopf im Clip-Bereich des Editors, `/api/clips/face-fix`, `clip_face_fix.py`, Testskripte `scripts/clip_face_fix_test.py`. Aehnlichkeit 0,49 -> 0,91, kein Flackern, ca. 31 s je Bild; gesperrt fuer Kinder-/Jugend-Karten; braucht ffmpeg. 182 Tests; echter Lauf ueber das Studio.

### Added (2026-12-01, CachyOS, Civitai-Workflow H3 Ref2VA + LTX-Upscaler)
- **`h3.ref2video_hd.2` bis `.5`**: Ref2Video mit Ton und HD-Hochskalierung nach dem Civitai-Workflow von LatentHeart (v0.1 Beta): H3 Ref2VA mit neuem Turbo-LoRA `ema_ckpt850` (4 Schritte, Ton aus dem Audio-VAE), danach LTX-2.3-Distilled (latent x2, 3 Schritte, Ton unveraendert). 640x352 → 1280x704, 6 Referenzen/Ton/LTX auf 8 GB geprueft. Befund und Modellliste: `docs/H3_CIVITAI_WORKFLOW.md`. Test `tests/unit/test_h3_hd.py`.
- `scripts/r2v_test.py`: `--lora`, `--sound`, `--prompt-file`; neu `scripts/ltx_refine_test.py` (LTX-Upscaler auf fertigem Clip). Modellkatalog um 8 Dateien erweitert.
- Studio-ComfyUI: `latent_upscale_models` der bestehenden Installation lesend in `extra_model_paths.yaml` eingebunden (Neustart mit Freigabe). Zusaetzlich `h3.ref2video_full.2` bis `.5` (plus RIFE x2 und NVIDIA RTX VSR x2: 2560x1408, 48 fps; 209 s); Custom Nodes `comfyui-frame-interpolation`, `comfyui_nvidia_rtx_nodes` (+ `nvidia-vfx`) im Studio-ComfyUI installiert, `scripts/video_post_test.py`. VSR laeuft unter Linux. Neue Umgebung `venv-cu130-t214` (Torch 2.14+cu130), `start_comfyui.sh` bevorzugt sie und startet mit `--lowvram`: 10-s-Clips (243 Bilder) mit Ton, LTX-Upscaler, RIFE und VSR laufen auf 8 GB (volle Kette 480 s). Noch offen: Audio-/Video-Referenzen im Studio.

### Changed (2026-12-02, CachyOS, Jugendliche in Videos, Seed)
- **Kinder/Jugendliche in Videos erlaubt, solange kein NSFW** (Entscheidung des Benutzers): die `_a`-Workflows (`h3.ref2video_base_a/hd_a/full_a`) sind `youth_safe`; Sperren fuer Erwachsenen-Inhalt, Bade-/Unterwaesche-Begriffe und Fotos realer Kinder bleiben. Tests ergaenzt. Seite Video: Seed-Feld (bei Punktrastern anderen Seed nehmen).

### Added (2026-12-02, CachyOS, Outfit-Tests)
- `scripts/outfit_tests.py`, `scripts/outfit_video_job.py`: andere Kleidung aus erstellten Outfit-Referenzen, Bild (Qwen 2.1 + Outfit-Swap-LoRA am besten: Gesicht 0,97, Schuhe/Details) und Video (Outfit direkt als Referenz oder getauschter Look): beides funktioniert. Neue Kartei-Eintraege: vier Outfits (Kategorie Requisit, Gruppe Outfit), drei Looks in den Personenkarten (Gruppen "Look ...").

### Added (2026-12-02, CachyOS, Bildtests)
- `scripts/image_tests.py`: Bildtests unbeaufsichtigt (4 neue Orte, 4 Requisiten, Mehrpersonen-Szenen Qwen/Flux 9B/H3 mit Gesichts-QC, Charakterboegen fuer fuenf Figuren). Ergebnis: H3 Image und Flux 9B fuer Mehrpersonen-Szenen, Qwen vermischt Personen; Gesichtsmass allein taeuscht bei Zusatzpersonen.

### Added (2026-12-02, CachyOS, Clip nachbearbeiten statt "Voll")
- **Nachbearbeitung als eigener Auftrag**: Workflow `video.post_full.1` (RIFE x2 = 48 Bilder/s + NVIDIA RTX VSR x2, Ton bleibt) auf einem fertigen Studio-Clip (`source_video` in Engine, `source` in `/api/generate`), Modelle werden vorher entladen (`free_before`). Grund: "Voll" als Teil des Erzeug-Workflows scheiterte bei 7 Referenzen + Video selbst bei 5 s am Arbeitsspeicher (RAM-Schutz bzw. Rechner hing); die `h3.ref2video_full*`-Workflows sind als veraltet markiert. Seite Video: Abschnitt "Clip nachbearbeiten", Ablauf nur noch Basis oder HD. Gemessen: 12-s-HD-Clip (1280x704, 289 Bilder) in 51 s auf 2560x1408, 577 Bilder, 48 fps; ueber die Oberflaeche ein Basis-Clip in 21 s.
- Obergrenzen bestaetigt: HD 12 s mit 7 Referenzen + Video laeuft (560 s, sauber); HD 15 s scheitert im LTX-Sampler (VRAM); Basis 15 s laeuft.

### Changed (2026-12-02, CachyOS, Turbo-LoRA v0.1 gegen Punktraster)
- Die H3-Video-Workflows (`h3.ref2video_base_a/hd_a/full_a/hd/full`) nutzen jetzt das Turbo-LoRA v0.1 (Comfy-Org) statt `ema_ckpt850` (Civitai): Optimierungsreihe (`scripts/h3_optimize.py`, `scripts/dotscore.py`): Punktraster bei Standard in 3 von 4 Seeds, mit v0.1 in 0 von 4 (und 6 Schritten ebenfalls sauber, +45 % Zeit). Qualitaet unveraendert; Reihe 2: 14 von 14 Seeds sauber, 15 s und 12 s (Basis) laufen. Zusaetzlich `scripts/nsfw_tests.py` (Schutzregeln 10/10) und Bildtest Alter 17.

### Added (2026-12-02, CachyOS, Park-Video mit fuenf Personen)
- Video "5 Personen tanzen im Central Park" mit Jugendlichem (nach der neuen Regel), Boombox, Tanzvideo und Musik: sauberer Clip mit Seed 11 (Basis 321 s + LTX-HD 127 s, 10 s, 1280x704); Punktraster haengt am Seed im H3-Schritt (nur etwa jeder dritte Seed sauber), nicht an einer einzelnen Referenz. `scripts/park_video_job.py` mit Optionen `--ohne-video/-audio/-boombox`.

### Added (2026-12-02, CachyOS, Park-Test und Schutz)
- Test "5 Personen tanzen im Central Park": 5 Figuren (4 Erwachsene + Jugendlicher 17) als Karten, Ort Central Park und Boombox als Karten; Video mit Tanzvideo + Musik: Basis sauber (397 s), HD mit gelbem Punktraster (Ursache: H3-Schritt, seed-abhaengig, nicht LTX), Voll mit 294 Bildern liess den Rechner haengen (RAM voll). Jugendlicher im Video-Auftrag wird abgelehnt (youth_safe fehlt, gewollt).
- **Schutz:** Seite Video erlaubt "Voll" nur bis 10 s (HD bis 12 s); `scripts/linux/ramwatch.sh` bricht ComfyUI-Auftraege bei weniger als 2,5 GB freiem RAM ab; `scripts/park_video_job.py`.

### Added (2026-12-01, CachyOS, Seite "Video")
- **Modul Video** mit Seite "Video erzeugen": Referenzbilder, Audio-/Video-Upload, Ablauf Basis/HD/Voll, Laenge 5-15 s, Hoch-/Querformat; neue Workflows `h3.ref2video_base_a.1..9` (ohne LTX, bis 15 s) und `_a.1` fuer HD/Voll; Audio-Referenz jetzt wahlfrei (`"audio": "optional"`). UI-Test im Browser (74 s, Clip mit Ton). `GET /api/video`, `GET /api/audio`.

### Added (2026-12-01, CachyOS, Video-Referenz)
- **Video-Referenz im Studio** (`<Video n>`, bis 3): `ref_video.py` (ffmpeg: 24 fps, kuerzen auf `video_secs` Standard 12 s, auf Clip-Flaeche verkleinern, Ton behalten), `GenerationRequest.videos`/`video_secs`, CLI `--video`/`--video-secs`, API `POST /api/video/upload`, `GET /api/video`, Felder `videos`/`video_secs` in `/api/generate`; Manifest-Schluessel `video_refs` auf den `_a`-Workflows. Test mit Tanzvideo + Musik (12 s, 851 s) und `tests/unit/test_ref_video.py`. Nachtest: 15 s und 13,7 s scheitern im LTX-Schritt (nicht am Browser), Ref2VA allein 15 s geht.

### Added (2026-12-01, CachyOS, Audio-Referenz und Testreihen H3-Video)
- **Audio-Referenz im Studio**: `GenerationRequest.audio`, CLI `--audio`, API `POST /api/audio/upload`, `GET /api/audio`, Feld `audio` in `/api/generate`; Workflows `h3.ref2video_hd_a.2..9` und `h3.ref2video_full_a.2..9` (bis 9 Referenzbilder, `LoadAudio` + `TrimAudioDuration` auf Clip-Laenge). Sidecar traegt `audio` (Datei, SHA-256).
- `scripts/h3_series_test.py`: Testreihen vom Maximum abwaerts (Laenge, Referenzbilder, Referenzvideos, 9:16). Ergebnis: 9 Bilder, 3 Videos, 9:16 und 12 s laufen, 13,7/15 s Speicherfehler (`docs/knowledge/modelltests.md`).

### Added (2026-12-01, CachyOS, Kinder-/Jugend-Modus im Charakter-Editor)
- **Kinder-/Jugend-Modus** (Seite „Charakter“ → „Kinder und Jugend“): erfundene Figuren (Alter 4 bis 17) aus einer Beschreibung, wahlweise Bilderbuch-Illustration oder Foto-Stil, immer vollstaendig bekleidet; Referenzpaket (Charakterbogen, Close-ups, Ausdruecke) und Export. Strenge Textpruefung (`check_youth`), kein Koerper-Regler, kein Make-up/Tattoos, keine Fotos echter Kinder, kein Hochskalieren/Clips/Mehr davon. Vier Workflows als `youth_safe` freigegeben (`krea2.youth_t2i.0`, `krea2.youth_photo_t2i.0`, `h3.charsheet.1`, `h3.charsheet_closeups.2`), Modul `character_youth` aktiv. 181 Tests; echte Laeufe und Bilder geprueft (`docs/CHARAKTER_EDITOR.md`).

### Added (2026-12-01, CachyOS, Upscale-Schritt)
- **Upscale-Schritt im Charakter-Editor**: einzelne Paketbilder 2x hochskalieren (SeedVR2), Freigabe per Klick legt eine Kopie in die Kartenmappe, hochskalierte Bilder sind im Export und in der Clip-Auswahl waehlbar. `/api/character/upscale` (+ `/decide`). 174 Tests; echter Lauf (768 -> 1536, Gesicht 0,651 -> 0,638).

### Added (2026-12-01, CachyOS, Ref2Video im Studio)
- **Ref2Video-Clip im Charakter-Editor**: Workflows `h3.ref2video.2` bis `.5` (MiniMax H3 Ref2VA, Turbo-LoRA, ohne Ton), `/api/character/video`, Bereich "Kurzer Clip" unter dem Export. Die Engine legt Videoausgaben neben dem Vorschaubild ab (`<name>_vNN.mp4`, Feld `video` im Sidecar), neuer Endpunkt `/api/result-video`, Videoplayer im Ergebnis-Betrachter, Papierkorb nimmt den Clip mit. 172 Tests; echter Lauf ueber das Studio (86 s).

### Added (2026-12-01, CachyOS, Ref2Video-Test)
- `scripts/r2v_test.py`: Testwerkzeug fuer H3-Ref2VA-Clips aus mehreren Referenzbildern (ohne Ton, optional Turbo-LoRA). Test mit echtem Paket (5 Referenzen, 640x352 in 70 s, 1152x640 in 150 s) ohne Speicherfehler, Details in `docs/knowledge/modelltests.md`. Noch nicht im Studio integriert.

### Added (2026-12-01, CachyOS, Ref2Video-Export)
- **Export fuer Ref2Video** im Charakter-Editor: bis 9 freigegebene Bilder (Foto, Bogen, Close-ups, Ausdruecke) in einen neuen Ordner `Export_Ref2Video` der Kartenmappe, Reihen werden in Quadrate zerlegt (Seitenverhaeltnis), Groessenpruefung, `liste.md`. `ref2video_export.py`, `/api/character/export`. 169 Tests; kein Upload/Videolauf geprueft.

### Added (2026-12-01, CachyOS, Charakter-Editor „Mehr davon“)
- **„Mehr davon“** an jeder Variante der Figuren-Runden: 2 neue Bilder derselben Person mit leicht anderer Haltung (Krea Identity Edit, ca. 5 Minuten, eigene Runde), `/api/character/draft/more`. 165 Tests; Workflow real ueber die Kommandozeile geprueft (gleiche Person, andere Haltung).

### Added (2026-12-01, CachyOS, Charakter-Editor Stufe 2)
- **Neue Figur aus einer Beschreibung** (Seite „Charakter“): Entwurf mit Bausteinen und Koerperbau-Regler, Runden mit je 4 Varianten (Krea 2 Turbo), Auswahl und Fixieren zur Karte (erfundene Figur, Alter ab 18, Kategorie Charakter). Backend `character_draft.py`, `/api/character/draft*`, Entwuerfe als JSON in `<data_dir>/_charakter/`. Eingaben auf sexuelle Begriffe, Badebekleidung und Hinweise auf Minderjaehrige geprueft. 164 Tests, echter Durchlauf (Runde, Waehlen, Fixieren) geprueft.

### Added (2026-12-01, CachyOS, Charakter-Editor Stufe 1)
- **Charakter-Editor, Stufe 1** (Seite „Charakter“, Erwachsene): Referenzpaket aus einem Foto Schritt fuer Schritt (Charakterbogen, Close-ups, Ausdruecke). Jeder Schritt ist ein Auftrag in der Warteschlange, das Ergebnis gilt erst nach Klick „Freigeben“ als abgelegt (Kopie in die Kartenmappe, Gruppe „Referenzpaket“, nie ueberschreiben, Original bleibt); naechste Schritte brauchen den freigegebenen Bogen. Backend `character_editor.py`, `/api/character/editor` (+ `/start`, `/decide`), Zustand `editor.json` in der Kartenmappe, Inhaltsregeln wie bisher, Kinder-/Jugend-Karten gesperrt. Entwurf und Stufe 2 (Varianten-Runde, Koerperbau-Regler): `docs/CHARAKTER_EDITOR.md`. Echter Durchlauf mit ComfyUI geprueft (Bogen 462 s).

### Added (2026-12-01, CachyOS, Testreihe)
- Workflows `seedvr2.upscale.1` (Engine `seedvr2`), `krea2.lora_t2i.0`, `flux2.lora_t2i.0`; Stil-LoRAs (Krea 2, DeverStyle, Limbicnation) und SeedVR2 getestet.
- Workflows `qwen21.edit_lora.1/.2`, `h3.charsheet_closeups.2`, `flux2_9b.lora_t2i.0`; Manifest-Schalter `free_before` (Speicher vor grossen Laeufen freigeben, `ComfyClient.free_memory`).
- Workflows `qwen21.person_swap.2`, `krea2.weight_slider.0`, `krea2.identity_slider.2`, `flux2_9b.style_pulpkhor.1`, `h3.charsheet.1` (`scripts/make_test_workflows.py`), Engine `qwen21`; Variablen STRENGTH, SCENE_MP, SHEET_W/H, STEPS, REFSIZE. AusBoss-Nodes (2.30, mit Freigabe des Benutzers) in der Studio-ComfyUI installiert, `comfyui-krea2edit` kopiert. Nachttest (`scripts/night_batch.py`, 150 Laeufe) und Auswertung in `docs/knowledge/modelltests.md`.
- Workflow `h3image.w4a8.5` (H3 Image Low-VRAM w4a8, 5 Referenzen auf 8 GB, `min_vram_gb` 8) und Katalogeintrag; Modelltest in `docs/knowledge/modelltests.md`.

### Added (2026-11-30, CachyOS, Testreihe)
- Workflows `h3image.charswap.2` (H3 Character-Swap-LoRA) und `krea2.identity_edit.2` (Krea 2 Turbo + Identity-Edit-LoRA v2, Engine `krea2`), beide experimentell; Katalogeintraege. Modelltests in `docs/knowledge/modelltests.md` (H3-Swap 0,72; Krea 2 Identity Edit 0,83); BFS zurueckgestellt. `docs/DOWNLOADS_TESTREIHE.md`.

### Added (2026-11-30, CachyOS, freigegebene Funktionen aus den Beobachtungen)
- **Startseite** (Modul `home`): laufender Auftrag, letzte Bilder und Karteien, Statistiken (meistgenutztes/schnellstes Modell, Durchschnittszeit, meistgenutzte Kartei) aus einem SQLite-Auftragsprotokoll (`.cache/jobs.sqlite`), Systemauslastung (CPU, RAM, GPU, Temperaturen, Platte; nur Linux, sonst Hinweis).
- **Netzzugriff mit Anmeldung** (`[network]` in `config/local.toml`, `docs/NETWORK.md`): Passwort per CLI (PBKDF2), signiertes Sitzungs-Cookie, Host-Liste, Sperre nach Fehlversuchen, Anmeldeseite und „Abmelden“ in der Oberflaeche. Standard aus; ohne Passwort startet der Netzmodus nicht.
- **Ollama im eigenen Netz** (`[ollama] url`): nur private Adressen, Tailscale und lokale Namen; oeffentliche Adressen und Cloud-Modelle abgelehnt.
- **Testmodus** in „Erzeugen“: derselbe Auftrag mit gewaehlten Modellen (gleicher Seed, ein Bild je Modell, Auswahl aus passenden Workflows), zaehlt als EIN Auftrag; mehrere Testauftraege werden zu einem Eintrag nach Modell sortiert (bis 24 Laeufe); Fehler bei einem Modell stoppen die anderen nicht; Verlauf zeigt Zeit je Modell.
- **Warteschlange:** mehrere Auftraege markieren und entfernen, „Alle abbrechen“ (wartende entfernen, laufenden abbrechen, mit Rueckfrage).
- **Menue „Charakter“** mit Wahl Erwachsene / Kinder und Jugend (Backend bleibt getrennt in zwei Modulen; `character_youth` erscheint nur hier). **Module Requisiten und Orte:** Gegenstaende/leere Orte aus Text erzeugen (ohne Personen, ohne Erwachsenen-Inhalt, Prompt-Vorlage sichtbar), danach „Als Referenz ablegen“.
- Prompt-Verbesserung mit Original, Uebersetzung und verbesserter Fassung bestand bereits (Uebernehmen nur auf Klick).
- **Nicht gebaut:** der in der Ideen-Datei genannte NSFW-Schalter fuer Fotos realer Personen (widerspricht der Entscheidung „mittlere Variante“ vom selben Tag).

### Added (2026-11-30, CachyOS, Website und ccusage)
- Update-Beitrag, Reiter „Die Oberfläche“, Tagebuch-Etappen 23 bis 30 und neue Testarchiv-Einträge auf brunzel.info (Entwurf); `reports/ccusage/cachyos/session_2026-11-30.json`.

### Changed (2026-11-30, CachyOS, Website)
- Tagebuch der Projektseite auf brunzel.info als Zeitleiste (22 Etappen); Beitrag um den Abschnitt zum ChatGPT-Selbstinterview erweitert; ChatGPT in der Werkzeugliste.

### Changed (2026-11-30, CachyOS, Oberflaeche zur mittleren Variante)
- Oberflaeche an die Inhaltsregeln angepasst: Karte und "Neue Karte" mit Alter (Modus-Anzeige: Erwachsen / Kinder-/Jugend-Modus) und Herkunft (Auswahl, bei unter 18 ist "Foto einer realen Person" gesperrt), Haken "Erwachsenen-Inhalt (NSFW)" in "Erzeugen", Alter/Herkunft beim "Als Referenz ablegen", Einstellungen "Inhalte (Erwachsene)" ohne Schalter; alter Hinweis "Mindestalter 18" entfernt.

### Changed (2026-11-30, CachyOS, "mittlere Variante" der Inhaltsregeln, Entscheidung des Benutzers)
- Schalter `[content] nsfw_real_photos` ENTFERNT: mit Foto-Referenzen realer Personen gibt es nie Erwachsenen-Inhalt; Erwachsenen-Inhalt nur fuer erfundene Figuren mit Karte (Alter ab 18, Herkunft `fictional`).
- Neue Sperren: Hinweise auf Kinder/Jugendliche zusammen mit Badebekleidung/Unterwaesche/Entkleiden sowie mehrdeutig junge Woerter (`girl`, `boy`) ohne Erwachsenen-Hinweis; bei Foto-Referenzen realer Personen keine Badebekleidung/Unterwaesche/Entkleiden; Kinder-/Jugend-Karten: dasselbe.
- "Als Referenz ablegen": optional Alter und Herkunft (erfundene Figur) direkt in die Karte eintragen; aus Fotos abgeleitete Bilder bleiben `real_photo`. `docs/CONTENT_POLICY.md` neu; 130 Tests.

### Fixed (2026-11-30, CachyOS, Schutz Minderjaehriger, Haertung)
- Auf Hinweis der Frontend-Sitzung (Luecken in 7657bad): Sexuelle Begriffe zusammen mit Hinweisen auf Kinder/Jugendliche sind in jedem Modul immer gesperrt; Erwachsenen-Inhalt braucht ausdruecklich erwachsene Personen-Karten (Alter ab 18), reiner Text oder fehlendes Alter sind gesperrt; Kinder-/Jugend-Karten brauchen ausdruecklich gesetzte Herkunft `fictional` (kein Automatismus mehr), nur `youth_safe`-Workflows (keiner freigegeben), auch unabhaengig vom Modul; die Gesichts-Korrektur prueft dieselben Regeln. Frueherer Eintrag "technisch getrennt, auch mit Schalter" korrigiert: siehe `docs/CONTENT_POLICY.md` (Offene Grenzen). 128 Tests.

### Changed (2026-11-30, CachyOS, Altersmodi, Inhaltsregeln)
- Zwei getrennte Modi (Idee 1c): `content_policy.py` bestimmt den Modus aus dem Alter der Karte; unter 18 = Kinder-/Jugend-Modus (NSFW dauerhaft aus, kein Schalter, nur erfundene Figuren, Herkunft automatisch `fictional`), ab 18 Erwachsenen-Modus. Die zuvor eingebaute Ablehnung von Alter unter 18 entfaellt (ersetzt durch den Kinder-/Jugend-Modus). Module tragen eine Richtlinie (`policy.content`: mixed/adult/sfw_only), neues Modul `character_youth` (geplant, `sfw_only`), Auftraege tragen `module`; `sfw_only` erlaubt nur Workflows mit `youth_safe: true` (aktuell keiner). Doku: `docs/CONTENT_POLICY.md`; 126 Tests. (Haertung siehe naechster Eintrag.)

### Added (2026-11-30, CachyOS, Module, Mindestalter und Schutzanzeigen, Frontend)
- Navigation und Seiten kommen aus `/api/modules`, neue Module haengen eigene Seiten ueber `src/modules/<id>/` ein. Bisherige Adressen gelten weiter.
- Mindestalter 18 als Hinweis und Fehler direkt am Altersfeld, Altersfeld auch bei neuen Karten.
- Herkunft und "NSFW" als reine Anzeige, Abschnitt "Schutz" in den Einstellungen, Sperrmeldung ohne Hinweise zur Freischaltung.
- Nicht umgesetzt: NSFW-Haken, Auswahl der Herkunft und alles zur Freischaltung fuer reale Personen (Gruende in `docs/UI.md`).

### Added (2026-11-30, CachyOS, Module, NSFW-Schalter, Mindestalter)
- Modul-Register (`modules/`, `GET /api/modules`): Reference, System (aktiv), Character (geplant); Module per `[modules] disabled` in `config/local.toml` abschaltbar; Vertrag in `modules/__init__.py`.
- NSFW-Schalter `[content] nsfw_real_photos = false` (Standard aus, nur in `config/local.toml` aenderbar, Vorlage ergaenzt): Auftraege mit NSFW (Haken `nsfw` oder Wortliste im Szenentext) und Foto-Referenz einer realen Person werden abgelehnt; Karten- und Bildfeld `origin` (`fictional`/`real_photo`, ohne Angabe vorsichtshalber real_photo), "Als Referenz ablegen" vererbt die Herkunft; `nsfw` im Sidecar. Kein Geheimmodus, keine Live-Verifikation.
- Mindestalter 18 fest: Altersangaben unter 18 (Zahl oder Woerter wie Kind/Teenager) werden bei Karten abgelehnt.
- Workflow `h3image.multiref.9` (experimentell, Obergrenze laut Ideen-Sammlung); 121 Tests.

### Added (2026-11-30, CachyOS, Gesichts-Korrektur, Frontend)
- Gesichter im Ergebnis-Detail korrigieren (Referenz, Zusatzanweisung, Seed), Meldung mit Link zum neuen Bild, Werte vorher und nachher, Vergleich mit dem Original, Etikett in der Galerie.
- Schutz vor falschem Erfolg: Gehoert der Wert danach zu einem anderen Gesicht oder wird keines erkannt, erscheint eine deutliche Warnung.

### Added (2026-11-30, CachyOS, Gesichts-Korrektur)
- Gesichts-Korrektur (`face_fix.py`, `POST /api/faces/fix`): markiertes Gesicht ausschneiden, mit Klein 9B nach der Charakter-Referenz neu zeichnen, farblich angleichen und weich zurueckblenden; laeuft als Auftrag (Warteschlange), Ergebnis ist ein neues, ungeprueftes Bild mit Aehnlichkeit vorher/nachher in Sidecar; Original unveraendert. Qwen ist dafuer ungeeignet (Test). Zwei Modelltest-Eintraege; 111 Tests.

### Added (2026-11-30, CachyOS, Download-Katalog, Frontend)
- Einstellungen, Modelle: Download-Katalog mit Status, Lizenz, Quelle, Filter und Zusammenfassung, dazu Link unter System.
- Modell-Download nach Rueckfrage, mit Fortschritt, Restzeit, Abbrechen und Meldung auf jeder Seite; der Neustart-Knopf ist waehrenddessen gesperrt.

### Added (2026-11-30, CachyOS, Download-Katalog fuer Modelle)
- `workflows/models_catalog.json` (erzeugt von `scripts/build_model_catalog.py`): 17 Modelldateien der Workflows mit Quelle, Groesse und SHA-256 (zusammen rund 101 GB), Civitai-LoRAs nur als "manuell".
- `model_catalog.py`: Installationsstatus (auch ueber `extra_model_paths.yaml`), Download mit Bestaetigung, nur huggingface.co/github.com (Weiterleitungen nur auf deren Datei-Server), Platzpruefung, SHA-256-Pruefung, `.part`-Datei, nie ueberschreiben, ein Download gleichzeitig, Abbrechen; `GET /api/models/catalog`, `POST|GET /api/models/download`, `POST /api/models/download/cancel`. Realer Download (Qwen-VAE, 253 MB) mit Weiterleitung und Pruefsumme getestet; 107 Tests.

### Added (2026-11-30, CachyOS, Karten loeschen und Sprungmarken, Frontend)
- Einstellungen: Sprungmarken und Direktlink zu "Aufraeumen & Papierkorb".
- Kartei: Karten einzeln oder per Mehrfachauswahl in den Papierkorb, ab vier Karten mit eingetipptem Text.
- Einzelne Bilder auch in den Detailansichten von Galerie und Referenzen loeschen.
- Hinweis "Neue Version laden", wenn der Server eine neuere Oberflaeche ausliefert.

### Fixed (2026-11-30, CachyOS, Cache)
- `index.html` wird mit `Cache-Control: no-cache` ausgeliefert, damit der Browser nach Updates nie eine alte Oberflaeche zeigt; 98 Tests.

### Added (2026-11-30, CachyOS, Karte loeschen)
- Ganze Karte (Ordner mit allen Bildern und Angaben) in den Papierkorb legen: `POST /api/card-trash {key}`; 97 Tests.

### Removed (2026-11-30, CachyOS, auf Wunsch des Benutzers)
- Lokale Test-Bilder unter `~/no0bz-reference-studio-comfyui/studio_data/` (122 Bilder, 120 Sidecars, 2 erzeugte Notizdateien) und der Vorschau-Cache `.cache/thumbs` geloescht; Beleg-Pfade in der Wissensbasis zeigen ins Leere.

### Fixed (2026-11-30, CachyOS, Papierkorb)
- Papierkorb: `a.json` von `a.jpg` ueberschrieb `a.json` von `a.png` (gleicher Stamm, andere Endung). Jetzt muss jede Datei `<Stamm>.*` im Ziel fehlen, sonst wird ein neuer Name vergeben; zusaetzlich bricht das Verschieben ab statt zu ueberschreiben. Test ergaenzt (96 Tests). Gleiche Namensregel gilt fuer Sidecars allgemein: gleicher Dateiname mit anderer Endung im selben Ordner teilt sich Begleitdateien (bekannte Grenze).

### Added (2026-11-30, CachyOS, Papierkorb, Aufraeumen und neue Karten, Frontend)
- Galerie und Referenzen: markierte Bilder nach Rueckfrage in den Papierkorb.
- Einstellungen: "Aufraeumen" und endgueltiges Leeren des Papierkorbs, jeweils mit zwei Stufen, vollen Ordnerpfaden und erneuter Pruefung vor dem Ausfuehren; Einrichtung von InsightFace nur nach Klick.
- Kartei: neue Karten anlegen, Karten ohne Bild, Upload und Erzeugen direkt aus der Karte, passende Vorschlaege beim Ablegen.

### Changed (2026-11-30, CachyOS, Anpassung an das Backend, Frontend)
- Abbrechen sendet die Auftrags-ID, Neustart ist bei laufenden und wartenden Auftraegen gesperrt, Modellordner und Kategorien kommen aus dem Backend.

### Added/Fixed (2026-11-30, CachyOS, Papierkorb, Karten anlegen)
- Papierkorb statt sofortigem Loeschen: markierte Ergebnisse/Referenzen (`POST /api/results/trash`, `/api/refs/trash`), "Alles loeschen" fuer Ergebnisse, Referenzen und Karteien (`/api/purge`, `GET /api/purge/preview`, nur mit getipptem "ALLES LOESCHEN", verschiebt in `_papierkorb`), endgueltig leeren nur mit getipptem "PAPIERKORB LEEREN" (`/api/trash`, `/api/trash/empty`); Sicherung gegen ueberlappende Ordner.
- Neue Karten ohne Bild anlegen (`POST /api/card-create`, Charakter/Ort/Requisit); Karten ohne Bilder erscheinen in der Kartei.
- Modellpruefung erkennt das neue COMBO-Format von ComfyUI (V3-Nodes): `RealESRGAN_x2plus.pth` wurde faelschlich als fehlend gemeldet. Tests isolieren die PID-Datei (kein Zugriff auf eine laufende ComfyUI); 95 Tests.

### Tested (2026-11-30, CachyOS, Live-Test Oberflaeche mit ComfyUI)
- Start/Stop und Konsole, Warteschlange, Live-Vorschau mit Fortschritt, Abbrechen und Galerie mit echter ComfyUI geprueft (Klein 9B, Test-Instanz mit Kopien); Eintrag in `docs/knowledge/modelltests.md`.

### Fixed/Changed (2026-11-30, CachyOS, Haertung nach Frontend-Pruefung)
- Sicherheit: Ollama-Adresse wird zerlegt und streng geprueft (kein `localhost.beispiel.de`, keine Zugangsdaten, keine Weiterleitungen, Cloud-Modelle abgelehnt); InsightFace-Modelle nur nach Bestaetigung geladen.
- Workflow-Sperre durch VRAM auch im Backend; Warteschlange pausiert bei nicht erreichbarer ComfyUI; Abbrechen nur fuer den eigenen Prompt; Neustart bei wartenden Auftraegen abgelehnt; Zeitstempel-Sicherungen der `local.toml`; Gruppen bleiben beim Verschieben; Hauptbild folgt dem Umbenennen; Umlaute in Gruppen; Export ohne Begleitdaten; Review nur mit Notiz; 89 Tests.

### Added (2026-11-30, CachyOS, Pfade, Workflows, Vergleich und Export, Frontend)
- Einstellungen: Pfade und Ports, Neustart mit Warnung und automatischem Portwechsel, Modellpruefung je Engine.
- Erzeugen und System: gesperrte und experimentelle Workflows gekennzeichnet; gesperrte lassen sich auch ueber "Automatisch" nicht starten.
- Galerie: Auswahl, A/B-Vergleich, Export freigegebener Bilder; Leertaste fuer Originalgroesse und Tastenuebersicht (`?`). Freigeben und Ablehnen bleibt nur per Klick.

### Added (2026-11-30, CachyOS, Pakete D und E, Frontend)
- Erzeugen: "Uebersetzen" und "Prompt verbessern" mit bearbeitbarem Vorschlag, Uebernehmen, Verwerfen und Rueckgaengig.
- Einstellungen: Uebersetzer, Bilderkennung und optionales Ollama mit strenger Adresspruefung und Warnung bei Cloud-Modellen.
- Ergebnis-Detail: Gesichter markieren, Charakteren zuordnen und einzeln vergleichen.

### Added (2026-11-30, CachyOS, Export)
- Export freigegebener Ergebnisse (`POST /api/export`: Bild, Sidecar und Freigabe-Notiz nach `<Ergebnisordner>/_export/<Datum>_<Name>/`, nie ueberschreiben); `_`-Ordner zaehlen nicht in der Galerie; 79 Tests.

### Added (2026-11-30, CachyOS, Einstellungen)
- Konfiguration aus der Oberflaeche: `GET/PUT /api/config` (Pfade, Ports; Validierung, Sicherung `local.toml.bak`, Kommentare gehen verloren), `POST /api/restart` (nur nach Bestaetigung, nicht waehrend eines Auftrags), `GET /api/models/check` (fehlende Modelldateien je Workflow, braucht laufende ComfyUI); 78 Tests. Modell-Downloads ueber die Oberflaeche: noch offen.

### Added (2026-11-30, CachyOS, Paket G, Frontend)
- Referenzen: "Automatisch erkennen" mit Pruefdialog (nichts ist vorausgewaehlt), Einrichtung der Bilderkennung mit Fortschritt, nur nach Klick.
- "Als Referenz ablegen" mit Kategorie, Name und optionaler Gruppe.
- Kartei nach Kategorien und Gruppen gegliedert; Modellordner erscheinen nicht mehr als Karten, Bilder ohne Karte sind sichtbar.

### Added (2026-11-30, CachyOS, Workflows nach VRAM)
- Neue Workflows (ungetestet, `experimental`): `flux2.multiref.4` (Klein 4B, 4 Referenzen), `h3image.multiref.5..8` (erzeugt von `scripts/make_extra_workflows.py`); Manifest-Felder `min_vram_gb` (Schaetzung) und `experimental`; `/api/workflows` meldet `available`/`reason` je nach erkannter VRAM-Klasse und Experten-Modus; 74 Tests.

### Added (2026-11-30, CachyOS, Uebersetzer, Prompt-Assistent, Gesichter)
- Uebersetzer Deutsch -> Englisch (`translate.py`, Opus-MT ONNX auf der CPU, Download ca. 105 MB, optional lokales Ollama), Prompt-Assistent (`prompt_assistant.py`: Uebersetzung, Bildverweise je Engine, Filter-Woerter, Hinweise aus den Modelltests, optional Sprachmodell); `/api/translate*`, `/api/llm/status`, `/api/assist`; Einstellungen `llm_provider`, `ollama_url`, `ollama_model`; Wissensbasis `docs/knowledge/prompt_guides.md`.
- Gesichter benennen und vergleichen (`/api/faces/detect`, `/api/faces/compare`, Ergebnis in `.review.json`); 73 Tests.

### Added (2026-11-30, CachyOS, Warteschlange, Frontend)
- Neue Seite "Warteschlange" (Reihenfolge, Entfernen, Pausieren, Leeren, Verlauf mit Fehlertext), Zaehler im Menue, "In Warteschlange legen" auf "Erzeugen", laufenden Auftrag mit Rueckfrage abbrechen.

### Added (2026-11-30, CachyOS, Kategorien und Bilderkennung)
- Bilderkennung als Vorschlag (`classify.py`, CLIP ViT-B/32 ONNX auf der CPU, optionaler Download ca. 150 MB, `requirements-classify.txt`): `/api/classify/status|setup`, `/api/classify`, `/api/refs-apply` (Gruppe setzen/in Kategorie-Ordner verschieben nach Bestaetigung); "Als Referenz ablegen" mit Name, Kategorie und Gruppe (`/api/promote`); 66 Tests.

### Added (2026-11-30, CachyOS, Warteschlange)
- Warteschlange fuer Auftraege (hoechstens 20, einer laeuft, kein Auto-Wiederholen): `/api/queue`, `/api/queue/remove|clear|move|pause`, `/api/job/cancel` (bricht ueber ComfyUI `/interrupt` ab); 62 Tests.

### Added (2026-11-30, CachyOS, Backend Paket A+B)
- Formate/Aufloesung: neun Seitenverhaeltnisse, Stufen SD bis UHD, freie Breite/Hoehe (`GET /api/formats`, `width`/`height` im Auftrag); Experten-Modus und VRAM-Erkennung (`GET/PUT /api/settings`, `config/ui_settings.json`, `gpu.py`); Experte hebt Grenzen (16 Bilder, 8,4 MP).
- ComfyUI aus der Oberflaeche starten/stoppen und Konsole lesen (`comfy_process.py`, `/api/comfy*`, startet mit `--preview-method auto`); Live-Fortschritt und Vorschaubild ueber ComfyUI-WebSocket (`progress.py`, `/api/job`, `/api/job/preview`).
- Kade-Modus entfernt (`kade_mode`, `kade_dirs`); neue Abhaengigkeit `websockets`; 60 Tests.

### Changed (2026-11-30, CachyOS, Oberflaeche Paket A+B, Frontend)
- Neu: Seite "Einstellungen" (Experten-Modus, VRAM, Startparameter, Darstellung), ComfyUI-Steuerung und Konsole unter "System", Fortschritt mit Live-Vorschau, Seitenverhaeltnis und Aufloesung waehlbar, auch als eigene Groesse. Benoetigt die neuen Backend-Endpunkte; ohne sie erscheint ein Hinweis zum Neustart.
- Prompt-Vorschau laesst sich einklappen und schliessen. Kartei: dezenter Hinweis "Karte nicht ausgefuellt".
- Entfernt: Kade-Modus und Kade-Kennzeichnung in der Oberflaeche.
- Hinweis unter "System": keine Live-Vorschau bei extern gestartetem ComfyUI.

### Changed (2026-11-30, CachyOS, Umbenennung Repo und Paket)
- Python-Paket `no0bz_studio` heisst jetzt `no0bz_production_studio` (`src/no0bz_production_studio`, Aufruf `python -m no0bz_production_studio.cli`); GitHub-Repository `no0bz-production-studio`. Aeltere Eintraege und Berichte nennen noch die alten Namen. Lokaler Ordner unveraendert.

### Changed (2026-11-30, CachyOS, Umbenennung)
- Projekt heisst **no0bz Production Studio** (Modul Reference Studio): README, CLAUDE.md, Oberflaeche (Titel, Marke), API-Titel, Diagnose-Skripte; Oberflaeche neu gebaut. Repository-, Ordner- und Paketname bleiben unveraendert; historische Dokumente behalten den alten Namen.

### Changed (2026-11-30, CachyOS, neue Oberflaeche)
- Oberflaeche neu mit Svelte 5 + Vite (Quellcode `src/no0bz_studio/ui/frontend/`, gebautes Ergebnis mitversioniert in `ui/static/`, Betrieb weiter ohne Node und Internet). Backend und API unveraendert, 51 Tests.
- Neues Design: Seitenleiste bzw. untere Leiste auf schmalen Bildschirmen, dunkle und helle Darstellung, grosse Bildansicht mit Blaettern und Originalgroesse, eigene Adressen je Seite und Detailansicht.
- Neu: Referenzauswahl auf "Erzeugen", Upload per Ziehen, Hinweis auf veraltete Prompt-Vorschau und fehlende Referenzdateien, Rueckfragen bei ungespeicherten Eingaben, Verschieben und Papierkorb.
- Build-Skripte `scripts/linux/build_ui.sh` und `scripts/windows/build_ui.ps1` (Windows nicht getestet). `*.woff2` in `.gitattributes` als binaer.

### Changed (2026-11-30, CachyOS, Kartei)
- Kartei: Gruppen-Ansicht (Kachel je Bild der Gruppe, ordnerubergreifend); Modellordner erscheinen, sobald Bilder darin gruppiert sind.

### Added (2026-11-30, CachyOS, Gruppen)
- Gruppen/Unterkategorien fuer Referenzen (z. B. Instrumente): Mehrfachauswahl und Filter in der Referenzen-Galerie, Gruppe in Karte und Bildinfos, Filter in der Kartei; 51 Tests.

### Changed (2026-11-30, CachyOS, Referenzen)
- Referenzen-Galerie zeigt den Karten-Namen des Ordners und einen optionalen Anzeigenamen je Bild (`title` in `.info.json`); Suche beruecksichtigt beides; 50 Tests.

### Changed (2026-11-30, CachyOS, Kartei)
- Kategorie = Referenzordner: Kategorie aendern verschiebt Ordner bzw. einzelnes Bild in den Ordner der Kategorie (`/api/card-category`, `/api/card-image-category`); die zuvor gespeicherte Bild-/Ordner-Kategorie in den JSON-Dateien entfaellt (wird ignoriert).

### Changed (2026-11-30, CachyOS, Kartei)
- Kategorie jetzt pro Bild einstellbar; Ordner-Kategorie ist nur die Vorgabe; Kartei-Filter und Kacheln beruecksichtigen Bild-Kategorien; 49 Tests.

### Added (2026-11-30, CachyOS, Karten verwalten)
- Karte: Bild umbenennen, in anderen Ordner verschieben, in den Papierkorb legen, Ordner umbenennen (kein ueberschreiben, kein hartes Loeschen); 48 Tests.

### Added (2026-11-30, CachyOS, Kartei)
- Charakterkarten und Kartei (`cards.py`, Tab "Kartei"): Karte je Referenzordner (`card.json`), Erstellungsinfos je Bild (`.info.json`, automatisch aus Sidecar); Engine schreibt zusaetzlich `models` und `duration_s` ins Sidecar; 46 Tests.

### Added (2026-11-30, CachyOS, Referenz-Upload)
- UI: Upload von Referenzbildern (`POST /api/upload`, Ordnername mit Bindestrichen, nie ueberschreiben, Bildpruefung, 50 MB); Kade-Bilder erscheinen nur einmal; 42 Tests.

### Added (2026-11-30, CachyOS, Referenzbibliothek)
- UI: "Als Referenz ablegen" (`POST /api/promote`) kopiert ein Ergebnis nach `<Referenzordner>/<modellname>/` (nie ueberschreiben, Freigabestatus bleibt unveraendert); Test `PromoteTests` (39 Tests). `Bilder/` in `.gitignore`.
- 16 Testbilder (Orte und Requisiten, je Klein 4B und 9B) ueber die Oberflaeche erzeugt und in die Referenzordner abgelegt; zwei Modelltest-Eintraege.

### Added (2026-11-30, CachyOS, Phase 3)
- Studio-Oberflaeche (FastAPI, lokal): Seiten Erzeugen, Galerie/Freigabe, Referenzen, System (`src/no0bz_studio/ui/`), `review.py` (Freigabe in `.review.json`), `jobs.py` (ein Auftrag gleichzeitig), `docs/UI.md`, `requirements-ui.txt`, `scripts/linux|windows/start`, Config `reference_dirs`, `kade_dirs`, `[ui] port`, `Engine.generate(on_result=...)`, 11 UI-Tests (insgesamt 38); Integrationstest Erzeugen ueber die UI (Qwen, 9:16) erfolgreich.

### Added (2026-11-29, CachyOS, Website)
- Projektseite "no0bz Production Studio" (Reiter Tagebuch und Testarchiv), Blogbeitrag und Vergleichsregler auf brunzel.info veroeffentlicht; Statusberichte der Chats unter `docs/status/`.

### Added (2026-11-29, CachyOS, ccusage)
- `reports/ccusage/cachyos/session_2026-11-29_abend.json` (alle Projekte dieses Rechners) und `studio_summary_2026-11-29.json` (nur Studio: 4 Sessions, ca. 20,75 USD theoretisch); Zeile "Kosten (theoretisch)" im Format der WEBSITE-LOG und Eintrag dazu.

### Added (2026-11-29, CachyOS, Phase 1)
- `reports/system_audit.*`, `comfyui_inventory.json`, `model_inventory.*`, `docs/architecture.md`, `scripts/model_inventory.py`, `tests/integration/run_comfy_workflow.py`, Testworkflows `workflows/flux2|qwen/test_multi_reference.json`, ccusage-Auswertung.

### Added (2026-11-29, CachyOS, Wissensbasis)
- `docs/knowledge/modelltests.md`: alle bisherigen Modell-/LoRA-/Workflow-Tests nachgetragen (39 Eintraege); Recherchen in `docs/IDEEN_SAMMLUNG.md`.

### Added (2026-11-29, CachyOS, H3 Image)
- Engine `h3image` (MiniMax H3 Image): Workflows `workflows/h3/h3_image_multiref_1..4.json`, Manifest-Felder `force_quality`/`ref_label`, Format 1:1; 27 Unit-Tests; Messreihe in `reports/system_audit.md`.

### Added (2026-11-29, CachyOS, Puppen-Plan)
- `scripts/make_puppet_plan.py` erzeugt aus der Referenzbild-Planung eine Puppen-Version; Probelauf mit 13 Bildern (`reports/system_audit.md`), Leitfaden erweitert.

### Added (2026-11-29, CachyOS, Video-07-Referenzen)
- Formate 4:3 und 3:4; Test: 9 Referenzbilder der Video-07-Planung lokal erzeugt (Sets, Auto, Requisiten, Jessy), Ergebnisse in `reports/system_audit.md`.

### Added (2026-11-29, CachyOS, Puppen-Tests)
- Outfit-Tausch-Vergleich (4 Varianten, mit Messung); Empfehlung 9B-Edit im Leitfaden.
- Tests Kamera-LoRA-Einstellungsgroessen, Ganzkoerper-Reihenfolge, Kade als Puppe, Outfit-Tausch, Lichtreferenz.
- Tests: schrittweiser Szenenaufbau, Kontinuitaet, Mund-offen-Referenz, Engine-Vergleich mit Gesichtsmetrik; Leitfaden erweitert.
- Weitere Puppen-Tests (Trio, Quartett, Nahaufnahme, Fadenpuppe, Strand, Kamerawinkel, Refinement); Puppenbilder sortiert in `studio_data/puppets/` (lokal, nicht im Repo).
- `docs/PROMPT_LEITFADEN.md` (Referenzen, Zuordnung, Realismus, Engine-Wahl); Tests mit Puppen-Charakterboegen (`reports/system_audit.md`).

### Added (2026-11-29, CachyOS, QC-Gesichtsmetrik)
- `src/no0bz_studio/qc/face.py` und CLI `qc-face` (InsightFace/ArcFace, Kosinus-Aehnlichkeit, Schwellen, Gesichtsgroessen-Hinweis), `requirements-qc.txt`, `docs/QC_FACE.md`, Kalibrierung `reports/qc_face_calibration.json`; `setup.sh` bevorzugt Python 3.11-3.13; 26 Unit-Tests.

### Added (2026-11-29, CachyOS, Realismus)
- Workflow `flux2_9b.multiref.4` (4 Referenzen); Tests mit Kostuemen, Trio, Proberaum und Konzertfoto (`reports/system_audit.md`).
- Weitere 9B-Tests (Charakter-Paar, Jessy, Realismus-Pass ueber Qwen-Bild); alle 9B-Workflows im Manifest als getestet markiert.
- Engine `flux2_9b` (Klein 9B GGUF + RealSkin/HighDetail), Manifest `flux2_9b.*`, Workflows `workflows/flux2/9b_*.json`; Realismus-Modus (`--realism`) und Filter-Wort-Warnungen (`roles.py`); 24 Unit-Tests; Messreihe in `reports/system_audit.md`.

### Added (2026-11-29, CachyOS, Phase 2)
- Paket `src/no0bz_studio/` (ComfyUI-Client, Workflow-Manifest, Referenzrollen, Formate 16:9/9:16, Ergebnisverwaltung ohne Ueberschreiben, Engine, CLI), `workflows/manifest.json`, Workflows `qwen/multiref_1..3`, `flux2/multiref_1..3`, `qwen/edit_2refs_keep_size`; 19 Unit-Tests; `docs/PHASE2_BERICHT.md`.
- Refinement `flux2/refine_upscale_detail.json` (Manifest `flux2.refine`, Upscale + Detail-Durchlauf), Manifest-Standardwerte (`defaults`) und Float-Platzhalter (DENOISE, MEGAPIXELS); 21 Unit-Tests.
### Removed
- Alte Testworkflows `test_multi_reference.json` und `scene_3refs_format.json` (ersetzt durch Manifest-Workflows).

### Added (2026-11-29, CachyOS, Band-Tests)
- `workflows/qwen/scene_3refs_format.json` (3 Referenzen, 16:9/9:16 per leerem Latent), `workflows/flux2/text_to_image.json`; Testreihe mit Material des Band-Projekts in `reports/system_audit.md`.

### Added (2026-11-29, CachyOS, Segment-Swap)
- `workflows/qwen/segment_swap.json` (SAM3-Textmaske + Qwen-Edit + Composite, nur native Nodes); SAM3.1-Modell in der neuen ComfyUI; `run_comfy_workflow.py` mit `--var KEY=WERT`.

### Added (2026-11-29, CachyOS, Recherche)
- `workflows/qwen/multi_reference_official.json` (Standard) und `camera_angle_lora.json`; Winkel-LoRA (fal, Apache-2.0) in der neuen ComfyUI geladen; Messreihe in `reports/system_audit.md`.

### Added (2026-11-29, CachyOS)
- Projektinitialisierung: Verzeichnisstruktur, `.gitattributes`, `.gitignore`, `CLAUDE.md`, `PROJECT_STATUS.md`, `WEBSITE-LOG.md`.
- Übergabedokumente übernommen (Kopie vom NAS, Originale unverändert).
- Skripte `scripts/linux/*.sh` und `scripts/windows/*.ps1` (Diagnose/Setup funktional, Rest Platzhalter).
- Privates GitHub-Repo `DasBrunzel/no0bz-reference-studio` angelegt, `main` gepusht.
- `config/local.example.toml`, `docs/WINDOWS_FIRST_START.md`.

### Changed / Fixed (2026-11-29, Windows 11)
- `scripts/windows/setup.ps1`: prüft `py`-Launcher und unvollständige venv, Exit-Codes, optionaler Parameter `-PythonVersion`; löscht nichts.
- `scripts/windows/diagnose.ps1`: zeigt installierte Python-Versionen, Node.js, prüft `install_dir` aus `config\local.toml`, Exit-Code 1 bei Problemen.

### Added (2026-11-29, CachyOS)
- Neue ComfyUI 0.46.0 unter `~/no0bz-reference-studio-comfyui/ComfyUI` (außerhalb des Repos, venv mit Python 3.11.18, PyTorch 2.11.0+cu128); Modelle lesend per `extra_model_paths.yaml` aus der bestehenden Installation eingebunden; Custom Node `ComfyUI-GGUF` (Commit 6ea2651). Dokumentiert in `docs/SYSTEM_CACHYOS.md`.
- `scripts/linux/start_comfyui.sh`: startet die Projekt-ComfyUI (Konfiguration aus `config/local.toml` oder Umgebungsvariablen, Port-Check).

### Added (2026-11-29, Windows 11)
- `docs/SYSTEM_WINDOWS11.md`: Hardware, Python/Conda, ComfyUI-Bestandsaufnahme (nur lesend).
- Windows: ComfyUI 0.46.0 neu installiert (außerhalb des Repos, eigene venv, PyTorch 2.11.0+cu128); NAS-Modelle lesend per `extra_model_paths.yaml` eingebunden. Dokumentiert in `docs/SYSTEM_WINDOWS11.md`.
- Windows: Custom Node `ComfyUI-GGUF` (Commit 6ea2651) in der neuen ComfyUI-Installation installiert (Freigabe des Benutzers).
