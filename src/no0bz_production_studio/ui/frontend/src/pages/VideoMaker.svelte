<script>
  // Video erzeugen: Referenzbilder + optional Musik (Audio-Referenz) + bis zu 3 Referenzvideos -> Clip (MiniMax H3 Ref2VA, optional LTX/RIFE/VSR).
  import { onMount } from "svelte";
  import { api, post, refImage } from "@lib/api.js";
  import { usable } from "@lib/labels.js";
  import { store, form, watch, loadRefs, loadCards } from "@lib/store.svelte.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@ui/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Page from "../ui/Page.svelte";
  import Section from "../ui/Section.svelte";
  import Select from "../ui/Select.svelte";
  import Textarea from "../ui/Textarea.svelte";
  import JobPanel from "../generate/JobPanel.svelte";
  import RefPicker from "../generate/RefPicker.svelte";

  const LENGTHS = [[124, "5 s"], [192, "8 s"], [243, "10 s"], [294, "12 s"], [328, "13,7 s"], [362, "15 s"]];
  const MODES = {
    base: ["Basis", "nur Referenz-zu-Video, 24 Bilder/s, bis 15 s, am schnellsten"],
    hd: ["HD", "dazu LTX-Upscaler (doppelte Größe), bis 12 s"],
  };
  const SIZES = { landscape: [640, 352, "Querformat 640 × 352"], portrait: [352, 640, "Hochformat 352 × 640"] };

  let picking = $state(false);
  let scene = $state("");
  let audioFiles = $state.raw([]);
  let videoFiles = $state.raw([]);
  let audio = $state("");
  let videos = $state([]);
  let videoSecs = $state(12);
  let frames = $state(124);
  let mode = $state("base");
  let orient = $state("landscape");
  let name = $state("clip");
  let seed = $state("");
  let busy = $state(false);
  let uploading = $state("");

  // LTX Ingredients: 2 bis 4 gewählte Bilder -> Referenzbogen -> Clip (Workflow ltx.ingredients.N)
  const ING_LENGTHS = [[49, "2 s"], [73, "3 s"], [97, "4 s"]];
  const ING_SIZES = { landscape: [768, 448, "Querformat 768 × 448"], portrait: [448, 768, "Hochformat 448 × 768"] };
  let ingCharacter = $state("");
  let ingScene = $state("");
  let ingFrames = $state(73);
  let ingOrient = $state("landscape");
  let ingName = $state("bogen_clip");
  let ingSeed = $state("");

  // H3 Style Transfer: ein Stilbild (genau ein Bild oben) + Inhalt -> Clip im Stil des Bildes (Workflow h3.style_transfer.1, getestet bei 672 x 384)
  const STY_LENGTHS = [[73, "3 s"], [124, "5 s"]];
  const STY_SIZES = { landscape: [672, 384, "Querformat 672 × 384"], portrait: [384, 672, "Hochformat 384 × 672"] };
  let styWords = $state("");
  let styContent = $state("");
  let styFrames = $state(73);
  let styOrient = $state("landscape");
  let styName = $state("stil_clip");
  let stySeed = $state("");

  // Bilder aus einer Charakterkarte vorschlagen (freigegebenes Referenzpaket: zwei Nahaufnahmen + Oberkörper)
  let sugKey = $state("");
  let sugBusy = $state(false);
  const sugCards = $derived((store.cards || []).filter((c) => c.category === "Charakter" || c.category === undefined));
  async function suggestFromCard() {
    sugBusy = true;
    try {
      const r = await post("/api/character/ingredients-suggest", { key: sugKey });
      await loadRefs();
      form.refs.splice(0, form.refs.length, ...r.refs.map((x) => ({ id: x.id, name: x.label, role: "character", label: "" })));
      toast(`${r.refs.length} Bilder vorgeschlagen (neuer Ordner „${r.folder}“ in der Karte). Reihenfolge und Auswahl oben änderbar.`);
    } catch (e) {
      fail(e);
    }
    sugBusy = false;
  }
  onMount(() => { if (!store.cardsLoaded) loadCards().catch(() => {}); });

  const n = $derived(form.refs.length);
  const ingWf = $derived(store.workflows.find((w) => w.id === `ltx.ingredients.${n}`));
  const ingProblem = $derived(
    n < 2 || n > 4 ? "Für den Referenzbogen 2 bis 4 Bilder oben wählen (am besten zwei Nahaufnahmen und ein bis zwei Oberkörper)." : !ingWf ? `Workflow ltx.ingredients.${n} fehlt (Studio neu starten?).`
      : !usable(ingWf) ? `ltx.ingredients.${n}: ${ingWf.reason || "nicht verfügbar"}` : !ingScene.trim() ? "Szene fehlt." : ""
  );
  let dbClip = $state("");
  let dbPrompt = $state("");
  let dbName = $state("");
  let dbSeed = $state("");
  const dbWf = $derived(store.workflows.find((w) => w.id === "ltx.deblur.1"));
  const dbProblem = $derived(
    !dbWf ? "Workflow ltx.deblur.1 fehlt (Studio neu starten?)." : !usable(dbWf) ? `ltx.deblur.1: ${dbWf.reason || "nicht verfügbar"}` : !(dbClip || postClip) ? "Keinen Clip gewählt." : !dbPrompt.trim() ? "Szenenbeschreibung fehlt." : ""
  );
  async function startDeblur() {
    busy = true;
    try {
      const src = dbClip || postClip;
      const base = (clips.find((c) => c.path === src)?.name || "clip").replace(/_v\d+\.png$/, "");
      const r = await post("/api/generate", { scene: `${dbPrompt.trim().replace(/[.,\s]+$/, "")}, sharp focus, crisp detail`, refs: [], fmt: "16:9", engine: "ltx", workflow_id: "ltx.deblur.1",
        project: "video", name: dbName.trim() || `${base}_scharf`, seed: dbSeed === "" ? null : Number(dbSeed), count: 1, raw_prompt: true, module: "video", source: src });
      toast(r.state === "queued" ? `In der Warteschlange auf Platz ${r.position}.` : "Schärfen gestartet.");
      await watch();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  const styWf = $derived(store.workflows.find((w) => w.id === "h3.style_transfer.1"));
  const styProblem = $derived(
    n !== 1 ? "Für den Stil-Clip genau ein Stilbild oben wählen." : !styWf ? "Workflow h3.style_transfer.1 fehlt (Studio neu starten?)."
      : !usable(styWf) ? `h3.style_transfer.1: ${styWf.reason || "nicht verfügbar"}` : !styWords.trim() ? "Stil-Stichworte fehlen." : !styContent.trim() ? "Inhaltsbeschreibung fehlt." : ""
  );
  const known = $derived(new Map(store.refs.map((r) => [r.id, r])));
  const maxFrames = $derived(mode === "hd" ? 294 : 362);
  const tooLong = $derived(frames > maxFrames);
  const wfId = $derived(`h3.ref2video_${mode}_a.${n}`);
  const workflow = $derived(store.workflows.find((w) => w.id === wfId));
  const running = $derived(store.job.state === "running");
  const problem = $derived(
    n < 1 ? "Mindestens ein Referenzbild wählen." : n > 9 ? "Höchstens 9 Referenzbilder." : !workflow ? `Workflow ${wfId} fehlt (Studio neu starten?).`
      : !usable(workflow) ? `${wfId}: ${workflow.reason || "nicht verfügbar"}` : tooLong ? `„${MODES[mode][0]}“ geht auf 8 GB nur bis 12 s (sonst läuft der Arbeitsspeicher voll). Länge verkürzen oder einen einfacheren Ablauf wählen.`
        : !scene.trim() ? "Beschreibung fehlt." : ""
  );
  // Tags, die der Prompt nutzen sollte (Hinweis)
  const tags = $derived([
    ...Array.from({ length: n }, (_, i) => `<Picture ${i + 1}>`),
    ...videos.map((_, i) => `<Video ${i + 1}>`),
    ...(audio ? ["<Audio 1>"] : []),
  ]);
  const missing = $derived(tags.filter((t) => !scene.includes(t)));

  async function loadFiles() {
    try {
      audioFiles = (await api("/api/audio")).files;
      videoFiles = (await api("/api/video")).files;
    } catch {
      /* Server kennt die Endpunkte noch nicht: Listen bleiben leer */
    }
  }
  onMount(loadFiles);

  async function upload(kind, input) {
    const file = input.files?.[0];
    input.value = "";
    if (!file) return;
    uploading = kind;
    try {
      const r = await api(`/api/${kind}/upload?filename=${encodeURIComponent(file.name)}`, { method: "POST", body: file });
      await loadFiles();
      if (kind === "audio") audio = r.name;
      else if (videos.length < 3) videos = [...videos, r.name];
      toast(`„${r.name}“ hochgeladen.`);
    } catch (e) {
      fail(e);
    }
    uploading = "";
  }
  function addVideo(v) {
    if (v && !videos.includes(v) && videos.length < 3) videos = [...videos, v];
  }
  function move(i, by) {
    const [r] = form.refs.splice(i, 1);
    form.refs.splice(i + by, 0, r);
  }
  function skeleton() {
    const pics = form.refs.map((r, i) => `<Subject ${i + 1}> is ${r.label || r.name} (<Picture ${i + 1}>).`).join("\n");
    const vid = videos.map((_, i) => `<Video ${i + 1}> is the motion reference: its movement is transferred to <Subject 1>.`).join("\n");
    const aud = audio ? "<Audio 1> is the music of the clip." : "";
    scene = `subject_definitions:\n${[pics, vid, aud].filter(Boolean).join("\n")}\n\nsummary:\n[reference generation] \n\ndetailed_description:\n`;
  }
  let clips = $state.raw([]);
  let postClip = $state("");
  async function loadClips() {
    try {
      clips = (await api("/api/results")).filter((r) => r.video && r.project === "video" && !r.workflow.startsWith("video.post"));
      if (!postClip && clips.length) postClip = clips[0].path;
      if (!dbClip && clips.length) dbClip = clips[0].path;
    } catch {
      /* ältere Server kennen die Liste nicht */
    }
  }
  onMount(loadClips);
  async function startPost() {
    busy = true;
    try {
      const r = await post("/api/generate", { scene: "Nachbearbeitung", refs: [], fmt: "16:9", engine: "h3image", workflow_id: "video.post_full.1", project: "video",
        name: (clips.find((c) => c.path === postClip)?.name || "clip").replace(/_v\d+\.png$/, "") + "_48fps", count: 1, raw_prompt: true, module: "video", source: postClip });
      toast(r.state === "queued" ? `In der Warteschlange auf Platz ${r.position}.` : "Nachbearbeitung gestartet.");
      await watch();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  async function startStyle() {
    busy = true;
    try {
      const [w, h] = STY_SIZES[styOrient];
      // Der Trigger der LoRA steht fest im Workflow; hier nur Stil-Stichworte und Inhalt im H3-Format.
      const prompt = `${styWords.trim()}\nintegrated_multimodal_description: ${styContent.trim()}`;
      const r = await post("/api/generate", {
        scene: prompt, refs: form.refs.map((r) => ({ id: r.id, role: r.role, name: r.label })), fmt: "16:9", engine: "h3image", workflow_id: "h3.style_transfer.1",
        project: "video", name: styName.trim() || "stil_clip", seed: stySeed === "" ? null : Number(stySeed), count: 1, raw_prompt: true, module: "video",
        vars: { VID_W: w, VID_H: h, FRAMES: styFrames },
      });
      toast(r.state === "queued" ? `In der Warteschlange auf Platz ${r.position}.` : "Auftrag gestartet.");
      await watch();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  async function startIngredients() {
    busy = true;
    try {
      const [w, h] = ING_SIZES[ingOrient];
      const r = await post("/api/generate", {
        scene: ingScene, refs: form.refs.map((r) => ({ id: r.id, role: r.role, name: r.label })), fmt: "16:9", engine: "ltx", workflow_id: ingWf.id,
        project: "video", name: ingName.trim() || "bogen_clip", seed: ingSeed === "" ? null : Number(ingSeed), count: 1, raw_prompt: true, module: "video",
        vars: { VID_W: w, VID_H: h, FRAMES: ingFrames, CHARACTER: ingCharacter },
      });
      toast(r.state === "queued" ? `In der Warteschlange auf Platz ${r.position}.` : "Auftrag gestartet.");
      await watch();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  async function start() {
    busy = true;
    try {
      const [w, h] = SIZES[orient];
      const body = {
        scene, refs: form.refs.map((r) => ({ id: r.id, role: r.role, name: r.label })), fmt: "16:9", engine: "h3image", workflow_id: wfId,
        project: "video", name: name.trim() || "clip", seed: seed === "" ? null : Number(seed), count: 1, raw_prompt: true, module: "video",
        vars: { VID_W: w, VID_H: h, FRAMES: frames }, audio: audio || null, videos, video_secs: videoSecs,
      };
      const r = await post("/api/generate", body);
      toast(r.state === "queued" ? `In der Warteschlange auf Platz ${r.position}.` : "Auftrag gestartet.");
      await watch();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  const small = "text-[12.5px] text-muted";
  const grid = "grid grid-cols-2 gap-3 max-md:grid-cols-1";
</script>

<Page title="Video erzeugen" max="max-w-3xl">
  <Note>Experimentell: MiniMax H3 (Lizenz: MiniMax H3 Community License, laut Civitai-Seite nicht für EU, UK, Korea, USA gewährt). Der Clip landet in der Galerie, die Freigabe bleibt bei dir.</Note>

  <Section title="Referenzbilder">
    <p class={small}>Bild 1, 2, … im Prompt als &lt;Picture n&gt;</p>
    <div class="flex flex-wrap gap-3">
      {#each form.refs as r, i (r.id)}
        <article class="flex w-36 flex-col gap-1.5">
          <div class="relative aspect-square overflow-hidden rounded-2xl border border-line bg-mat">
            {#if known.get(r.id)}<img src={refImage(r.id)} alt="" class="size-full object-cover" />{/if}
            <span class="absolute top-1 left-1 rounded-lg bg-black/70 px-1.5 text-[12.5px] text-white">{i + 1}</span>
          </div>
          <b class="truncate text-[13px] font-medium" title={r.name}>{r.name}</b>
          <div class="flex">
            <Button variant="ghost" size="icon" class="size-8" aria-label="{r.name} nach vorn" disabled={i === 0} onclick={() => move(i, -1)}><Icon name="left" size={16} /></Button>
            <Button variant="ghost" size="icon" class="size-8" aria-label="{r.name} nach hinten" disabled={i === form.refs.length - 1} onclick={() => move(i, 1)}><Icon name="right" size={16} /></Button>
            <Button variant="ghost" size="icon" class="size-8" aria-label="{r.name} entfernen" onclick={() => form.refs.splice(i, 1)}><Icon name="x" size={16} /></Button>
          </div>
        </article>
      {/each}
      {#if n < 9}
        <button type="button" class="grid aspect-square w-36 cursor-pointer place-items-center gap-1 rounded-2xl border border-dashed border-line-strong bg-transparent text-muted transition-colors hover:border-accent hover:text-fg" onclick={() => (picking = true)}><Icon name="plus" size={22} /><b class="font-medium">{n ? "Weiteres Bild" : "Referenzbild wählen"}</b></button>
      {/if}
    </div>
  </Section>

  <Section title="Musik oder Stimme (Audio-Referenz, optional)">
    <div class="flex flex-wrap items-center gap-2">
      <Select class="min-w-64" bind:value={audio} aria-label="Audio-Referenz">
        <option value="">Keine (Ton entsteht aus dem Modell)</option>
        {#each audioFiles as f (f)}<option value={f}>{f}</option>{/each}
      </Select>
      <label class="inline-flex h-10 cursor-pointer items-center gap-2 rounded-xl border border-line bg-raised px-4 font-medium transition-colors hover:border-line-strong hover:bg-hover"><Icon name="upload" size={16} />{uploading === "audio" ? "Lädt …" : "Audio hochladen"}
        <input type="file" accept=".wav,.mp3,.flac,.ogg,.m4a,audio/*" hidden onchange={(e) => upload("audio", e.currentTarget)} /></label>
    </div>
    <p class={small}>wav, mp3, flac, ogg, m4a bis 50 MB. Wird auf die Clip-Länge gekürzt. Im Prompt als &lt;Audio 1&gt;.</p>
  </Section>

  <Section title="Bewegungs-Video (Referenzvideo, optional, bis 3)">
    <div class="flex flex-wrap items-center gap-2">
      <Select class="min-w-64" onchange={(e) => { addVideo(e.currentTarget.value); e.currentTarget.value = ""; }} aria-label="Referenzvideo hinzufügen">
        <option value="">Hochgeladenes Video hinzufügen …</option>
        {#each videoFiles.filter((f) => !videos.includes(f)) as f (f)}<option value={f}>{f}</option>{/each}
      </Select>
      <label class="inline-flex h-10 cursor-pointer items-center gap-2 rounded-xl border border-line bg-raised px-4 font-medium transition-colors hover:border-line-strong hover:bg-hover"><Icon name="upload" size={16} />{uploading === "video" ? "Lädt …" : "Video hochladen"}
        <input type="file" accept=".mp4,.mov,.mkv,.webm,.m4v,video/*" hidden onchange={(e) => upload("video", e.currentTarget)} /></label>
    </div>
    {#each videos as v, i (v)}
      <div class="flex items-center gap-3"><b class="font-semibold">&lt;Video {i + 1}&gt;</b><span class="font-mono text-[12.5px] text-muted">{v}</span>
        <Button variant="ghost" size="icon" class="size-8" aria-label="{v} entfernen" onclick={() => (videos = videos.filter((x) => x !== v))}><Icon name="x" size={16} /></Button></div>
    {/each}
    {#if videos.length}
      <Field label="Referenzvideo kürzen auf (Sekunden, 2 bis 15)"><Input type="number" min="2" max="15" step="1" bind:value={videoSecs} /></Field>
    {/if}
    <p class={small}>mp4, mov, mkv, webm, m4v bis 200 MB. Wird automatisch auf 24 Bilder/s gebracht, gekürzt und verkleinert; das Original bleibt unverändert. Der Ton des Videos gehört dazu. Im Prompt als &lt;Video n&gt;.</p>
  </Section>

  <Section title="Beschreibung">
    <Textarea id="vscene" rows="10" aria-label="Beschreibung" bind:value={scene} placeholder="Im H3-Format: subject_definitions, summary, detailed_description (Englisch). Mit <Picture n>, <Video n>, <Audio 1>." />
    <div><Button variant="ghost" onclick={skeleton}>Gerüst aus den Referenzen einfügen</Button></div>
    {#if missing.length}<Note tone="warn">Im Prompt nicht erwähnt: {missing.join(", ")}</Note>{/if}
  </Section>

  <Section title="Einstellungen">
    <div class={grid}>
      <Field label="Länge">
        <Select bind:value={frames}>{#each LENGTHS as [f, l] (f)}<option value={f}>{l} ({f} Bilder)</option>{/each}</Select>
      </Field>
      <Field label="Format (Basisgröße)">
        <Select bind:value={orient}>{#each Object.entries(SIZES) as [k, v] (k)}<option value={k}>{v[2]}</option>{/each}</Select>
      </Field>
      <Field label="Ablauf">
        <Select bind:value={mode}>{#each Object.entries(MODES) as [k, v] (k)}<option value={k}>{v[0]}</option>{/each}</Select>
      </Field>
      <Field label="Name"><Input bind:value={name} /></Field>
      <Field label="Seed (leer = zufällig)"><Input type="number" min="0" bind:value={seed} /></Field>
    </div>
    <p class={small}>Selten legen sich Muster (z. B. gelbe Punktraster) über das Bild; sie hängen am Seed. Dann mit einem anderen Seed neu erzeugen.</p>
    <p class={small}>{MODES[mode][1]}.{mode !== "base" ? ` Ergebnis ${SIZES[orient][0] * 2} × ${SIZES[orient][1] * 2} Pixel.` : ""} Gemessene Laufzeiten auf 8 GB: 10 s Basis ca. 4,5 min, 12 s HD ca. 9 min; 48 Bilder/s und noch einmal doppelte Größe gibt es danach über „Clip nachbearbeiten“ (ca. 1 min).</p>
    {#if problem && (n || scene)}<Note tone="warn">{problem}</Note>{/if}
    <div><Button variant="primary" disabled={!!problem || busy} onclick={start}>{running ? "In Warteschlange legen" : "Video erzeugen"}</Button></div>
  </Section>

  <Section title="Clip aus Referenzbogen (LTX Ingredients, experimentell)">
    <p class={small}>Nimmt die oben gewählten 2 bis 4 Bilder, setzt sie zu einem Bogen im Seitenverhältnis des Clips zusammen (Originale bleiben unverändert, der Bogen wird beim Ergebnis aufbewahrt) und erzeugt daraus einen kurzen Clip mit Ton (LTX 2.3). Im Test blieben Kleidung, Haare und Tattoos stabil; die Gesichtstreue war deutlich besser, wenn die Gesichter auf dem Bogen groß waren (Nahaufnahmen wählen). Die Referenzen oben gelten für beide Abläufe; die Audio- und Video-Referenzen gelten hier nicht. Laufzeit auf 8 GB etwa 1 bis 2 Minuten. Lizenz: LTX-2 Community License.</p>
    <div class="flex flex-wrap items-end gap-2">
      <Field label="Karte (freigegebenes Referenzpaket aus dem Charakter-Editor)" class="min-w-64 flex-1">
        <Select bind:value={sugKey}><option value="">Karte wählen …</option>{#each sugCards as c (c.key)}<option value={c.key}>{c.title || c.name || c.key}</option>{/each}</Select></Field>
      <Button disabled={!sugKey || sugBusy || busy} onclick={suggestFromCard}>Bilder aus Karte vorschlagen</Button>
    </div>
    <p class={small}>Setzt die Referenzliste oben auf: Nahaufnahme frontal, Nahaufnahme Dreiviertel, Oberkörper (nur bereits freigegebene Bilder; die Zuschnitte werden als neue Dateien im Kartenordner abgelegt, das Original bleibt). Die Liste lässt sich danach ändern.</p>
    <Field label="Figur auf dem Bogen (Englisch: Haare, Gesicht, Kleidung, Besonderheiten)">
      <Textarea rows="3" bind:value={ingCharacter} placeholder="A woman with long wavy blonde hair and bangs, dark lipstick, tattoos on both forearms, a faded black oversized t-shirt." /></Field>
    <Field label="Szene (Englisch: Bild, Kamera, Licht, Ton)">
      <Textarea rows="4" bind:value={ingScene} placeholder="cinematic medium close-up of the woman from the reference sheet in a dim rehearsal room, looking into the camera, static camera, warm lamp light, quiet room tone, no speech." /></Field>
    <div class={grid}>
      <Field label="Länge">
        <Select bind:value={ingFrames}>{#each ING_LENGTHS as [f, l] (f)}<option value={f}>{l} ({f} Bilder)</option>{/each}</Select></Field>
      <Field label="Format">
        <Select bind:value={ingOrient}>{#each Object.entries(ING_SIZES) as [k, v] (k)}<option value={k}>{v[2]}</option>{/each}</Select></Field>
      <Field label="Name"><Input bind:value={ingName} /></Field>
      <Field label="Seed (leer = zufällig)"><Input type="number" min="0" bind:value={ingSeed} /></Field>
    </div>
    {#if ingProblem && (n || ingScene)}<Note tone="warn">{ingProblem}</Note>{/if}
    <div><Button variant="primary" disabled={!!ingProblem || busy} onclick={startIngredients}>{running ? "In Warteschlange legen" : "Clip aus Bogen erzeugen"}</Button></div>
  </Section>

  <Section title="Stil-Clip (H3 Style Transfer, experimentell)">
    <p class={small}>Nimmt das <b>eine</b> oben gewählte Bild als Stilvorlage (Bild 1) und erzeugt aus deiner Inhaltsbeschreibung einen kurzen Clip im Stil dieses Bildes (Style-Transfer-LoRA hinter der Turbo-LoRA, 8 Schritte, mit Ton). Wähle eine Stilvorlage, die der Figur im Inhalt <b>nicht</b> ähnelt, sonst gehen Merkmale der Vorlage in den Clip über (im Test auch Gegenstände). Die Freigabe bleibt bei dir. Im Test bei Aquarell-Stil deutlich, bei Anime-Stil kaum stärker als ohne die LoRA.</p>
    <Field label="Stil-Stichworte (Englisch)">
      <Input bind:value={styWords} placeholder="airy anime watercolor, soft washes, pale pastel colors." /></Field>
    <Field label="Inhalt (Englisch, im Format [Shot 1] …)">
      <Textarea rows="4" bind:value={styContent} placeholder="[Shot 1] A wide shot captures a young man in a red jacket walking a brown dog along a path in a sunny summer park. The camera pans to follow him." /></Field>
    <div class={grid}>
      <Field label="Länge">
        <Select bind:value={styFrames}>{#each STY_LENGTHS as [f, l] (f)}<option value={f}>{l} ({f} Bilder)</option>{/each}</Select></Field>
      <Field label="Format">
        <Select bind:value={styOrient}>{#each Object.entries(STY_SIZES) as [k, v] (k)}<option value={k}>{v[2]}</option>{/each}</Select></Field>
      <Field label="Name"><Input bind:value={styName} /></Field>
      <Field label="Seed (leer = zufällig)"><Input type="number" min="0" bind:value={stySeed} /></Field>
    </div>
    {#if styProblem && (styWords || styContent)}<Note tone="warn">{styProblem}</Note>{/if}
    <div><Button variant="primary" disabled={!!styProblem || busy} onclick={startStyle}>{running ? "In Warteschlange legen" : "Stil-Clip erzeugen"}</Button></div>
  </Section>

  <Section title="Unscharfen Clip schärfen (LTX Deblur, experimentell)">
    <p class={small}>Nimmt einen fertigen, unscharfen Clip (24 Bilder/s) aus der Galerie (Projekt „video“) und rechnet ihn mit der Deblur-LoRA neu. Größe und Länge richten sich nach dem Clip (höchstens 768 × 448 bzw. hochkant, höchstens 4 s; der Rest wird abgeschnitten). Im Test kommt etwa 40 % der Originalschärfe zurück, Gesicht und Bildaufbau bleiben, aber Details werden erfunden (kleiner Schmuck fehlt) und der Ton wird neu erzeugt. Dauert etwa 1 bis 2 Minuten, die Modelle werden vorher entladen. Das Original bleibt unverändert.</p>
    <Field label="Clip">
      <Select class="min-w-64" bind:value={dbClip} aria-label="Clip zum Schärfen" onfocus={loadClips}>
        {#each clips as c (c.path)}<option value={c.path}>{c.name.replace(".png", "")}{c.status === "approved" ? " ✓" : ""}</option>{/each}
        {#if !clips.length}<option value="">Noch kein Clip im Projekt „video“</option>{/if}
      </Select></Field>
    <Field label="Szene (Englisch: was im Clip zu sehen ist; „sharp focus, crisp detail“ wird angehängt)">
      <Textarea rows="3" bind:value={dbPrompt} placeholder="a woman with long blonde hair looks into the camera in a dim rehearsal room, warm lamp light." /></Field>
    <div class={grid}>
      <Field label="Name"><Input bind:value={dbName} placeholder="Clipname_scharf" /></Field>
      <Field label="Seed (leer = zufällig)"><Input type="number" min="0" bind:value={dbSeed} /></Field>
    </div>
    {#if dbProblem && dbPrompt}<Note tone="warn">{dbProblem}</Note>{/if}
    <div><Button variant="primary" disabled={!!dbProblem || busy} onclick={startDeblur}>{running ? "In Warteschlange legen" : "Clip schärfen"}</Button></div>
  </Section>

  <Section title="Clip nachbearbeiten (48 Bilder/s, doppelte Größe)">
    <p class={small}>Nimmt einen fertigen Clip aus der Galerie (Projekt „video“), verdoppelt die Bildrate (RIFE) und die Größe (NVIDIA RTX VSR), Ton bleibt. Dauert etwa 1 Minute, läuft als eigener Auftrag (die Modelle werden vorher entladen, sonst reicht der Arbeitsspeicher nicht). Das Original bleibt unverändert.</p>
    <div class="flex flex-wrap items-center gap-2">
      <Select class="min-w-64" bind:value={postClip} aria-label="Clip zum Nachbearbeiten" onfocus={loadClips}>
        {#each clips as c (c.path)}<option value={c.path}>{c.name.replace(".png", "")}{c.status === "approved" ? " ✓" : ""}</option>{/each}
        {#if !clips.length}<option value="">Noch kein Clip im Projekt „video“</option>{/if}
      </Select>
      <Button disabled={!postClip || busy} onclick={startPost}>{running ? "In Warteschlange legen" : "Nachbearbeiten"}</Button>
    </div>
  </Section>
  {#if store.job.state !== "idle"}<JobPanel />{/if}
</Page>

{#if picking}<RefPicker onclose={() => (picking = false)} />{/if}
