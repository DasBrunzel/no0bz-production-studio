// Text-zu-Bild-Modelle fuer Requisit, Ort und den T2I-Generator.
// Je Modell: `plain` = bewaehrter Workflow ohne frei gewaehlte LoRA (darf fehlen), `lora` = Workflow mit LoRA-Slot.
// Ohne aktive LoRA laeuft `plain` (falls vorhanden), sonst `lora`. Die LoRA-Liste kommt immer vom `lora`-Workflow,
// der Server zeigt dort nur LoRAs der passenden Basis (lora_slot.base).
import { usable } from "./labels.js";

export const T2I_MODELS = [
  { id: "flux2_9b", label: "FLUX.2 Klein 9B (fotografisch)", plain: "flux2_9b.text_to_image", lora: "flux2_9b.lora_t2i.0",
    hint: "Ohne eigene LoRA: feste LoRAs RealSkin + HighDetail. Mit eigener LoRA: nur HighDetail fest. Nicht-kommerzielle Lizenz." },
  { id: "flux2", label: "FLUX.2 Klein 4B (schnell)", plain: "flux2.text_to_image", lora: "flux2.lora_t2i.0", hint: "" },
  { id: "krea2", label: "Krea 2 Turbo", plain: null, lora: "krea2.lora_t2i.0", hint: "Experimentell. Stil-LoRAs mit Trigger am Ende des Prompts." },
  { id: "krea2_raw", label: "Krea 2 Raw (ohne Turbo, langsam)", plain: "krea2_raw.text_to_image", lora: "krea2_raw.text_to_image",
    hint: "Experimentell. Grundmodell mit 52 Schritten, deutlich langsamer als Turbo, höchstens 1024 px je Seite. Stil-LoRAs mit Trigger am Ende des Prompts. Krea 2 Community License." },
  { id: "krea2_anime", label: "Krea 2 Anime (Bartablo Voltage)", plain: "krea2_anime.text_to_image", lora: "krea2_anime.text_to_image",
    hint: "Experimentell. Krea-2-Turbo-Fine-Tune für Cel-Shading-Anime, klare Konturen und Nachtszenen; schnell wie Turbo. Anime-Look nur, wenn der Prompt ihn verlangt (z. B. „anime illustration“), „photo“ bleibt fotografisch. Krea-2-LoRAs wählbar. Nur privat (Civitai-Modell)." },
  { id: "sdxl", label: "NoobAI-XL (SDXL, Anime/Comic)", plain: null, lora: "sdxl.noobai.t2i.1",
    hint: "Experimentell. Prompt am besten als Tag-Liste, z. B. „lantern, brass, masterpiece, best quality“." },
  { id: "h3image", label: "MiniMax H3 Image (fotografisch)", plain: "h3image.text_to_image", lora: null,
    hint: "Experimentell. Keine frei wählbaren LoRAs. Erster Lauf lädt das Modell (ca. 45 s), danach wenige Sekunden. MiniMax H3 Community License." },
];

const find = (workflows, id) => (id ? workflows.find((w) => w.id === id && usable(w)) : undefined);

/** Modelle, fuer die mindestens ein Workflow verfuegbar ist, mit aufgeloesten Workflow-Objekten. */
export function availableModels(workflows) {
  return T2I_MODELS.map((m) => ({ ...m, plainWf: find(workflows, m.plain), loraWf: find(workflows, m.lora) }))
    .filter((m) => m.plainWf || m.loraWf);
}

/** Workflow fuer den Auftrag: mit aktiver LoRA der LoRA-Workflow, sonst der normale (falls vorhanden). */
export function pickWorkflow(model, loras) {
  if (!model) return undefined;
  const anyOn = loras.some((l) => l.enabled);
  return anyOn ? model.loraWf : model.plainWf || model.loraWf;
}
