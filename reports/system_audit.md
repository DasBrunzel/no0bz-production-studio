# System Audit (CachyOS, 2026-11-29)
Maschinenlesbar: `system_audit.json`, `comfyui_inventory.json`, `model_inventory.json/.md`.

- OS: CachyOS, Kernel 7.3.6, x86_64; 16 Threads, 62 GiB RAM; RTX 3060 Ti (7,8 GB nutzbar), Treiber 620.73.04
- Python: 3.11.18 und 3.14.10 (System), Anaconda 3.13.9 (unveraendert)
- ComfyUI Bestand `~/ComfyUI_MiniMaxH3`: 0.35.0, torch 2.14.0+cu130, 60 Custom Nodes, auf MiniMax H3 zugeschnitten; **nicht gestartet, nicht veraendert**
- ComfyUI neu `~/no0bz-reference-studio-comfyui`: 0.46.0, Python 3.11.18, torch 2.11.0+cu128, 1097 Nodes, ComfyUI-GGUF
- Modelle: 430 GiB im Bestand, per `extra_model_paths.yaml` eingebunden (nichts kopiert)

## Integrationstests (echte Workflows, Referenzbilder einer Testfigur, nur lesend vom NAS geholt)
| Engine | Ergebnis | Zeit |
|---|---|---|
| FLUX.2 Klein 4B fp8, 1 Referenz, 768x1344, 4 Schritte | Identitaet gut (Glatze, Bart, Zopf, Tattoos, Stulpen, Brille); Kopf-Tattoo fehlte | 22 s |
| Qwen-Image-Edit-2511 Q5_K_M GGUF + Lightning-4-Step-LoRA, 2 Referenzen (Person + Bass) | Sehr gut: Kopf-/Arm-Tattoos, Bass aus Ref 2 korrekt | 68 s |

Beobachtung: Qwen uebernimmt die Ausgabegroesse von Referenz 1 (Latent aus Bild); fuer 16:9/9:16 muss ein leeres Latent in Zielgroesse verwendet werden (Phase 2).

## Entscheidung
**B**: Neue Installation mit gezielter Ergaenzung (ComfyUI-GGUF) ist verwendbar; Bestandsinstallation bleibt unveraendert. Text-Encoder-Passung ist durch beide Laeufe bestaetigt.

## Recherche und Messreihe Qwen-Image-Edit-2511 (2026-11-29)
Quellen: Civitai-/Hugging-Face-Listen (nur lesend), offizieller Workflow der fal Multiple-Angles-LoRA.
Geladen (freigegeben): `qwen-image-edit-2511-multiple-angles-lora.safetensors` (281 MB, Apache-2.0, Hugging Face `fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA`) in `ComfyUI/models/loras` der neuen Installation.
Nicht geladen: Civitai-Workflows (Swap Anything, Segment Inpaint, Multi-view Character); Civitai verlangt Anmeldung fuer Downloads.

| Variante | Aufbau | Ergebnis | Zeit |
|---|---|---|---|
| A | Basis (Shift 3.0) | Identitaet + Bass gut | 74 s |
| B | + FluxKontextMultiReferenceLatentMethod(index_timestep_zero), CFGNorm, Shift 3.1 (offizieller Workflow) | optisch gleichwertig zu A | 48 s |
| C | B + Winkel-LoRA, Prompt `<sks> right side view eye-level shot medium shot`, 1 Referenz | Profil sauber, Tattoos erhalten; **erfundener Zopf am Hinterkopf** (nicht in der Referenz) -> QC-Fall | 50 s |

Entscheidung: B wird Standard fuer Qwen (`workflows/qwen/multi_reference_official.json`). FLUX Klein 4B (destilliert) bleibt schnelle Entwurfs-Engine; Klein 9B nur mit Nicht-kommerzieller Lizenz, vorerst nicht verwendet.

