<script>
  // Video erzeugen: Referenzbilder + optional Musik (Audio-Referenz) + bis zu 3 Referenzvideos -> Clip (MiniMax H3 Ref2VA, optional LTX/RIFE/VSR).
  import { onMount } from "svelte";
  import { api, post, refImage } from "../lib/api.js";
  import { usable } from "../lib/labels.js";
  import { store, form, watch, loadRefs, loadCards } from "../lib/store.svelte.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import JobPanel from "../components/JobPanel.svelte";
  import Icon from "../components/Icon.svelte";
  import Note from "../components/Note.svelte";
  import RefPicker from "../overlays/RefPicker.svelte";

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
</script>

<header class="toolbar"><h1>Video erzeugen</h1></header>

<div class="page stack">
  <Note>Experimentell: MiniMax H3 (Lizenz: MiniMax H3 Community License, laut Civitai-Seite nicht für EU, UK, Korea, USA gewährt). Der Clip landet in der Galerie, die Freigabe bleibt bei dir.</Note>

  <section class="stack">
    <div class="row between"><h2>Referenzbilder</h2><span class="muted small">Bild 1, 2, … im Prompt als &lt;Picture n&gt;</span></div>
    <div class="refs">
      {#each form.refs as r, i (r.id)}
        <article class="ref">
          <div class="thumb">{#if known.get(r.id)}<img src={refImage(r.id)} alt="" />{/if}<span class="num">{i + 1}</span></div>
          <div class="row">
            <b title={r.name}>{r.name}</b>
            <button type="button" class="btn quiet icon" aria-label="{r.name} nach vorn" disabled={i === 0} onclick={() => move(i, -1)}><Icon name="left" size={16} /></button>
            <button type="button" class="btn quiet icon" aria-label="{r.name} nach hinten" disabled={i === form.refs.length - 1} onclick={() => move(i, 1)}><Icon name="right" size={16} /></button>
            <button type="button" class="btn quiet icon" aria-label="{r.name} entfernen" onclick={() => form.refs.splice(i, 1)}><Icon name="x" size={16} /></button>
          </div>
        </article>
      {/each}
      {#if n < 9}
        <button type="button" class="add" onclick={() => (picking = true)}><Icon name="plus" size={22} /><b>{n ? "Weiteres Bild" : "Referenzbild wählen"}</b></button>
      {/if}
    </div>
  </section>

  <section class="stack">
    <h2>Musik oder Stimme (Audio-Referenz, optional)</h2>
    <div class="row">
      <select bind:value={audio} aria-label="Audio-Referenz">
        <option value="">Keine (Ton entsteht aus dem Modell)</option>
        {#each audioFiles as f (f)}<option value={f}>{f}</option>{/each}
      </select>
      <label class="btn"><Icon name="upload" size={16} />{uploading === "audio" ? "Lädt …" : "Audio hochladen"}
        <input type="file" accept=".wav,.mp3,.flac,.ogg,.m4a,audio/*" hidden onchange={(e) => upload("audio", e.currentTarget)} /></label>
    </div>
    <p class="muted small">wav, mp3, flac, ogg, m4a bis 50 MB. Wird auf die Clip-Länge gekürzt. Im Prompt als &lt;Audio 1&gt;.</p>
  </section>

  <section class="stack">
    <h2>Bewegungs-Video (Referenzvideo, optional, bis 3)</h2>
    <div class="row">
      <select onchange={(e) => { addVideo(e.currentTarget.value); e.currentTarget.value = ""; }} aria-label="Referenzvideo hinzufügen">
        <option value="">Hochgeladenes Video hinzufügen …</option>
        {#each videoFiles.filter((f) => !videos.includes(f)) as f (f)}<option value={f}>{f}</option>{/each}
      </select>
      <label class="btn"><Icon name="upload" size={16} />{uploading === "video" ? "Lädt …" : "Video hochladen"}
        <input type="file" accept=".mp4,.mov,.mkv,.webm,.m4v,video/*" hidden onchange={(e) => upload("video", e.currentTarget)} /></label>
    </div>
    {#each videos as v, i (v)}
      <div class="row"><b>&lt;Video {i + 1}&gt;</b><span class="mono small">{v}</span>
        <button type="button" class="btn quiet icon" aria-label="{v} entfernen" onclick={() => (videos = videos.filter((x) => x !== v))}><Icon name="x" size={16} /></button></div>
    {/each}
    {#if videos.length}
      <label class="field"><span>Referenzvideo kürzen auf (Sekunden, 2 bis 15)</span><input class="input" type="number" min="2" max="15" step="1" bind:value={videoSecs} /></label>
    {/if}
    <p class="muted small">mp4, mov, mkv, webm, m4v bis 200 MB. Wird automatisch auf 24 Bilder/s gebracht, gekürzt und verkleinert; das Original bleibt unverändert. Der Ton des Videos gehört dazu. Im Prompt als &lt;Video n&gt;.</p>
  </section>

  <section class="stack">
    <h2><label for="vscene">Beschreibung</label></h2>
    <textarea id="vscene" rows="10" bind:value={scene} placeholder="Im H3-Format: subject_definitions, summary, detailed_description (Englisch). Mit <Picture n>, <Video n>, <Audio 1>."></textarea>
    <div class="row"><button type="button" class="btn quiet" onclick={skeleton}>Gerüst aus den Referenzen einfügen</button></div>
    {#if missing.length}<Note tone="warn">Im Prompt nicht erwähnt: {missing.join(", ")}</Note>{/if}
  </section>

  <section class="stack">
    <h2>Einstellungen</h2>
    <div class="form-grid">
      <label class="field"><span>Länge</span>
        <select bind:value={frames}>{#each LENGTHS as [f, l] (f)}<option value={f}>{l} ({f} Bilder)</option>{/each}</select>
      </label>
      <label class="field"><span>Format (Basisgröße)</span>
        <select bind:value={orient}>{#each Object.entries(SIZES) as [k, v] (k)}<option value={k}>{v[2]}</option>{/each}</select>
      </label>
      <label class="field"><span>Ablauf</span>
        <select bind:value={mode}>{#each Object.entries(MODES) as [k, v] (k)}<option value={k}>{v[0]}</option>{/each}</select>
      </label>
      <label class="field"><span>Name</span><input class="input" bind:value={name} /></label>
      <label class="field"><span>Seed (leer = zufällig)</span><input class="input" type="number" min="0" bind:value={seed} /></label>
    </div>
    <p class="muted small">Selten legen sich Muster (z. B. gelbe Punktraster) über das Bild; sie hängen am Seed. Dann mit einem anderen Seed neu erzeugen.</p>
    <p class="muted small">{MODES[mode][1]}.{mode !== "base" ? ` Ergebnis ${SIZES[orient][0] * 2} × ${SIZES[orient][1] * 2} Pixel.` : ""} Gemessene Laufzeiten auf 8 GB: 10 s Basis ca. 4,5 min, 12 s HD ca. 9 min; 48 Bilder/s und noch einmal doppelte Größe gibt es danach über „Clip nachbearbeiten“ (ca. 1 min).</p>
    {#if problem && (n || scene)}<Note tone="warn">{problem}</Note>{/if}
    <div>
      <button type="button" class="btn primary" disabled={!!problem || busy} onclick={start}>{running ? "In Warteschlange legen" : "Video erzeugen"}</button>
    </div>
  </section>
  <section class="stack">
    <h2>Clip aus Referenzbogen (LTX Ingredients, experimentell)</h2>
    <p class="muted small">Nimmt die oben gewählten 2 bis 4 Bilder, setzt sie zu einem Bogen im Seitenverhältnis des Clips zusammen (Originale bleiben unverändert, der Bogen wird beim Ergebnis aufbewahrt) und erzeugt daraus einen kurzen Clip mit Ton (LTX 2.3). Im Test blieben Kleidung, Haare und Tattoos stabil; die Gesichtstreue war deutlich besser, wenn die Gesichter auf dem Bogen groß waren (Nahaufnahmen wählen). Die Referenzen oben gelten für beide Abläufe; die Audio- und Video-Referenzen gelten hier nicht. Laufzeit auf 8 GB etwa 1 bis 2 Minuten. Lizenz: LTX-2 Community License.</p>
    <div class="row">
      <label class="field"><span>Karte (freigegebenes Referenzpaket aus dem Charakter-Editor)</span>
        <select bind:value={sugKey}><option value="">Karte wählen …</option>{#each sugCards as c (c.key)}<option value={c.key}>{c.title || c.name || c.key}</option>{/each}</select></label>
      <button type="button" class="btn" disabled={!sugKey || sugBusy || busy} onclick={suggestFromCard}>Bilder aus Karte vorschlagen</button>
    </div>
    <p class="muted small">Setzt die Referenzliste oben auf: Nahaufnahme frontal, Nahaufnahme Dreiviertel, Oberkörper (nur bereits freigegebene Bilder; die Zuschnitte werden als neue Dateien im Kartenordner abgelegt, das Original bleibt). Die Liste lässt sich danach ändern.</p>
    <label class="field"><span>Figur auf dem Bogen (Englisch: Haare, Gesicht, Kleidung, Besonderheiten)</span>
      <textarea rows="3" bind:value={ingCharacter} placeholder="A woman with long wavy blonde hair and bangs, dark lipstick, tattoos on both forearms, a faded black oversized t-shirt."></textarea></label>
    <label class="field"><span>Szene (Englisch: Bild, Kamera, Licht, Ton)</span>
      <textarea rows="4" bind:value={ingScene} placeholder="cinematic medium close-up of the woman from the reference sheet in a dim rehearsal room, looking into the camera, static camera, warm lamp light, quiet room tone, no speech."></textarea></label>
    <div class="form-grid">
      <label class="field"><span>Länge</span>
        <select bind:value={ingFrames}>{#each ING_LENGTHS as [f, l] (f)}<option value={f}>{l} ({f} Bilder)</option>{/each}</select></label>
      <label class="field"><span>Format</span>
        <select bind:value={ingOrient}>{#each Object.entries(ING_SIZES) as [k, v] (k)}<option value={k}>{v[2]}</option>{/each}</select></label>
      <label class="field"><span>Name</span><input class="input" bind:value={ingName} /></label>
      <label class="field"><span>Seed (leer = zufällig)</span><input class="input" type="number" min="0" bind:value={ingSeed} /></label>
    </div>
    {#if ingProblem && (n || ingScene)}<Note tone="warn">{ingProblem}</Note>{/if}
    <div><button type="button" class="btn primary" disabled={!!ingProblem || busy} onclick={startIngredients}>{running ? "In Warteschlange legen" : "Clip aus Bogen erzeugen"}</button></div>
  </section>
  <section class="stack">
    <h2>Stil-Clip (H3 Style Transfer, experimentell)</h2>
    <p class="muted small">Nimmt das <b>eine</b> oben gewählte Bild als Stilvorlage (Bild 1) und erzeugt aus deiner Inhaltsbeschreibung einen kurzen Clip im Stil dieses Bildes (Style-Transfer-LoRA hinter der Turbo-LoRA, 8 Schritte, mit Ton). Wähle eine Stilvorlage, die der Figur im Inhalt <b>nicht</b> ähnelt, sonst gehen Merkmale der Vorlage in den Clip über (im Test auch Gegenstände). Die Freigabe bleibt bei dir. Im Test bei Aquarell-Stil deutlich, bei Anime-Stil kaum stärker als ohne die LoRA.</p>
    <label class="field"><span>Stil-Stichworte (Englisch)</span>
      <input class="input" bind:value={styWords} placeholder="airy anime watercolor, soft washes, pale pastel colors." /></label>
    <label class="field"><span>Inhalt (Englisch, im Format [Shot 1] …)</span>
      <textarea rows="4" bind:value={styContent} placeholder="[Shot 1] A wide shot captures a young man in a red jacket walking a brown dog along a path in a sunny summer park. The camera pans to follow him."></textarea></label>
    <div class="form-grid">
      <label class="field"><span>Länge</span>
        <select bind:value={styFrames}>{#each STY_LENGTHS as [f, l] (f)}<option value={f}>{l} ({f} Bilder)</option>{/each}</select></label>
      <label class="field"><span>Format</span>
        <select bind:value={styOrient}>{#each Object.entries(STY_SIZES) as [k, v] (k)}<option value={k}>{v[2]}</option>{/each}</select></label>
      <label class="field"><span>Name</span><input class="input" bind:value={styName} /></label>
      <label class="field"><span>Seed (leer = zufällig)</span><input class="input" type="number" min="0" bind:value={stySeed} /></label>
    </div>
    {#if styProblem && (styWords || styContent)}<Note tone="warn">{styProblem}</Note>{/if}
    <div><button type="button" class="btn primary" disabled={!!styProblem || busy} onclick={startStyle}>{running ? "In Warteschlange legen" : "Stil-Clip erzeugen"}</button></div>
  </section>
  <section class="stack">
    <h2>Clip nachbearbeiten (48 Bilder/s, doppelte Größe)</h2>
    <p class="muted small">Nimmt einen fertigen Clip aus der Galerie (Projekt „video“), verdoppelt die Bildrate (RIFE) und die Größe (NVIDIA RTX VSR), Ton bleibt. Dauert etwa 1 Minute, läuft als eigener Auftrag (die Modelle werden vorher entladen, sonst reicht der Arbeitsspeicher nicht). Das Original bleibt unverändert.</p>
    <div class="row">
      <select bind:value={postClip} aria-label="Clip zum Nachbearbeiten" onfocus={loadClips}>
        {#each clips as c (c.path)}<option value={c.path}>{c.name.replace(".png", "")}{c.status === "approved" ? " ✓" : ""}</option>{/each}
        {#if !clips.length}<option value="">Noch kein Clip im Projekt „video“</option>{/if}
      </select>
      <button type="button" class="btn" disabled={!postClip || busy} onclick={startPost}>{running ? "In Warteschlange legen" : "Nachbearbeiten"}</button>
    </div>
  </section>
  {#if store.job.state !== "idle"}<JobPanel />{/if}
</div>

{#if picking}<RefPicker onclose={() => (picking = false)} />{/if}

<style>
  .page { max-width: 820px; }
  .refs { display: flex; flex-wrap: wrap; gap: 0.75rem; }
  .ref { display: grid; gap: 0.35rem; width: 9rem; }
  .thumb { position: relative; aspect-ratio: 1; background: var(--surface-2, #0001); border-radius: 0.5rem; overflow: hidden; }
  .thumb img { width: 100%; height: 100%; object-fit: cover; }
  .num { position: absolute; top: 0.25rem; left: 0.25rem; background: #000a; color: #fff; border-radius: 0.5rem; padding: 0 0.4rem; font-size: 0.8rem; }
  .add { display: grid; place-items: center; gap: 0.25rem; width: 9rem; aspect-ratio: 1; border: 1px dashed currentColor; border-radius: 0.5rem; background: none; color: inherit; opacity: 0.8; cursor: pointer; }
  .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 0.75rem; }
</style>
