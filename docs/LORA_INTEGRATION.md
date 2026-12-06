# LoRA-Verwaltung: Integrationsvorschlag (Entwurf, 2026-12-06)

Status: **umgesetzt am 2026-12-06** (Schritte 1-4 und Pose-Eintrag, siehe `docs/architecture.md` und `PROJECT_STATUS.md`); Schritt 5 (Migration der LORA-Workflows) am 2026-12-06 nach Freigabe ebenfalls umgesetzt (5 Workflows; Manifest-Felder `slot.required`/`slot.default`). Urspruenglich Vorschlag. Grundlage: `docs/LORA_INVENTAR.md`, Notizzettel 2026-12-05 (`docs/IDEEN_SAMMLUNG.md`).
Verbindliche Entscheidungen bleiben: kein LoRA-Training, Civitai-LoRAs und Klein 9B nur privat/nicht kommerziell, keine stillen Downloads.

## 1. Ist-Stand (Architekturpruefung)
- Workflows sind JSON-Vorlagen mit Platzhaltern (`{{LORA}}`, `{{STRENGTH}}`); `WorkflowSpec.render` ersetzt sie (`workflows.py`). Feste LoRAs stehen im JSON.
- Nur 6 Workflows haben `LORA`/`STRENGTH` als Variable (je genau **eine** LoRA); Mehrfach-LoRA gibt es nur fest verdrahtet (z. B. HighDetail + RealSkin je 0,7).
- Protokoll: `engine.py` schreibt je Bild `meta` mit `models` (Modelldateien des Workflows), `vars` (u. a. LORA/STRENGTH), Seed, Prompt, Referenz-Hashes. **Fehlt:** LoRA-Hashes, Trigger, Lizenz, Reihenfolge/Staerke bei Mehrfach-LoRA, Node-Versionen.
- `workflows/models_catalog.json` kennt Datei, Quelle, Lizenz, Download-Hinweis, aber kein Basismodell-/Trigger-/Staerke-Feld.

## 2. Verwaltung: `workflows/lora_catalog.json` (neu, versioniert, eine Quelle)
Erweiterung des bestehenden Katalogs statt zweiter Datenbank (keine parallelen Systeme). Pro LoRA:

| Feld | Inhalt |
|---|---|
| `file` | Pfad relativ zu `loras/` (Primaerschluessel) |
| `base` | `qwen_image_edit_2511`, `qwen_image_2`, `flux2_klein_4b`, `flux2_klein_9b`, `krea2`, `h3_image`, `h3_video`, `ltx23`, `wan22` |
| `base_quant` | getestete Basis-Quantisierung (z. B. Klein 9B Q8, Qwen Q5_K_M) |
| `type` | `style`, `identity`, `camera`, `outfit`, `swap`, `speed`, `detail`, `slider`, `video` |
| `trigger` | Trigger-Text (Pflicht fuer Stil-LoRAs) |
| `strength` | `default`, `min`, `max`, `tested` |
| `license`, `commercial` | Lizenzname, `true/false/unknown`; **Standard unknown = gesperrt fuer kommerziell** |
| `source`, `sha256` | URL, Hash (einmalig berechnet, nicht bei jedem Start) |
| `conflicts`, `notes` | z. B. nicht mit Speed-LoRA, Verweis auf Eintrag in `modelltests.md` |
| `test_status` | `getestet`, `ungetestet`, `nicht_geeignet` + Datum |
| `content` | `neutral` / `person` (benannte Personen: nur nach `CONTENT_POLICY.md`) |

Automatische Vorbefuellung: `scripts/lora_inventory.py` (Header: `ss_base_model_version`, `base_model`, Rang, Groesse) liefert Basis-Vorschlag; alles andere pflegt der Benutzer/Claude manuell. Neue Dateien im Ordner ohne Katalogeintrag erscheinen als "unbekannt, nicht freigegeben".

