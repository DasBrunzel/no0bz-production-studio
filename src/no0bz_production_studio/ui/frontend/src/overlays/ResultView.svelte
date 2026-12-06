<script>
  import { api, post, qs, resultImage, resultVideo } from "../lib/api.js";
  import { AGE_HELP, HASH_SOURCE, STATUS, baseName, bytesLabel, isModelFolder, roleLabel, similarity, uniq } from "../lib/labels.js";
  import { cardFor } from "../lib/targets.js";
  import { trashResults } from "../lib/trash.js";
  import { viewerKeys } from "../lib/keys.js";
  import { closeOverlay, swapOverlay } from "../lib/router.svelte.js";
  import { store, categories, loadCards, loadResults, reloadLibrary } from "../lib/store.svelte.js";
  import { fail, mayLeave, toast, unsaved } from "../lib/ui.svelte.js";
  import FaceFixInfo from "../components/FaceFixInfo.svelte";
  import FaceMarks from "../components/FaceMarks.svelte";
  import FacePanel from "../components/FacePanel.svelte";
  import QcCheck from "../components/QcCheck.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Stage from "../components/Stage.svelte";
  import Viewer from "../components/Viewer.svelte";

  let { path } = $props();
  let d = $state.raw(null);
  let error = $state("");
  let note = $state("");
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
      })
      .catch((e) => p === path && (error = e.message));
  });
  $effect(() => {
    unsaved.note = !!current && note !== (current.note || "");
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
      const r = await post("/api/review", { path: p, status, note });
      if (p === path) {
        d = r;
        note = r.note || "";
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
        d = r;
        note = draft;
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

  function keys(e) {
    viewerKeys(e, { zoomed, prev: () => go(prev), next: () => go(next), toggleZoom: () => (zoomed = !zoomed) });
  }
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
    <div class="decide">
      <div class="row between">
        <Mark {...STATUS[current.status]} />
        {#if current.status !== "unreviewed"}
          <button type="button" class="btn quiet" disabled={saving} onclick={() => setStatus("unreviewed")}>Zurück auf ungeprüft</button>
        {/if}
      </div>
      <div class="pair">
        <button type="button" class="btn reject" disabled={saving} onclick={() => setStatus("rejected")}>Ablehnen</button>
        <button type="button" class="btn approve" disabled={saving} onclick={() => setStatus("approved")}>Freigeben</button>
      </div>
    </div>
  {/if}
{/snippet}

<Viewer label="Ergebnis prüfen" title={baseName(path)} onclose={closeOverlay} onkeydown={keys} {stage} {footer}>
  {#if error}
    <Note tone="bad">{error}</Note>
  {:else if !current}
    <p class="muted">Wird geladen …</p>
  {:else}
    <section>
      {#if meta.nsfw}<div><span class="tag">NSFW</span></div>{/if}
      {#if current.video}
        <!-- svelte-ignore a11y_media_has_caption -->
        <video class="clip" controls loop preload="metadata" poster={resultImage(path, true)} src={resultVideo(path)}></video>
        <p class="muted small">Clip ohne Ton. Das Bild oben ist ein Standbild daraus; Freigabe und Ablehnung gelten für den ganzen Eintrag.</p>
      {/if}
      <dl class="facts">
        <dt>Projekt</dt><dd>{current.project}</dd>
        <dt>Engine</dt><dd>{current.engine || "–"}</dd>
        <dt>Workflow</dt><dd>{current.workflow || "–"}</dd>
        <dt>Format</dt><dd>{current.format || "–"}</dd>
        <dt>Seed</dt><dd class="mono">{current.seed ?? "–"}</dd>
      </dl>
      {#if !meta.face_fix}{#each current.warnings || [] as w}<Note tone="warn">{w}</Note>{/each}{/if}
      <label class="field">
        <span>Notiz (wird mit deiner Entscheidung unten gespeichert)</span>
        <textarea rows="2" maxlength="2000" bind:value={note}></textarea>
      </label>
    </section>

    {#if meta.face_fix}<FaceFixInfo {path} fix={meta.face_fix} warnings={current.warnings} />{/if}

    <section>
      <h2>Gesichtsmetrik</h2>
      <p class="muted small">Braucht das Modell von InsightFace. Fehlt es, richtest du es unter <a href="#/einstellungen">Einstellungen</a> ein.</p>
      {#if qc}
        <div class="row">
          <span>Mittel</span><Mark {...similarity(qc.mean_similarity)} />
          <span class="muted small">{qc.faces_in_generated} Gesicht(er), größtes {qc.largest_face_px} px</span>
        </div>
        {#if qc.hint}<Note tone="warn">{qc.hint}</Note>{/if}
        {#each qc.references || [] as r}
          <div class="qcref"><span class="mono" title={r.reference}>{baseName(r.reference)}</span><Mark {...similarity(r.similarity)} /></div>
        {/each}
        <p class="muted small">Nur ein Hinweis: ab 0,50 passt, 0,35 bis 0,50 unsicher, darunter weicht ab. Die Entscheidung triffst du.</p>
      {/if}
      <label class="field">
        <span>Vergleich mit</span>
        <select bind:value={qcRef}>
          <option value="">Charakter-Referenzen dieses Bildes</option>
          {#each store.refs as r (r.id)}<option value={r.id}>{r.name}</option>{/each}
        </select>
      </label>
      <label class="check"><input type="checkbox" bind:checked={anyFace} />Bestes Gesicht werten (Szene mit mehreren Personen)</label>
      <div><button type="button" class="btn" disabled={!!store.qcBusy} onclick={measure}>{store.qcBusy ? "Misst …" : qc ? "Neu messen" : "Messen"}</button></div>
    </section>

    <FacePanel {path} saved={current.review} bind:faces bind:assign bind:active={activeFace} onsaved={reloadResult} />

    <QcCheck {path} saved={current.review} refs={meta.references || []} onsaved={reloadResult} />

    <section>
      <h2>Prompt</h2>
      <div class="prose">{meta.prompt || "Kein Prompt gespeichert."}</div>
    </section>

    <section>
      <h2>Verwendete Referenzen</h2>
      {#if meta.references?.length}
        <dl class="facts">
          {#each meta.references as r, i}
            <dt>Bild {i + 1}, {roleLabel(r.role)}</dt><dd>{r.name ? r.name + "\n" : ""}<span class="mono">{baseName(r.file)}</span></dd>
          {/each}
        </dl>
      {:else}
        <p class="muted">Ohne Referenzen erzeugt.</p>
      {/if}
    </section>

    <section>
      <h2>Technik</h2>
      {#if meta.environment || meta.model_files?.length}
        <details class="tech">
          <summary>Umgebung und Modelle dieses Bildes</summary>
          <dl class="facts">
            {#if meta.environment}
              <dt>ComfyUI</dt><dd>{meta.environment.comfyui_version || "unbekannt"}</dd>
              <dt>PyTorch / Python</dt><dd>{meta.environment.pytorch || "unbekannt"} / {meta.environment.python || "unbekannt"}</dd>
              <dt>Custom Nodes</dt>
              <dd>
                {#each meta.environment.custom_nodes || [] as n}
                  <div><span class="mono">{n.name}</span>{n.commit ? ` · ${n.commit.slice(0, 7)}` : " · Stand unbekannt"}</div>
                {:else}
                  Keine benutzt (nur eingebaute Nodes).
                {/each}
              </dd>
            {/if}
            {#each meta.model_files || [] as m}
              <dt>Modell</dt>
              <dd>
                <span class="mono">{m.file}</span>
                <div class="muted small">
                  {bytesLabel(m.size) + " · "}{#if m.sha256}
                    SHA-256 <span class="mono" title={m.sha256}>{m.sha256.slice(0, 12)}…</span> ({HASH_SOURCE[m.hash_source] || m.hash_source})
                  {:else}
                    kein Hash{m.note ? `: ${m.note}` : ""}
                  {/if}
                </div>
              </dd>
            {/each}
          </dl>
          {#if meta.environment?.error}<Note tone="warn">ComfyUI-Version nicht ermittelt: {meta.environment.error}</Note>{/if}
        </details>
      {:else}
        <p class="muted">Für dieses Bild wurden keine Umgebungs- und Modellangaben gespeichert (älter als 2026-12-06).</p>
      {/if}
    </section>

    {#if current.review?.production?.length}
      <section>
        <h2>Produktion</h2>
        {#each current.review.production as pr}
          <div class="qcref"><span>{pr.name}</span><span class="muted small">{(pr.at || "").replace("T", " ").slice(0, 16)}, {pr.files.length} Datei(en)</span></div>
        {/each}
        {#if current.status !== "approved"}<Note tone="warn">Dieses Bild ist im Studio nicht mehr freigegeben. Die Kopie im Produktionsprojekt bleibt bestehen; bitte dort von Hand prüfen.</Note>{/if}
        <p class="muted small">Zugeordnet über die Datei manifest.json im Projekt (Pfad und Prüfsumme je Datei).</p>
      </section>
    {/if}

    <section>
      <h2>Als Referenz ablegen</h2>
      {#if store.info.ref_dir_names.length}
        <form class="stack" onsubmit={promote}>
          <div class="form-grid">
            <label class="field"><span>Kategorie</span>
              <select required bind:value={target.category}>
                <option value="" disabled>Bitte wählen</option>
                {#each categories() as c}<option value={c}>{c}</option>{/each}
              </select>
            </label>
            <label class="field"><span>Gruppe (optional)</span>
              <input class="input" list="promote-groups" placeholder="z. B. Instrumente" maxlength="60" bind:value={target.group} />
              <datalist id="promote-groups">{#each uniq(store.refs.map((r) => r.group)) as g}<option value={g}></option>{/each}</datalist>
            </label>
            <label class="field"><span>Alter der Figur (optional)</span>
              <input class="input" bind:value={target.age} placeholder="z. B. 28" />
              <small class="muted">{AGE_HELP}</small>
            </label>
            <label class="field"><span>Herkunft</span>
              <select bind:value={target.origin}>
                <option value="">Automatisch aus den Referenzen ableiten</option>
                <option value="fictional">Erfundene Figur (ich habe sie erfunden)</option>
              </select>
              <small class="muted">Stammt das Bild von einem Foto einer realen Person, bleibt es ein Foto und kann nicht als erfunden abgelegt werden.</small>
            </label>
            <label class="field wide"><span>Name</span>
              <input class="input" list="promote-names" required placeholder="z. B. Jessy Fraser" bind:value={target.name} />
              <datalist id="promote-names">{#each folders as n}<option value={n}></option>{/each}</datalist>
              {#if target.category && target.name.trim()}
                <small class="muted">{known ? "Kommt zur vorhandenen Karte." : "Es wird ein neuer Ordner angelegt, falls es ihn noch nicht gibt."}</small>
              {/if}
            </label>
          </div>
          <div><button class="btn" disabled={copying || !target.category || !target.name.trim()}>{copying ? "Kopiert …" : "Kopie ablegen"}</button></div>
        </form>
        <p class="muted small">Legt eine Kopie an. Der Prüfstatus bleibt, wie er ist.</p>
      {:else}
        <p class="muted">Kein Referenzordner in config/local.toml eingetragen.</p>
      {/if}
    </section>

    <section>
      <h2>Bild entfernen</h2>
      <div><button type="button" class="btn danger" disabled={trashing || saving || copying || store.qcBusy === path} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</button></div>
    </section>

    <section>
      <p class="muted small">Bilddatei und Begleitdaten bleiben beim Prüfen unverändert. Entscheidung, Notiz und Messwerte stehen in einer eigenen Datei daneben.</p>
    </section>
  {/if}
</Viewer>

<style>
  .decide { display: flex; flex-direction: column; gap: 8px; }
  .between { justify-content: space-between; min-height: 36px; }
  .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .pair .btn { min-height: 44px; font-weight: 600; }
  .qcref { display: flex; justify-content: space-between; gap: 12px; }
  .qcref > span:first-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .clip { width: 100%; border-radius: var(--r); background: #000; }
</style>
