<script>
  import { api, post, qs, resultImage, resultVideo } from "@lib/api.js";
  import { AGE_HELP, HASH_SOURCE, REJECT_REASONS, STATUS, baseName, bytesLabel, isModelFolder, roleLabel, similarity, uniq } from "@lib/labels.js";
  import { cardFor } from "@lib/targets.js";
  import { trashResults } from "@lib/trash.js";
  import { viewerKeys } from "@lib/keys.js";
  import { closeOverlay, swapOverlay } from "@lib/router.svelte.js";
  import { store, categories, loadCards, loadResults, reloadLibrary } from "@lib/store.svelte.js";
  import { fail, mayLeave, toast, unsaved } from "@lib/ui.svelte.js";
  import Icon from "@ui/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Section from "../ui/Section.svelte";
  import Select from "../ui/Select.svelte";
  import Stage from "../ui/Stage.svelte";
  import Textarea from "../ui/Textarea.svelte";
  import Viewer from "../ui/Viewer.svelte";
  import FaceFixInfo from "./FaceFixInfo.svelte";
  import FaceMarks from "./FaceMarks.svelte";
  import FacePanel from "./FacePanel.svelte";
  import QcCheck from "./QcCheck.svelte";

  let { path } = $props();
  let d = $state.raw(null);
  let error = $state("");
  let note = $state("");
  let reasons = $state([]); // Stichwörter zur Ablehnung, freiwillig
  let saving = $state(false);
  let copying = $state(false);
  let trashing = $state(false);
  let anyFace = $state(false);
  let qcRef = $state("");
  // Bleibt beim Blaettern stehen, um mehrere Bilder in denselben Ordner zu legen.
  let target = $state({ name: "", category: "", group: "", age: "", origin: "" });
  let zoomed = $state(false);

  // Gesichter: erst nach Klick erkannt; assign = { Index: Kartenschluessel }
  let faces = $state.raw(null);
  let assign = $state({});
  let activeFace = $state(-1);

  const current = $derived(d && d.path === path ? d : null);
  const meta = $derived(current?.meta || {});
  const qc = $derived(current?.review?.qc_face);
  const folders = $derived(uniq(store.cards.filter((c) => c.category === target.category && !isModelFolder(c)).map((c) => c.folder.replaceAll("-", " "))));
  const known = $derived(folders.includes(target.name.trim().replace(/[\s-]+/g, " ")));
  const index = $derived(store.sequence.indexOf(path));
  const prev = $derived(index > 0 ? store.sequence[index - 1] : null);
  const next = $derived(index >= 0 ? store.sequence[index + 1] : null);

  $effect(() => {
    const p = path;
    error = "";
    qcRef = "";
    anyFace = false;
    faces = null;
    assign = {};
    activeFace = -1;
    api("/api/result?" + qs({ path: p }))
      .then((r) => {
        if (p !== path) return;
        d = r;
        note = r.note || "";
        reasons = [...(r.reasons || [])];
      })
      .catch((e) => p === path && (error = e.message));
  });
  $effect(() => {
    unsaved.note = !!current && (note !== (current.note || "") || reasons.join("|") !== (current.reasons || []).join("|"));
    return () => (unsaved.note = false);
  });

  if (!store.cardsLoaded) loadCards().catch(fail);

  // Gehoert das Projekt zu einer Karte, deren Name und Kategorie vorschlagen (einmal je Bild).
  let suggestedFor = "";
  let suggested = false;
  $effect(() => {
    if (!current || !store.cardsLoaded || suggestedFor === current.path) return;
    suggestedFor = current.path;
    const card = cardFor(current.project, store.cards);
    if (card) target = { name: card.folder.replaceAll("-", " "), category: card.category, group: "", age: "", origin: "" };
    else if (suggested) target = { name: "", category: "", group: "", age: "", origin: "" };
    suggested = !!card;
  });

  const go = (p) => p && swapOverlay({ ergebnis: p }, ["note", "faces"]);
  const refreshList = () => loadResults().catch(fail);

  // Einziger Weg zu Freigabe oder Ablehnung: Klick auf einen der Knoepfe (bewusst ohne Tastenkuerzel).
  async function setStatus(status) {
    const p = path;
    saving = true;
    try {
      // Stichwörter gelten nur für die Ablehnung; bei Freigabe leert der Server sie.
      const r = await post("/api/review", { path: p, status, note, ...(status === "rejected" ? { reasons } : {}) });
      if (p === path) {
        d = r;
        note = r.note || "";
        reasons = [...(r.reasons || [])];
      }
      toast("Gespeichert: " + STATUS[status].label);
      refreshList();
    } catch (e) {
      fail(e);
    }
    saving = false;
  }

  async function measure() {
    const p = path;
    store.qcBusy = p;
    toast("Gesichtsmetrik läuft. Der erste Aufruf lädt das Modell.");
    try {
      const r = await post("/api/qc", { path: p, any_face: anyFace, ref_ids: qcRef ? [qcRef] : [] });
      if (p === path) {
        const draft = note;
        const picked = reasons;
        d = r;
        note = draft;
        reasons = picked;
      }
      refreshList();
    } catch (e) {
      fail(e);
    }
    store.qcBusy = "";
  }

  /** Nach dem Gesichtervergleich neu lesen; eine begonnene Notiz bleibt stehen. */
  async function reloadResult(p) {
    const r = await api("/api/result?" + qs({ path: p }));
    if (p === path) d = r;
  }

  async function trash() {
    if (!(await mayLeave(["note", "faces"]))) return;
    trashing = true;
    const item = current;
    const after = next || prev;
    if (await trashResults([item])) {
      store.sequence = store.sequence.filter((p) => p !== item.path);
      if (after) await swapOverlay({ ergebnis: after }, []);
      else await closeOverlay();
    }
    trashing = false;
  }

  async function promote(e) {
    e.preventDefault();
    copying = true;
    try {
      const r = await post("/api/promote", { path, name: target.name.trim(), category: target.category, group: target.group.trim(), age: target.age.trim(), origin: target.origin });
      toast("Kopiert nach " + r.saved);
      await reloadLibrary();
    } catch (e) {
      fail(e);
    }
    copying = false;
  }

  const toggleReason = (r) => (reasons = reasons.includes(r) ? reasons.filter((x) => x !== r) : REJECT_REASONS.filter((x) => x === r || reasons.includes(x)));

  function keys(e) {
    viewerKeys(e, { zoomed, prev: () => go(prev), next: () => go(next), toggleZoom: () => (zoomed = !zoomed) });
  }
  const sub = "text-[12.5px] text-muted";
