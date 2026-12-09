<script>
  // Charakter-Editor, Stufe 2: neue erfundene Figur aus einer Beschreibung. Runden mit je 4 Varianten, waehlen, fixieren (Karte anlegen).
  import { onMount } from "svelte";
  import { api, post, put, resultImage } from "@lib/api.js";
  import { duration, phaseLabel } from "@lib/labels.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { loadCards, store, watch } from "@lib/store.svelte.js";
  import { ask, fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@ui/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Select from "../ui/Select.svelte";

  let { draftId, youth = false } = $props(); // "neu" oder die ID; youth = Kinder-/Jugend-Modus (nur beim Anlegen)
  const isNew = $derived(draftId === "neu");
  let d = $state.raw(null);
  let error = $state("");
  let busy = $state(false);
  let name = $state("");
  let age = $state(youth ? 9 : 30);
  let kind = $state(youth ? "child" : "person");
  let strength = $state(0);
  let style = $state("illustration");
  const STYLES = { illustration: "Bilderbuch-Illustration (Aquarell)", photo: "Foto-Stil" };
  let fields = $state({});
  const KINDS_ADULT = { man: "Mann", woman: "Frau", person: "Person" };
  const KINDS_YOUTH = { boy: "Junge", girl: "Mädchen", child: "Kind" };
  const DEFS_ADULT = [["face", "Gesicht"], ["hair", "Haare"], ["skin", "Haut"], ["build", "Körperbau (Text)"], ["outfit", "Outfit"], ["makeup", "Make-up"], ["tattoos", "Tattoos"], ["extra", "Sonstiges"]];
  const DEFS_YOUTH = [["face", "Gesicht"], ["hair", "Haare"], ["skin", "Haut"], ["outfit", "Kleidung"], ["extra", "Sonstiges (z. B. Brille, Rucksack)"]];
  const isYouth = $derived(d ? d.mode === "youth" : youth);
  const KINDS = $derived(isYouth ? KINDS_YOUTH : KINDS_ADULT);
  const DEFS = $derived(isYouth ? DEFS_YOUTH : DEFS_ADULT);

  function fill(x) {
    d = x;
    name = x.name; age = x.age; kind = x.kind; strength = x.strength; fields = { ...x.fields }; style = x.style || "illustration";
  }
  async function load() {
    if (isNew) return;
    try {
      const x = await api("/api/character/draft?id=" + encodeURIComponent(draftId));
      if (!d) fill(x); else d = x;
      error = "";
    } catch (e) {
      error = e.message;
    }
  }
  onMount(() => {
    load();
    const t = setInterval(() => d?.rounds.some((r) => r.status === "running") && load(), 3000);
    return () => clearInterval(t);
  });
  $effect(() => {
    draftId;
    d = null;
    if (isNew) { name = ""; age = youth ? 9 : 30; kind = youth ? "child" : "person"; strength = 0; fields = {}; } else load();
  });

  const body = () => ({ name, age, kind, fields, strength, mode: isYouth ? "youth" : "adult", style });
  const fixed = $derived(!!d?.card_key);
  async function save() {
    busy = true;
    try {
      if (isNew) {
        const x = await post("/api/character/draft", body());
        location.hash = "#/charakter?figur=" + x.id + (isYouth ? "&bereich=kinder" : "");
      } else {
        fill(await put("/api/character/draft?id=" + d.id, body()));
        toast("Gespeichert. Die nächste Runde nutzt den neuen Text.");
      }
    } catch (e) { fail(e); }
    busy = false;
  }
  async function round() {
    busy = true;
    try {
      d = await post("/api/character/draft/round?id=" + d.id, {});
      await watch();
      toast("Runde gestartet (4 Bilder, ca. 2 bis 3 Minuten).");
    } catch (e) { fail(e); }
    busy = false;
  }
  async function pick(path) {
    if (fixed) return;
    try { d = await post("/api/character/draft/pick", { id: d.id, path }); } catch (e) { fail(e); }
  }
  async function more(path) {
    busy = true;
    try {
      d = await post("/api/character/draft/more?id=" + d.id + "&path=" + encodeURIComponent(path), {});
      await watch();
      toast("Runde „mehr davon“ gestartet (2 Bilder, ca. 5 Minuten).");
    } catch (e) { fail(e); }
    busy = false;
  }
  async function fix() {
    const ok = await ask({
      title: `„${d.name}“ fixieren?`,
      text: `Es wird eine Karte angelegt (erfundene Figur, Alter ${d.age}, Kategorie Charakter) und die gewählte Variante als Ganzkörperbild hineinkopiert. Danach lässt sich die Beschreibung hier nicht mehr ändern.`,
      confirm: "Fixieren, Karte anlegen",
    });
    if (!ok) return;
    busy = true;
    try {
      d = await post("/api/character/draft/fix?id=" + d.id, {});
      toast("Karte angelegt.");
      loadCards().catch(() => {});
    } catch (e) { fail(e); }
    busy = false;
  }
  async function discard() {
    if (!(await ask({ title: "Entwurf verwerfen?", text: "Nur die Entwurfsdatei wird gelöscht; erzeugte Bilder bleiben unter Ergebnisse.", confirm: "Verwerfen", danger: true }))) return;
    try { await post("/api/character/draft/discard?id=" + d.id, {}); location.hash = isYouth ? "#/charakter?bereich=kinder" : "#/charakter"; } catch (e) { fail(e); }
  }
  const running = (r) => store.job.state === "running" && store.job.summary?.draft?.id === d?.id && store.job.summary.draft.round === r.n;
  const anyRunning = $derived(!!d?.rounds.some((r) => r.status === "running"));
</script>

<section class="flex flex-col gap-4 border-t border-line pt-6">
  <div class="flex items-center justify-between gap-3">
    <h2 class="text-lg font-semibold tracking-tight">{isNew ? "Neue Figur" : d?.name || "Figur"}</h2>
    <Button variant="ghost" href={isYouth ? "#/charakter?bereich=kinder" : "#/charakter"}>Zurück zur Auswahl</Button>
  </div>
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !isNew && !d && !error}<p class="text-muted">Wird geladen …</p>{:else}
    {#if isYouth}
      <Note>Kinder-/Jugend-Figuren: nur erfundene Figuren (keine Fotos echter Kinder als Vorlage), wahlweise Bilderbuch-Illustration oder Foto-Stil, immer vollständig bekleidet. Erwachsenen-Inhalt, Körperbau-Regler, Make-up und Tattoos gibt es hier nicht; bestimmte Begriffe werden abgelehnt. Englische Stichworte funktionieren am besten.</Note>
    {:else}
      <Note>Der Editor erzeugt nur erfundene Erwachsene (Alter ab 18) und nur jugendfreie Bilder. Englische Stichworte funktionieren am besten.</Note>
    {/if}
    <fieldset class="m-0 flex min-w-0 flex-col gap-4 border-0 p-0" disabled={fixed || busy}>
      <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
        <Field label="Name"><Input maxlength="60" bind:value={name} /></Field>
        <Field label={isYouth ? "Alter (4 bis 17)" : "Alter (ab 18)"}><Input type="number" min={isYouth ? 4 : 18} max={isYouth ? 17 : 120} bind:value={age} /></Field>
        {#if isYouth}
          <Field label="Stil{isNew ? '' : ' (nach dem Anlegen fest)'}">
            <Select bind:value={style} disabled={!isNew}>{#each Object.entries(STYLES) as [k, v]}<option value={k}>{v}</option>{/each}</Select>
          </Field>
        {/if}
        <Field label="Typ">
          <Select bind:value={kind}>{#each Object.entries(KINDS) as [k, v]}<option value={k}>{v}</option>{/each}</Select>
        </Field>
      </div>
      <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
        {#each DEFS as [k, label]}
          <Field {label}><Input maxlength="200" bind:value={fields[k]} placeholder={k === "hair" ? "short grey hair" : k === "outfit" ? "black sleeveless shirt, jeans, boots" : ""} /></Field>
        {/each}
      </div>
      {#if !isYouth}
        <label class="flex flex-col gap-1.5">
          <span class="text-[13px] text-muted">Körperbau-Regler: {strength > 0 ? "kräftiger" : strength < 0 ? "schlanker" : "neutral"} ({strength})</span>
          <input type="range" min="-6" max="6" step="0.5" class="w-full accent-accent" bind:value={strength} />
        </label>
        <p class="text-[12.5px] text-muted">Der Regler wirkt nur hier beim Erzeugen neuer Varianten (Krea 2 Turbo). Er verändert auch das Gesicht; nach dem Fixieren lässt sich der Körperbau nicht mehr ändern.</p>
      {/if}
      <div><Button variant="primary" disabled={!name.trim()} onclick={save}>{isNew ? "Entwurf anlegen" : "Änderungen speichern"}</Button></div>
    </fieldset>

    {#if d}
      <details><summary class="cursor-pointer py-1 hover:text-accent">Prompt dieser Beschreibung</summary><p class="mt-2 text-[12.5px] text-muted">{d.prompt}</p></details>
      <div class="flex flex-wrap items-center gap-3">
        <Button variant="primary" disabled={fixed || busy || anyRunning} onclick={round}><Icon name="play" size={16} />{d.rounds.length ? "Neue Runde" : "Erste Runde starten"}</Button>
        <span class="text-[12.5px] text-muted">4 Varianten, ca. 2 bis 3 Minuten</span>
        {#if anyRunning}<a class="underline" href="#/warteschlange">Warteschlange ansehen</a>{/if}
      </div>

      {#each [...d.rounds].reverse() as r (r.n)}
        <div class="flex flex-col gap-3 border-t border-line py-3">
          <div class="flex flex-wrap items-center gap-3">
            <h3 class="text-[15px] font-semibold">Runde {r.n}{r.source ? " (mehr davon)" : ""}</h3>
            {#if r.status === "running"}<Mark icon="pending" label="läuft oder wartet" />{:else if r.status === "failed"}<Mark icon="alert" tone="bad" label="fehlgeschlagen" />{:else if r.status === "cancelled"}<Mark icon="minus" label="abgebrochen" />{/if}
            {#if !isYouth}<span class="text-[12.5px] text-muted">Regler {r.strength}</span>{/if}
          </div>
          {#if running(r)}<p class="text-[12.5px] text-muted">{phaseLabel(store.job.phase)}, Bild {Math.min(store.job.index || 1, r.source ? 2 : 4)} von {r.source ? 2 : 4}, {duration(store.job.elapsed)}</p>{/if}
          {#if r.error}<Note tone="bad">{r.error}</Note>{/if}
          {#if r.results.length}
            <div class="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] gap-3">
              {#each r.results as path (path)}
                {@const on = d.pick?.path === path}
                <div class="flex flex-col gap-1.5 rounded-2xl border-2 p-1.5 {on ? 'border-accent' : 'border-line'}">
                  <button type="button" class="cursor-zoom-in overflow-hidden rounded-xl border-0 bg-mat p-0" aria-label="Groß ansehen" onclick={() => openOverlay({ ergebnis: path })}><img src={resultImage(path)} alt="Variante" loading="lazy" class="block aspect-[3/4] w-full object-cover" /></button>
                  <Button size="sm" variant={on ? "primary" : "secondary"} disabled={fixed} onclick={() => pick(path)}>{on ? "Gewählt" : "Diese wählen"}</Button>
                  <Button size="sm" variant="ghost" disabled={fixed || busy || anyRunning} title="Zwei neue Varianten derselben Person (ca. 5 Minuten)" onclick={() => more(path)}>Mehr davon</Button>
                </div>
              {/each}
            </div>
          {/if}
        </div>
      {/each}

      {#if d.pick && !fixed}
        <div><Button variant="primary" disabled={busy} onclick={fix}><Icon name="check" size={16} />Gewählte Variante fixieren (Karte anlegen)</Button></div>
      {/if}
      {#if fixed && d.card_missing}
        <Note tone="warn">Die Karte „{d.name}“ gibt es nicht mehr (in der Kartei gelöscht oder im Papierkorb). Den Entwurf kannst du verwerfen; die erzeugten Bilder bleiben unter Ergebnisse.</Note>
        <div><Button variant="ghost" onclick={discard}><Icon name="trash" size={16} />Entwurf verwerfen</Button></div>
      {:else if fixed}
        <Note tone="ok">Die Karte „{d.name}“ ist angelegt (erfundene Figur, Alter {d.age}). Als Nächstes kannst du das Referenzpaket erzeugen.</Note>
        <div class="flex flex-wrap gap-2">
          <Button variant="primary" href="#/charakter?editor={encodeURIComponent(d.card_key)}">Referenzpaket erzeugen</Button>
          <Button onclick={() => openOverlay({ karte: d.card_key })}>Karte ansehen</Button>
        </div>
      {:else}
        <div><Button variant="ghost" onclick={discard}><Icon name="trash" size={16} />Entwurf verwerfen</Button></div>
      {/if}
    {/if}
  {/if}
</section>