## Civitai-Workflows getestet (2026-11-29)
Heruntergeladen (Freigabe): `sam3.1_multiplex_fp16.safetensors` (1,67 GB, Hugging Face `Comfy-Org/sam3.1`, SAM-Lizenz) in `models/checkpoints` der neuen Installation. Civitai-Zips ueber die angemeldete Browsersitzung des Benutzers; Ablage der JSONs ausserhalb des Repos (`~/no0bz-reference-studio-comfyui/vorlagen_civitai/`, Lizenz unklar).
Die Originale (Segment Inpaint, Swap Anything, Multi-view) brauchen 14+ Custom-Node-Pakete bzw. ein NSFW-Checkpoint und wurden **nicht** unveraendert ausgefuehrt. Stattdessen nachgebaut mit nativen Nodes: `workflows/qwen/segment_swap.json`
(SAM3-Textsegmentierung -> Maske vergroessern/weichzeichnen -> Qwen-Edit mit Referenz -> nur der Maskenbereich wird ins Original zurueckkompositiert).
Test: FLUX-Buehnenbild, Segment "bass guitar", Referenz `BASS_kade`: Maske sehr genau (ein kleiner Fehlpunkt), Bass durch Referenzbass ersetzt, Rest pixelgleich zum Original, 62 s. Der Aufbau bildet den "Referenzschutz" ab (alles ausserhalb der Maske bleibt unveraendert) und eignet sich fuer die semi-automatische Korrektur in Phase 4.

## Tests mit dem Band-Projekt "Static Halo" (2026-11-29)
Referenzen vom NAS nur lesend und nicht im Repo. Wichtig: Bilder unter `_alt/` zeigen die **alten** Mitglieder; es gelten die Band-Bibel v0.5 und die Ordner unter `04_Charaktere` (neues Aussehen Jessy/Kade/Rei, Aleksi/Marcus unveraendert).

| Test | Engine | Ergebnis | Zeit |
|---|---|---|---|
| Szene aus 3 Referenzen (Person Kade + Bass + Location Dach/Skyline), **16:9** 1280x720, leeres Latent (`workflows/qwen/scene_3refs_format.json`) | Qwen 2511 | Sehr gut: Backsteinmauer und Skyline uebernommen, nur Kade im Bild (Prompt verbot andere Personen), Gesicht/Tattoos/Bass stimmen; Handschuhe erfunden | 70 s |
| gleiche Szene **9:16** 720x1280 | Qwen 2511 | Ausgabe erzeugt (Bild nicht gesichtet) | 54 s |
| Video-07-Referenz 1.1 "LOC-A Proberaum" (Originalprompt der Planung, 1536x864, `workflows/flux2/text_to_image.json`) | FLUX Klein 4B | Sehr gut: Pyramidenschaum, Couch+Kissen, Boxenturm mit CRT, Synth mit rotem LED, Teppich mit Gaffer-Tape; Graffiti-Schrift unleserlich (gewollt) | 18 s |
| Video-07-Requisit 3.1 "CRT-Fernseher" (1024x768) | FLUX Klein 4B | Gut: graues Gehaeuse, Antenne, Knoepfe; Bildschirm zeigt Gitter statt weissem Rauschen | 6 s |
| Video-07-Kostuem 4.2.1 "Kade Ganzkoerper drinnen" 768x1344 (Refs: KADE_portrait + KADE_ganzkoerper) | Qwen 2511 | Identitaet gut (Kopf-Tattoos, Zopfbart, Arme, Brille); Cargoshorts, weisse Socken, Wallet-Chain korrekt. **Abweichungen:** Shirt aermellos statt kurzaermelig, Stulpen blieben trotz Verbot, Schrift fehlerhaft ("BURO VANCE" statt BURNCIRCUIT) | 68 s |

Erkenntnisse: (1) Orte/Requisiten lassen sich lokal in Sekunden erzeugen; (2) Text auf Kleidung ist unzuverlaessig -> QC-Pruefpunkt, ggf. Logo als eigene Referenz; (3) Kleidungsdetails der Referenz "kleben" (Stulpen) -> Negativ-/Entfernen-Schritt oder Segment-Swap; (4) fuer die Planung sind 59 Referenzbilder vorgesehen, bisher per Gemini; das Studio kann sie lokal erzeugen.

Recherche Phase 4 (QC): Gesichtsvergleich ueber InsightFace/ArcFace-Embeddings (Cosine-Similarity, Schwelle ca. 0.45-0.60, auf eigenen Daten kalibrieren); vorhandene ComfyUI-Nodes (Face Similarity u. a.). Aehnliche Pipelines (Qwen-Edit fuer Szenenfolge + Wan 2.2): RunComfy "Create Coherent Scenes", ComfyUI-vidflows; Hinweis: gleiche Nomen/Stil-Tags ueber Szenen beibehalten.