</script>

{#snippet stage()}
  {#snippet overlay()}
    {#if faces?.path === path}
      <FaceMarks {faces} {assign} results={current?.review?.qc_faces} active={activeFace} onpick={(i) => (activeFace = i)} />
    {/if}
  {/snippet}
  <Stage {overlay} src={resultImage(path, true)} alt={baseName(path)} bind:zoomed
    onprev={prev && (() => go(prev))} onnext={next && (() => go(next))}
    position={index >= 0 ? `${index + 1} von ${store.sequence.length}` : ""} />
{/snippet}

{#snippet footer()}
  {#if current}
    <div class="flex flex-col gap-2.5">
      <div class="flex min-h-9 items-center justify-between gap-2">
        <Mark {...STATUS[current.status]} />
        {#if current.status !== "unreviewed"}
          <Button size="sm" variant="ghost" disabled={saving} onclick={() => setStatus("unreviewed")}>Zurück auf ungeprüft</Button>
        {/if}
      </div>
      <div class="grid grid-cols-2 gap-2.5">
        <Button variant="danger" class="!h-11" disabled={saving} onclick={() => setStatus("rejected")}><Icon name="x" size={16} />Ablehnen</Button>
        <Button variant="approve" class="!h-11" disabled={saving} onclick={() => setStatus("approved")}><Icon name="check" size={16} />Freigeben</Button>
      </div>
    </div>
  {/if}
{/snippet}

<Viewer label="Ergebnis prüfen" title={baseName(path)} onclose={closeOverlay} onkeydown={keys} {stage} {footer}>
  {#if error}
    <Note tone="bad">{error}</Note>
  {:else if !current}
    <p class="text-muted">Wird geladen …</p>
  {:else}
    <Section>
      {#if meta.nsfw}<div><Badge tone="warn">NSFW</Badge></div>{/if}
      {#if current.video}
        <!-- svelte-ignore a11y_media_has_caption -->
        <video class="w-full rounded-xl bg-black" controls loop preload="metadata" poster={resultImage(path, true)} src={resultVideo(path)}></video>
        <p class={sub}>Clip ohne Ton. Das Bild oben ist ein Standbild daraus; Freigabe und Ablehnung gelten für den ganzen Eintrag.</p>
      {/if}
      <Facts>
        <dt>Projekt</dt><dd>{current.project}</dd>
        <dt>Engine</dt><dd>{current.engine || "–"}</dd>
        <dt>Workflow</dt><dd>{current.workflow || "–"}</dd>
        <dt>Format</dt><dd>{current.format || "–"}</dd>
        <dt>Seed</dt><dd class="font-mono">{current.seed ?? "–"}</dd>
      </Facts>
      {#if !meta.face_fix}{#each current.warnings || [] as w}<Note tone="warn">{w}</Note>{/each}{/if}
      <div class="flex flex-col gap-2" role="group" aria-label="Ablehnungsgrund">
        <span class="text-[13px] font-semibold">Ablehnungsgrund <span class="font-normal text-muted">(freiwillig, mehrere möglich; wird nur beim Ablehnen gespeichert)</span></span>
        <div class="flex flex-wrap gap-1.5">
          {#each REJECT_REASONS as r}
            {@const on = reasons.includes(r)}
            <button type="button" aria-pressed={on} onclick={() => toggleReason(r)}
              class="h-8 rounded-full border px-3 text-[13px] transition-colors duration-150 {on ? 'border-bad-fill bg-bad-fill text-white' : 'border-line bg-transparent hover:border-line-strong'}">{r}</button>
          {/each}
        </div>
      </div>
      <Field label="Notiz (wird mit deiner Entscheidung unten gespeichert)"><Textarea rows="2" maxlength="2000" bind:value={note} /></Field>
    </Section>

    {#if meta.face_fix}<FaceFixInfo {path} fix={meta.face_fix} warnings={current.warnings} />{/if}

    <Section title="Gesichtsmetrik">
      <p class={sub}>Braucht das Modell von InsightFace. Fehlt es, richtest du es unter <a class="underline" href="#/einstellungen">Einstellungen</a> ein.</p>
      {#if qc}
        <div class="flex flex-wrap items-center gap-2">
          <span>Mittel</span><Mark {...similarity(qc.mean_similarity)} />
          <span class={sub}>{qc.faces_in_generated} Gesicht(er), größtes {qc.largest_face_px} px</span>
        </div>
        {#if qc.hint}<Note tone="warn">{qc.hint}</Note>{/if}
        {#each qc.references || [] as r}
          <div class="flex justify-between gap-3"><span class="truncate font-mono text-[12.5px]" title={r.reference}>{baseName(r.reference)}</span><Mark {...similarity(r.similarity)} /></div>
        {/each}
        <p class={sub}>Nur ein Hinweis: ab 0,50 passt, 0,35 bis 0,50 unsicher, darunter weicht ab. Die Entscheidung triffst du.</p>
      {/if}
      <Field label="Vergleich mit">
        <Select bind:value={qcRef}>
          <option value="">Charakter-Referenzen dieses Bildes</option>
          {#each store.refs as r (r.id)}<option value={r.id}>{r.name}</option>{/each}
        </Select>
      </Field>
      <Checkbox bind:checked={anyFace} label="Bestes Gesicht werten (Szene mit mehreren Personen)" />
      <div><Button disabled={!!store.qcBusy} onclick={measure}>{store.qcBusy ? "Misst …" : qc ? "Neu messen" : "Messen"}</Button></div>
    </Section>

    <FacePanel {path} saved={current.review} bind:faces bind:assign bind:active={activeFace} onsaved={reloadResult} />

    <QcCheck {path} saved={current.review} refs={meta.references || []} onsaved={reloadResult} />

    <Section title="Prompt">
      <div class="max-w-[78ch] rounded-xl bg-bg p-3.5 text-[13.5px] [overflow-wrap:anywhere] whitespace-pre-wrap">{meta.prompt || "Kein Prompt gespeichert."}</div>
    </Section>

    <Section title="Verwendete Referenzen">
      {#if meta.references?.length}
        <Facts>
          {#each meta.references as r, i}
            <dt>Bild {i + 1}, {roleLabel(r.role)}</dt><dd>{r.name ? r.name + "\n" : ""}<span class="font-mono text-[12.5px]">{baseName(r.file)}</span></dd>
          {/each}
        </Facts>
      {:else}
        <p class="text-muted">Ohne Referenzen erzeugt.</p>
      {/if}
    </Section>

    <Section title="Technik">
      {#if meta.environment || meta.model_files?.length}
        <details>
          <summary class="cursor-pointer py-1 hover:text-accent">Umgebung und Modelle dieses Bildes</summary>
          <Facts class="mt-2">
            {#if meta.environment}
              <dt>ComfyUI</dt><dd>{meta.environment.comfyui_version || "unbekannt"}</dd>
              <dt>PyTorch / Python</dt><dd>{meta.environment.pytorch || "unbekannt"} / {meta.environment.python || "unbekannt"}</dd>
              <dt>Custom Nodes</dt>
              <dd>
                {#each meta.environment.custom_nodes || [] as n}
                  <div><span class="font-mono text-[12.5px]">{n.name}</span>{n.commit ? ` · ${n.commit.slice(0, 7)}` : " · Stand unbekannt"}</div>
                {:else}
                  Keine benutzt (nur eingebaute Nodes).
                {/each}
              </dd>
            {/if}
            {#each meta.model_files || [] as m}
              <dt>Modell</dt>
              <dd>
                <span class="font-mono text-[12.5px]">{m.file}</span>
                <div class={sub}>
                  {bytesLabel(m.size) + " · "}{#if m.sha256}
                    SHA-256 <span class="font-mono" title={m.sha256}>{m.sha256.slice(0, 12)}…</span> ({HASH_SOURCE[m.hash_source] || m.hash_source})
                  {:else}
                    kein Hash{m.note ? `: ${m.note}` : ""}
                  {/if}
                </div>
              </dd>
            {/each}
          </Facts>
          {#if meta.environment?.error}<div class="mt-2"><Note tone="warn">ComfyUI-Version nicht ermittelt: {meta.environment.error}</Note></div>{/if}
        </details>
      {:else}
        <p class="text-muted">Für dieses Bild wurden keine Umgebungs- und Modellangaben gespeichert (älter als 2026-12-06).</p>
      {/if}
    </Section>

    {#if current.review?.production?.length}
      <Section title="Produktion">
        {#each current.review.production as pr}
          <div class="flex justify-between gap-3"><span class="truncate">{pr.name}</span><span class={sub}>{(pr.at || "").replace("T", " ").slice(0, 16)}, {pr.files.length} Datei(en)</span></div>
        {/each}
        {#if current.status !== "approved"}<Note tone="warn">Dieses Bild ist im Studio nicht mehr freigegeben. Die Kopie im Produktionsprojekt bleibt bestehen; bitte dort von Hand prüfen.</Note>{/if}
        <p class={sub}>Zugeordnet über die Datei manifest.json im Projekt (Pfad und Prüfsumme je Datei).</p>
      </Section>
    {/if}

    <Section title="Als Referenz ablegen">
      {#if store.info.ref_dir_names.length}
        <form class="flex flex-col gap-3" onsubmit={promote}>
          <div class="grid grid-cols-2 gap-3 max-sm:grid-cols-1">
            <Field label="Kategorie">
              <Select required bind:value={target.category}>
                <option value="" disabled>Bitte wählen</option>
                {#each categories() as c}<option value={c}>{c}</option>{/each}
              </Select>
            </Field>
            <Field label="Gruppe (optional)">
              <Input list="promote-groups" placeholder="z. B. Instrumente" maxlength="60" bind:value={target.group} />
              <datalist id="promote-groups">{#each uniq(store.refs.map((r) => r.group)) as g}<option value={g}></option>{/each}</datalist>
            </Field>
            <Field label="Alter der Figur (optional)" hint={AGE_HELP}><Input bind:value={target.age} placeholder="z. B. 28" /></Field>
            <Field label="Herkunft" hint="Stammt das Bild von einem Foto einer realen Person, bleibt es ein Foto und kann nicht als erfunden abgelegt werden.">
              <Select bind:value={target.origin}>
                <option value="">Automatisch aus den Referenzen ableiten</option>
                <option value="fictional">Erfundene Figur (ich habe sie erfunden)</option>
              </Select>
            </Field>
            <Field label="Name" class="col-span-2 max-sm:col-span-1" hint={target.category && target.name.trim() ? (known ? "Kommt zur vorhandenen Karte." : "Es wird ein neuer Ordner angelegt, falls es ihn noch nicht gibt.") : ""}>
              <Input list="promote-names" required placeholder="z. B. Jessy Fraser" bind:value={target.name} />
              <datalist id="promote-names">{#each folders as n}<option value={n}></option>{/each}</datalist>
            </Field>
          </div>
          <div><Button type="submit" disabled={copying || !target.category || !target.name.trim()}>{copying ? "Kopiert …" : "Kopie ablegen"}</Button></div>
        </form>
        <p class={sub}>Legt eine Kopie an. Der Prüfstatus bleibt, wie er ist.</p>
      {:else}
        <p class="text-muted">Kein Referenzordner in config/local.toml eingetragen.</p>
      {/if}
    </Section>

    <Section title="Bild entfernen">
      <div><Button variant="danger" disabled={trashing || saving || copying || store.qcBusy === path} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</Button></div>
    </Section>

    <Section>
      <p class={sub}>Bilddatei und Begleitdaten bleiben beim Prüfen unverändert. Entscheidung, Notiz und Messwerte stehen in einer eigenen Datei daneben.</p>
    </Section>
  {/if}
</Viewer>