## 3. Auswahl mehrerer LoRAs mit Staerke
- Neue Variable `LORAS` (Liste `[{{file, strength, enabled}}]`) statt je einem festen Platzhalter. Umsetzung ohne neue Nodes: `engine` fuegt beim Rendern eine **Kette von `LoraLoaderModelOnly`** (Flux/Qwen/Krea/H3 nutzen nur Modell-LoRA) zwischen Modell-Loader und Sampler ein, hinter den festen Workflow-LoRAs (Speed-LoRA zuerst, Stil danach). Manifest-Feld `lora_slot: {{"after_node": "<id>", "max": 3}}` je Workflow; Workflows ohne Slot zeigen keine Auswahl.
- UI (Seite Erzeugen, ausklappbar "LoRAs"): Liste nur **kompatibler** LoRAs (`base` == Engine des Workflows), je Zeile Ein/Aus, Staerke-Regler (Default/min/max aus Katalog), Trigger-Hinweis mit Button "in Prompt einfuegen" (nie stillschweigend), Warnung bei `conflicts`, Lizenzabzeichen (rot bei nicht kommerziell, wenn Projekt als kommerziell markiert).
- Grenzen: max. 3 LoRAs (8-GB-VRAM, jede grosse LoRA kostet Zeit/Speicher; H3-Fast 2 GB); Staerke Summe nur als Warnung ab >2,0.
- Preflight erweitert `Engine.preflight`: Datei vorhanden, Basis passt, nicht `nicht_geeignet`, Lizenz/Content-Regel erfuellt.

## 4. Protokoll pro Generierung
`meta["loras"]` je Bild: `[{{file, sha256, strength, trigger_used, base, license, order, source: "workflow"|"user"}}]` (feste Workflow-LoRAs mit `source: workflow`),
dazu `lora_catalog_version`, Basis-Modelldatei samt Quantisierung, ComfyUI-Version und Version genutzter Custom-Nodes (aus `/system_stats` bzw. Node-Ordner), Prompt-Assistent-Version, Ollama-Modell (falls genutzt). Anzeige in der Karte (`INFO_FIELDS` um `loras` ersetzen: Liste statt String, `cards.py` entfaellt die Namensraterei). Bestehende Protokolle bleiben gueltig (Feld optional).

## 5. ComfyUI-Lora-Manager (willmiao) – Bewertung
Recherche (nur gelesen, nichts installiert): Custom-Node + Weboberflaeche; Civitai-Download/-Metadaten (API-Key), Vorschaubilder, Trigger-Woerter, Recipes (gespeicherte Kombinationen), Lizenz-Icons, eigene Loader-/Stacker-Nodes. Lizenz im Repo nicht aus den Suchtreffern ersichtlich (**vor Einsatz LICENSE pruefen**).
Einschaetzung:
- **Dagegen (Standard):** zweite Oberflaeche und zweiter Katalog neben dem Studio (verstoesst gegen "keine parallelen Systeme"); eigene Loader-Nodes statt der nativen `LoraLoaderModelOnly` machen Studio-Workflows von einer Custom-Node abhaengig (Update-Risiko, Windows-Paritaet); Civitai-API-Key und Netzzugriff widersprechen "keine stillen Downloads".
- **Dafuer:** Trigger-/Vorschau-Metadaten von Civitai ohne Handarbeit; Recipes.
- **Empfehlung:** nicht installieren. Metadaten (Trigger, Lizenz, Vorschau) per eigenem Import-Skript aus Modellseiten/Safetensors-Header uebernehmen, nach Freigabe je LoRA. Falls der Benutzer es dennoch will: erst Code-Pruefung (Netz/Shell), nur in der Studio-Installation, mit Freigabe.

## 6. Umsetzungsreihenfolge (jeweils eigene Freigabe)
1. `lora_catalog.json` + Loader + Test (Katalog gegen vorhandene Dateien, Basis-Pruefung) – ohne UI.
2. Protokoll `meta["loras"]` (nur Lesen/Schreiben, kein Verhalten geaendert).
3. LORAS-Slot im Engine/Manifest (ein Workflow pro Basis als Pilot, z. B. `flux2_9b.lora_t2i.0`, `krea2.lora_t2i.0`).
4. UI-Auswahl, dann Einzel-/Multi-LoRA-Vergleichstest mit Gesichtsmetrik (Notiz, Schritt 4–5).
5. Migration der 6 `LORA`-Workflows auf `LORAS`.