## Realismus / "AI-Look" (2026-11-29)
Problem (Benutzer): Bilder haben einen "Fotofilter" und wirken stark nach AI. Messreihe (gleicher Seed, Kade-Referenz):

| Variante | Ergebnis | Zeit |
|---|---|---|
| Qwen + Lightning, Prompt "cinematic, sunset glow, dramatic" | typischer AI-Filter (uebersaettigt, Orange/Teal) | 63 s |
| Qwen + Lightning, Prompt "unedited candid smartphone snapshot, flat overcast light, no filter, no HDR" | deutlich natuerlicher | 54 s |
| Qwen ohne Lightning (20 Schritte, CFG 4, Negativ-Prompt) | am fotografischsten unter Qwen, aber Identitaet driftet leicht | 400 s |
| **FLUX.2 Klein 9B (GGUF Q8_0) + gleicher Realismus-Prompt** | wirkt wie ein echtes iPhone-Foto, Identitaet gut | 22-29 s |
| 9B + RealSkin / HighDetail / beide (je 0,7) | minimal mehr Hauttextur und Detail; Kombination am besten | 24-28 s |
| 9B + REAL_HDR (-0,7), Lillify, InstaPic ("instapic") | aehnlich zur Basis, kleine Stilunterschiede | 22-26 s |
| 9B + UltraReal V5 Pro als Veredler auf Qwen-Bild | schaerft Details, **entfernt den Filter nicht** (Farbstich bleibt) | 22-28 s |

Erkenntnisse: (1) Der Hauptfaktor ist der Prompt: Woerter wie cinematic/dramatic/golden hour/glowing erzeugen den Filter-Look -> Studio warnt jetzt (`filter_words`) und bietet `--realism`. (2) Klein 9B ist von Haus aus deutlich fotografischer als Qwen; Qwen bleibt Spezialist fuer exakte Objekt-/Referenztreue. (3) Die LoRAs bringen nur feine Verbesserungen; Standard: RealSkin + HighDetail je 0,7. (4) Empfohlene Pipeline: Qwen fuer Referenzgenauigkeit (neutraler Prompt), 9B fuer fotografische Szenen.
Geladen (freigegeben): `flux-2-klein-9b-Q8_0.gguf` (9,5 GiB, Unsloth), `qwen_3_8b_fp8mixed.safetensors` (8,1 GiB, Comfy-Org), 6 Civitai-LoRAs (RealSkin, HighDetail, REAL_HDR, Lillify, InstaPic V3, UltraReal V5 Pro) in der neuen ComfyUI. **Lizenz:** Klein 9B nur nicht-kommerziell; Civitai-LoRAs nur privat; nicht im Repo.
Workflows: `workflows/flux2/9b_*.json` (Manifest `flux2_9b.*`). Offen: `flux2_9b.multiref.2/3` und `9b_text_to_image` nicht real gelaufen; LoRA-Auswahl pro Aufruf noch nicht konfigurierbar.

### Weitere Realismus-Tests mit Klein 9B (2026-11-29, alle 9B-Workflows jetzt real gelaufen)
| Lauf | Ergebnis | Zeit |
|---|---|---|
| K: Kade + Bass (2 Refs), Dach, Realismus | **Fehler:** Bass doppelt (zwei Hälse zu einem Instrument verschmolzen); Person/Ort gut | 49 s |
| L: Kade + Bass + Dach-Ort (3 Refs) | Ort sehr treu (Mauer, Skyline, Rohr), Bass ok; **fügt Drummer und Akustikgitarre aus der Ortsreferenz hinzu**, obwohl "nur eine Person" verlangt | 54 s |
| M: leerer Proberaum per 9B-Text (1536x864) | gut | 29 s |
| N: Jessy allein, 9:16 | **sehr gut:** Gesicht, blonde Wellen, Hals-/Brust-Tattoo, Arm-Tattoos, Ringe, Doc Martens, natürliches Foto | 34 s |
| O: Kade + Jessy zusammen, 16:9 | **sehr gut:** beide klar erkennbar, glaubwürdiger Parkplatz | 44 s |
| P: Realismus-Pass: Qwen-Bild (Filter-Look) -> 9B mit "same pose and composition, flat overcast daylight, natural neutral colours" | **sehr gut:** Komposition, Pose, Bass identisch, Filter weg, natürliche Farben | 33 s |

Erkenntnisse: (1) **Pipeline bestätigt:** Qwen (exakte Referenzen, neutraler Prompt) -> 9B-Realismus-Pass über die Referenz des Qwen-Bildes. (2) Mehrere Charaktere in einer Szene klappt mit 9B gut (2 Charakter-Referenzen). (3) 9B mit Objektreferenz kann Instrumente verdoppeln -> Objekte besser mit Qwen (`segment_swap`) einsetzen. (4) Ortsreferenzen mit Menschen übertragen auch Personen/Gegenstände -> Orts-Referenz ohne Personen verwenden (leeres Set, z. B. Video-07 LOC-A/B). Das sind QC-Prüfpunkte für Phase 4 (Personenzahl, doppelte Objekte).

### Video-07-Kostueme, Ensemble und Konzert mit Klein 9B (2026-11-29)
| Lauf | Ergebnis | Zeit |
|---|---|---|
| Q: Kade-Kostuem 4.2.1 (Originalprompt der Planung, 9:16 hd, Refs Portrait+Ganzkoerper) | **sehr gut:** kurzaermelig, keine Stulpen (wie verlangt), Shorts, Tube-Socken, Wallet-Chain; Logo-Schrift BURNCIRCUIT fast korrekt (Zopf verdeckt einen Buchstaben) -> deutlich besser als Qwen | 55 s |
| R: Jessy-Kostuem 4.1.1 | erzeugt (nicht im Detail geprueft) | 44 s |
| S: Kade + Jessy im **leeren** Proberaum (Ort = eigenes 9B-Set), 3 Refs | gut: Raum treu, beide erkennbar, keine Fremdpersonen | 53 s |
| T: Trio Kade + Jessy + Rei, Parkplatz | **sehr gut:** drei klar unterscheidbare Identitaeten (Rei mit pinkem Haar), natuerliches Foto | 50 s |
| U: Konzert-Handyfoto aus dem Publikum, 3 Seeds | **sehr authentisch** (Publikum, Handys, farbige Scheinwerfer, Koernung); Kade erkennbar, aber klein; Statisten halluziniert | 85 s (3 Bilder) |
| V/W: Kade mit 4 Refs (Ref1+Ref2 = reale Fotos des Benutzers, `Referenz-Bruno`, nur lokal) gegen 2 Refs | kaum sichtbarer Unterschied; Ref1 (Tageslicht-Selfie) faerbt den Hintergrund (sonniger Himmel); Identitaets-Verbesserung nur mit Gesichtsmetrik (Phase 4) belegbar | 64 s / 41 s |

Neu: `flux2_9b.multiref.4` (4 Referenzen; im Studio-Ablauf der Planung lädt Kade immer 4 Bilder). Die realen Fotos des Benutzers werden nur lokal gelesen und nie ins Repo übernommen.
Empfehlungen: Fuer Kostuem-Referenzen 9B statt Qwen verwenden (Text auf Kleidung und "keine Stulpen" funktionieren besser); Ort-Referenzen leer halten; bei Ref1 im Prompt "Hintergrund/Licht nicht uebernehmen" ausdruecklich nennen.

### Puppen-Charakterboegen (anderer Stil, 2026-11-29)
Material: 8 Charakterboegen (Holzpuppen/Marionetten, Reggae-Band-Projekt, Greenscreen, Front/3-4/Seite/Rueckseite, Mimik, Haende, Posen), nur lesend vom NAS geholt, nicht im Repo.
| Test | Ergebnis |
|---|---|
| Bassist, Frontansicht-Ausschnitt (Gruen -> Grau), Qwen, Club-Buehne | sehr gut: Stil, Gesicht, Hemd, Schuhe, Kette erhalten (67 s) |
| ganzer Charakterbogen als Referenz (Qwen, 1 Ref) | sehr gut, kein Ausschneiden noetig (45 s) |
| Saengerin von hinten, nur Bogen als Referenz | sehr gut: Dreadlocks mit Perlen, Hose, Stiefel passen zur Rueckansicht |
| Duo (2 Ausschnitte), Prompt ohne klare Zuordnung | Qwen: Mikro/Bass vertauscht; 9B: beide spielen Bass; Marionettenfaeden sichtbar (9B) |
| Duo (2 ganze Boegen), explizite Zuordnung ("hat KEIN Mikrofon") | **Qwen perfekt** (52 s); 9B korrekt, aber filmischer, mischt echte Menschen als Publikum ein (50 s) |
Fazit: Fuer stilisierte Figuren Qwen verwenden, ohne Realismus-Modus; Leitfaden: `docs/PROMPT_LEITFADEN.md`. Gesichtsmetrik (ArcFace) ist fuer Puppen nicht kalibriert/anwendbar.

### Weitere Puppen-Tests (2026-11-29, sortiert unter `studio_data/puppets/`)
| Test | Ergebnis |
|---|---|
| Trio Gitarrist/Trompeter/Schlagzeugerin, Qwen 3 Refs (ganze Boegen) | Stil gut, aber **Figuren vermischt/dupliziert** (4 statt 3 Puppen, Afro-Kopf im Schlagzeug-Outfit, Trompeter doppelt) |
| Quartett Gitarrist/Bassist/Trompeter/Schlagzeugerin, 9B 4 Refs | Vier unterscheidbare Figuren; kleine Fehler (Schlagzeugerin haelt Trompete + Stock, Bassist mit Brille) |
| Rasta-Puppe singend, Nahaufnahme 9:16, Qwen, Bogen mit Mimik | sehr gut |
| Moxxaro an Marionettenfaeden mit Spielleiste, Qwen | sehr gut, Faeden/Leiste sichtbar wie verlangt |
| Moxxaro + Rasta am Strand, 9:16, Qwen 2 Refs | sehr gut |
| Kamerawinkel-LoRA auf Bassist-Ausschnitt ("back-left quarter view") | Rueckansicht korrekt; Artefakt: Streifen des Nachbarbildes am Rand des Ausschnitts |
| Refinement (`flux2.refine`) auf Puppen-Duo | schaerfer, Puppenstil bleibt erhalten |
Erkenntnisse: ab 3 Figuren in einem Bild mischt Qwen Merkmale -> 9B mit bis zu 4 Refs bevorzugen oder Figuren einzeln erzeugen und spaeter zusammensetzen (Inpainting); Ausschnitte aus Boegen sauber schneiden (kein Nachbarbild).

### Aufbau, Kontinuitaet, Mund offen, Engine-Vergleich (2026-11-29)
| Test | Ergebnis |
|---|---|
| Band schrittweise aufbauen (Puppen): Szene + Bogen der Trompeterin, `qwen.edit.keep_size.2` | Figur sauber eingefuegt, Buehne/Licht/vorhandene Puppen unveraendert (64 s) |
| ... naechster Schritt Schlagzeugerin | nur halb sichtbar hinter dem Trompeter, Position ungenau (59 s) -> Platz im Prompt genau beschreiben ("hinten links, Schlagzeug sichtbar") |
| Szenenkontinuitaet: Szene als 3. Referenz, "Halbtotale" und "Nahaufnahme" | Buehne (Vorhaenge, Verstaerker, Poster, Drums) konstant; **Einstellungsgroesse wird kaum befolgt** (Nahaufnahme = gleiche Einstellung, nur anderes Licht) |
| Mund offen (Kade, Qwen, aus freigegebenem Portrait) | sehr gut: lautes Growl, Zaehne sichtbar, Rest identisch -> brauchbar als Lipsync-/Mund-Referenz (44 s) |
| Engine-Vergleich Kade (3 Seeds je Engine, gleicher Prompt, Metrik gegen freigegebene Bilder) | Qwen 0,89 / 9B 0,70 / FLUX 4B 0,66. **Nicht direkt vergleichbar:** Qwen lieferte keinen Ganzkoerper, sondern Halbkoerper mit grossem Gesicht (260 px gegen 130-160 px); kleine Gesichter senken den Wert. 9B >= 4B bei gleicher Gesichtsgroesse. |
Erkenntnisse: Qwen folgt Framing-Angaben ("full body", "close-up") schlecht und uebernimmt den Bildausschnitt der Referenz; fuer Einstellungsgroessen Kamera-LoRA (Distanz-Parameter) oder Zuschneiden + Refinement nutzen. Metrik immer bei gleicher Gesichtsgroesse vergleichen.

### Kamera-LoRA, Ganzkoerper, Puppe, Outfit-Tausch, Lichtreferenz (2026-11-29)
| Test | Ergebnis |
|---|---|
| Kamera-LoRA auf Puppen-Szene: "close-up" / "wide shot" | **funktioniert:** Close-up zoomt deutlich, Wide zeigt die ganze Buehne samt Zuschauerreihen (Szene bleibt konstant) -> loest die Einstellungsgroessen-Frage |
| Qwen "full body" mit Ganzkoerper-Referenz zuerst (3 Seeds) | Ganzkoerper wird nun geliefert (Reihenfolge der Referenzen steuert den Ausschnitt) |
| Kade als Holzpuppe im Stil der Reggae-Puppen (Qwen, Portrait + Puppenbogen) | Merkmale bleiben (Kopf-Tattoo, Zopfbart, Sonnenbrille, Arm-Tattoos, Shirt), wirkt aber eher wie glaenzende Vinyl-Figur als Holz-Marionette |
| Outfit-Tausch per `qwen.segment_swap` (BURNCIRCUIT-Shirt aus Kostuem-Bild) | Shirt uebernommen; **weicher Unschaerfe-Hof** um die Maske (Bartbereich/Schultern) sichtbar -> Maske kleiner/Feder anpassen |
| Lichtreferenz (Rolle `lighting`, orangefarbener Dunst + Leuchtroehren) auf Kade | sehr gut: Lichtstimmung uebernommen, Kade scharf und erkennbar |

### Outfit-Tausch: Varianten im Vergleich (2026-11-29, Quelle: 9B-Realismusbild von Kade, Outfit-Referenz: BURNCIRCUIT-Kostuem)
| Variante | Aenderung ausserhalb des Shirts (mittl. Pixelabweichung) | Gesichtsaehnlichkeit zur Quelle | Beurteilung |
|---|---|---|---|
| V1 Segment-Swap, enge Maske (Grow 3, Blur 3) | 0,0 | 0,99 | Hof weg, aber Shirt bleibt aermellos/kastenfoermig (Maske folgt der alten Form), harte Kanten an Hals/Schultern |
| V2 wie V1, Maske minus "face and beard" | 0,0 | 0,99 | wie V1 |
| **V3 Klein 9B Komplett-Edit** (Foto + Outfit-Ref, "keep everything else unchanged") | 18 | **0,93** | **am besten**: kurze Aermel, natuerlicher Sitz, Logo/Zopf stimmen, Stulpen/Hose bleiben; Bild wird leicht neu gerendert |
| V4 Qwen Komplett-Edit (`qwen.edit.keep_size.2`) | 30 | 0,46 | schlecht: uebernimmt komplettes Outfit (Shorts, Socken, Sonnenbrille), Gesicht driftet |
Empfehlung: Outfit-Tausch mit **9B-Edit** (`flux2_9b.multiref.2`, Quellbild zuerst, Outfit-Referenz danach, Prompt "Replace ... Keep everything else unchanged: face, ..."). Segment-Swap nur, wenn Pixel ausserhalb der Maske unveraendert bleiben muessen und die Schnittform gleich bleibt (Objekte wie Instrumente). Qwen-Komplett-Edit fuer Outfits meiden.

### Video-07-Referenzbilder aus der Planung, lokal erzeugt (2026-11-29, Projekt `video07-refs`)
| Planung | Engine | Ergebnis | Zeit |
|---|---|---|---|
| 1.6 LOC-B Parkplatz (ohne Auto) | 4B / 9B im Vergleich | beide gut; 9B sauberer (Mast mit Solar-Kennzeichenkamera, zwei Lichtquellen, nasser Asphalt), 4B unruhiger | 18 s / 31 s |
| 2.1 Auto aussen (Ref: LOC-B) | 9B | **sehr gut:** mattschwarz, rote Beifahrertür, im richtigen Parkplatz | 36 s |
| 2.4 Auto innen (Ref: Auto aussen) | 9B | **sehr gut:** Duftbaum, Kassettenradio mit Kabel, hängender Dachhimmel, Graffiti draussen | 37 s |
| 3.8 Megafon, 3.12 Red Cups (4:3) | 9B | gut | 28-33 s |
| 3.10 Flock-Kamera am Mast (Ref: LOC-B) | 9B | gut: gleicher Ort und Licht | 40 s |
| 4.1.2 Jessy draussen mit Jacke (3 Refs) | 9B | **sehr gut:** rote Rennjacke, Shirt RUST ANGELS (teilweise von Jacke verdeckt) | 57 s |
| 4.1.5 Jessy Mund offen (4 Refs, 3:4) | 9B | **sehr gut** als Lipsync-Referenz; Ausschnitt Ganzkoerper statt Portrait | 64 s |
Die Kette der Planung (Set -> Auto aussen -> Auto innen) funktioniert lokal; die Gemini-Prompts liessen sich mit "Image N shows ..." als Praefix praktisch unveraendert nutzen. Neue Formate 4:3 und 3:4 im Studio (`formats.py`). Nicht-geprueft: Lesbarkeit aller Texte/Logos, Abgleich mit Abnahmekriterien der Planung (siehe `ABNAHME-REFERENZBILDER` auf dem NAS).

### Weitere lokale Bildmodelle (alte Installation, 2026-11-29; Workflows nach den ComfyUI-Templates)
| Modell | Test | Ergebnis | Zeit |
|---|---|---|---|
| **Krea 2 Turbo** (int8, Text-zu-Bild, 8 Schritte, Encoder qwen3vl_4b) | LOC-B-Prompt der Planung | stimmungsvoll und fotografisch, aber freier/anderes Layout als Klein 9B | 84 s |
| Krea 2 Turbo | Schnappschuss "bald tattooed man with bass" (nur Text) | sehr fotografisch; **keine Figurtreue** (erfundenes Gesichts-Tattoo, Selfie-Ausschnitt) | 51 s |
| **OmniGen2** (fp16, 2 Referenzen, 20 Schritte, DualCFG) | Kade + Bass auf Dach | Sonnenbrille/Bart/Kopf-Tattoo grob erkannt, **Zopf fehlt**, Identitaet schwaecher als Qwen/9B | 172 s |
| **Flux.1 Kontext Dev** (fp8, Quelle + Outfit-Referenz gestitcht) | Outfit-Tausch BURNCIRCUIT | veraendert nur das Shirt (Gesicht/Stulpen/Hose bleiben), **behaelt aermellosen Schnitt**; Ergebnis = gestitchtes Bild (Haelfte nutzen) | 110 s |
Einschaetzung: keines schlaegt Klein 9B oder Qwen fuer unsere Faelle; Krea 2 Turbo evtl. fuer reine Orts-/Stimmungsbilder ohne Personen. Flux.1 Fill bleibt Inpainting (nicht erneut getestet). Workflows liegen noch nicht im Repo.

### Puppen-Version der Video-07-Planung (2026-11-29; Generator `scripts/make_puppet_plan.py`)
Aus `REFERENZBILD-PROMPTS.md` wird eine Puppen-Fassung erzeugt (59 Abschnitte: 16 Sets, 15 Requisiten, 26 Kostueme, 2 Gruppen; IDs/Reihenfolge wie im Original). Sets -> handgebaute Miniatur-Kulissen, Requisiten -> puppengrosse Props, Figuren -> Marionetten (Charakterbogen als Referenz). Zuordnung Band->Puppe nach Instrument (Jessy->Rasta-Saengerin, Kade->Bassist, Rei->Gitarrist, Aleksi->Moxxaro, Marcus->Schlagzeugerin; im Skript aenderbar). Ausgabe und erzeugte Bilder liegen lokal unter `studio_data/video07-puppen/` (nicht im Repo, Projektmaterial).
Probelauf (13 Bilder): 
| Typ | Engine | Ergebnis |
|---|---|---|
| 5 Kostuem-Figuren (Ganzkoerper drinnen, 9:16, 1 Charakterbogen) | Qwen | **sehr gut:** alle Logos stimmen (RUST ANGELS, BURNCIRCUIT, TAPE CAT mit Kassette, LOWBIT RECORDS, STATIC 07), Zubehoer (Beanie, Ohrstoepsel, Cap, Sweatband); Qwen setzt Schrift auf Puppen besser um als auf Menschen. Mangel: bei Rei Reste der Bogen-Beschriftung am Bildrand |
| 2 Mund-offen-Bilder (Jessy, Kade; Bogen + Ganzkoerper-Kostuem) | Qwen | sehr gut als Lipsync-Referenz, Stil und Outfit bleiben |
| Sets LOC-A (Totale, Couch), LOC-B, Auto aussen | 9B | **sehr gut:** Miniatur-Look (Tilt-Shift, winzige Requisiten), Kette konsistent (Couch-Wand passt zum Proberaum, Auto steht im selben Parkplatz) |
| Requisiten Megafon, Red Cups | 9B | gut, wirken aber wie echte Makrofotos ("puppengross" wird schwach umgesetzt) |
Erkenntnisse: Ein Stilwechsel gelingt durch Austausch des Stil-Schwanzes im Prompt plus Charakterbogen als Referenz; Sets und Figuren aus zwei Engines (9B/Qwen) passen stilistisch zusammen; fuer Requisiten ggf. "tiny scale, macro photo of a miniature" staerker betonen; Bogen-Ausschnitte duerfen keine Beschriftungs-Schilder enthalten.

### MiniMax H3 Image (2026-11-29; `Comfy-Org/MiniMax-H3-Image`, INT8 ConvRot 19,5 GiB + Image-VAE 1,1 GiB; Text-Encoder aus der alten Installation, `comfy-kitchen` vorhanden)
| Test | Ergebnis | Zeit |
|---|---|---|
| Kade + Bass + Dach-Ort (3 Refs, 1344x768, Realismus-Prompt) | **sehr gut:** nur Kade im Bild, Backsteinmauer + Skyline im Dunst, 5-Saiter matt/abgeschabt, Tattoos/Zopf/Brille erhalten; Gesichtsaehnlichkeit 0,58-0,60 (wie 9B) | 227 s |
| Outfit-Tausch BURNCIRCUIT (Quelle + Outfit-Ref, 768x1344) | **sehr gut:** kurze Aermel, Logo, Stulpen/Hose/Wand bleiben; Gesicht 0,77 zur Quelle (9B: 0,93) | 186 s |
| Fuenf Puppen mit **5** Referenzen | **Speicherfehler** (8 GB VRAM, auch mit 0,15 MP je Referenz und `--lowvram`): Grenze der 8-GB-Karte | - |
| Band-Gruppenbild 4.6.1 (Puppen) mit **4** Refs + Text fuer die 5. Figur (1344x768) | **sehr gut:** fuenf Puppen, die vier mit Referenz originalgetreu (Outfits/Logos), die fuenfte (Moxxaro) nur aus der Textbeschreibung | 280 s |
Einordnung: H3 Image ist fuer **Referenz-Szenen mit Ort und mehreren Figuren** das staerkste getestete Modell (Ortstreue, Gruppen), aber 4-5x langsamer als Klein 9B (186-280 s statt ca. 50 s) und auf 8 GB auf 4 Referenzen begrenzt (die 5070 Ti mit 16 GB sollte mehr schaffen, ungetestet). Groessen muessen durch 32 teilbar sein (Studio erzwingt `hd`). Lizenz: MiniMax H3 Community License pruefen (Berichte nennen Gebietseinschraenkungen). Im Studio: `engine h3image`, Workflows `workflows/h3/*`, Prompt-Verweise als `<Picture n>`.

### Band-Version der Planung: restliche Sets/Requisiten (23 von 24 Bildern, Klein 9B, 2026-11-29)
Konsistenz ueber die Serie gut: LOC-A (4 Wandansichten) zeigt dieselbe Einrichtung, LOC-B (Container, Stahltuer, Zaun) denselben Parkplatz, das Auto in allen Ansichten (auch unter der Plane); Requisiten gelungen (Skateboard mit TAPE-CAT-Kassette, Booklet "Signal Lost"). Auffaellig: 3.4 (CD-R, Format 1:1) scheiterte zunaechst, weil das Format fehlte (jetzt ergaenzt); das Bild hat Handschrift-Fehler in Zeile 2 ("KIIILED THE MP3", "iPHONE" fehlt) -> Text per Inpainting/Wiederholung korrigieren.
