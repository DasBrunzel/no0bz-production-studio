<script>
  // Alles in den Papierkorb legen und den Papierkorb endgueltig leeren.
  import { onMount } from "svelte";
  import { api, explain, post } from "@lib/api.js";
  import { images, num } from "@lib/labels.js";
  import { store, loadResults, reloadLibrary } from "@lib/store.svelte.js";
  import { fail } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Note from "../ui/Note.svelte";
  import TypedConfirm from "../ui/TypedConfirm.svelte";

  let data = $state.raw(null); // { purge, trash }
  let error = $state("");
  let notice = $state("");
  let loading = $state(false);
  let scopes = $state({ results: false, references: false, cards: false });
  let open = $state(""); // "" | "purge" | "empty"

  const fetchAll = async () => {
    const [purge, trash] = await Promise.all([api("/api/purge/preview"), api("/api/trash")]);
    return { purge, trash };
  };
  async function load() {
    loading = true;
    try {
      data = await fetchAll();
      error = "";
    } catch (e) {
      data = null;
      error = explain(e);
    }
    loading = false;
  }
  onMount(load);

  // Der erste Papierkorb gehoert zum Ergebnisordner, den der Server wirklich benutzt
  // (die Konfiguration kann schon geaendert, aber noch nicht neu gestartet sein).
  const resultDir = $derived(data?.trash[0]?.folder || "");
  const refImages = $derived(data ? data.purge.references.reduce((n, r) => n + r.images, 0) : 0);
  const counts = $derived(data ? { results: data.purge.results, references: refImages, cards: data.purge.cards } : {});
  const chosen = $derived(Object.keys(scopes).filter((k) => scopes[k] && counts[k] > 0));
  const files = $derived(data ? data.trash.reduce((n, t) => n + t.files, 0) : 0);
  const size = $derived(data ? data.trash.reduce((n, t) => n + t.mb, 0) : 0);
  const bin = (folder) => folder + (folder.includes("\\") ? "\\" : "/") + "_papierkorb";
  const jobs = $derived(store.job.state === "running" || store.queue.queued.length > 0);

  async function start(kind) {
    notice = "";
    await load(); // aktuelle Zahlen zeigen
    if (!data) return;
    if (kind === "purge" ? chosen.length : files) open = kind;
  }

  /** Unmittelbar vor dem Ausfuehren: Stimmen Zahlen und Ordner noch mit der Anzeige ueberein? */
  async function check() {
    const shown = JSON.stringify(data);
    const now = await fetchAll();
    if (JSON.stringify(now) === shown) return "";
    data = now;
    return "Inzwischen haben sich Dateien oder Ordner geändert. Es wurde nichts ausgeführt. Bitte prüfe die neuen Angaben.";
  }

  async function reloadLists() {
    try {
      await Promise.all([reloadLibrary(), loadResults()]);
    } catch (e) {
      fail(e);
    }
    await load();
  }

  async function purge(confirm_text) {
    try {
      const r = await post("/api/purge", { scopes: chosen, confirm_text });
      const names = { results: "Ergebnisbilder", references: "Referenzbilder", cards: "Dateien mit Karten- und Bildangaben" };
      notice = "In den Papierkorb verschoben: " + Object.entries(r).map(([k, n]) => `${n} ${names[k]}`).join(", ") + ".";
    } catch (e) {
      await reloadLists();
      // Bei 400 hat der Server vorher abgelehnt, sonst kann schon etwas verschoben sein.
      if (e.status === 400) throw e;
      throw new Error(`${e.message} Ein Teil kann schon verschoben sein. Schließe das Fenster und prüfe die Angaben.`);
    }
  }
  async function empty(confirm_text) {
    try {
      const r = await post("/api/trash/empty", { confirm_text });
      notice = `Endgültig gelöscht: ${r.deleted_files} ${r.deleted_files === 1 ? "Datei" : "Dateien"}.`;
    } catch (e) {
      await load();
      if (e.status === 400) throw e;
      throw new Error(`${e.message} Ein Teil kann schon gelöscht sein. Schließe das Fenster und prüfe die Angaben.`);
    }
  }
  async function done() {
    const kind = open;
    open = "";
    if (kind === "purge") {
      scopes = { results: false, references: false, cards: false };
      await reloadLists();
    } else await load();
  }
  const folders = "grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 gap-y-2.5 [&_dd]:text-right [&_dd]:tabular-nums [&_dt]:flex [&_dt]:flex-col [&_dt]:[overflow-wrap:anywhere]";
</script>

<section class="flex flex-col gap-5 rounded-2xl border border-bad-fill bg-bad-fill/5 p-6 max-md:p-4">
  <div class="flex items-center justify-between gap-3">
    <h2 class="flex items-center gap-2 text-lg font-semibold tracking-tight text-bad"><Icon name="alert" size={18} />Aufräumen und Papierkorb</h2>
    <Button variant="ghost" size="sm" disabled={loading} onclick={load}><Icon name="reload" size={16} />Neu laden</Button>
  </div>
  {#if notice}<Note tone="ok" icon="check">{notice}</Note>{/if}
  {#if error}<Note tone="warn">{error}</Note>{/if}

  {#if data}
    <div class="flex max-w-[78ch] flex-col gap-3">
      <h3 class="text-[15px] font-semibold">Alles in den Papierkorb</h3>
      <p class="text-muted">Verschiebt ganze Bereiche in _papierkorb. Dort bleiben die Dateien, bis du den Papierkorb endgültig leerst. Zurückholen kannst du sie im Dateimanager. Exportierte Kopien unter _export bleiben liegen.</p>
      <div>
        <Checkbox bind:checked={scopes.results} disabled={!counts.results} label="Ergebnisse der Galerie" hint="{images(counts.results)}, auch freigegebene" />
        <Checkbox bind:checked={scopes.references} disabled={!counts.references} label="Referenzbilder" hint="{images(counts.references)} samt ihren Begleitdateien" />
        <Checkbox bind:checked={scopes.cards} disabled={!counts.cards} label="Karten- und Bildangaben" hint="{counts.cards} {counts.cards === 1 ? 'Datei' : 'Dateien'}: Beschreibungen, Gruppen und eigene Bildinfos" />
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <Button variant="danger" disabled={!chosen.length || jobs || loading} onclick={() => start("purge")}><Icon name="trash" size={16} />Alles löschen …</Button>
        {#if jobs}<span class="text-[12.5px] text-muted">Geht erst, wenn kein Auftrag läuft oder wartet.</span>{/if}
      </div>
    </div>

    <div class="flex max-w-[78ch] flex-col gap-3 border-t border-line pt-5">
      <h3 class="text-[15px] font-semibold">Papierkorb</h3>
      {#if files}
        <dl class={folders}>
          {#each data.trash.filter((t) => t.files) as t}<dt class="font-mono text-[12.5px]">{bin(t.folder)}</dt><dd>{t.files} {t.files === 1 ? "Datei" : "Dateien"}, {num(t.mb)} MB</dd>{/each}
        </dl>
        <Note tone="bad">Endgültig leeren löscht diese Dateien für immer. Das lässt sich nicht rückgängig machen.</Note>
        <div><Button variant="danger" disabled={loading} onclick={() => start("empty")}><Icon name="trash" size={16} />Papierkorb endgültig leeren …</Button></div>
      {:else}
        <p class="text-muted">Der Papierkorb ist leer.</p>
      {/if}
    </div>
  {/if}
</section>

{#if open === "purge"}
  <TypedConfirm title="Alles in den Papierkorb verschieben?" phrase="ALLES LOESCHEN" confirm="Alles verschieben" {check} action={purge} ondone={done} onclose={() => (open = "")}>
    <p>Das wird mit allen Unterordnern verschoben:</p>
    <dl class={folders}>
      {#if chosen.includes("results")}<dt><b>Ergebnisse</b><span class="font-mono text-[12.5px]">{resultDir}</span></dt><dd>{images(counts.results)}</dd>{/if}
      {#if chosen.includes("references")}
        {#each data.purge.references as r}<dt><b>Referenzbilder</b><span class="font-mono text-[12.5px]">{r.folder}</span></dt><dd>{images(r.images)}</dd>{/each}
      {/if}
      {#if chosen.includes("cards")}
        <dt><b>Karten- und Bildangaben</b>{#each data.purge.references as r}<span class="font-mono text-[12.5px]">{r.folder}</span>{/each}</dt><dd>zusammen {counts.cards} {counts.cards === 1 ? "Datei" : "Dateien"}</dd>
      {/if}
    </dl>
    {#if chosen.includes("references") && chosen.includes("cards")}<p class="text-[12.5px] text-muted">Bildangaben wandern schon mit den Referenzbildern. Am Ende wird für die Angaben deshalb eine kleinere Zahl gemeldet.</p>{/if}
    <Note>Es wird in den Ordner _papierkorb verschoben, nicht endgültig gelöscht. Prüfe, ob wirklich nur diese Ordner gemeint sind.</Note>
  </TypedConfirm>
{:else if open === "empty"}
  <TypedConfirm title="Papierkorb endgültig leeren?" phrase="PAPIERKORB LEEREN" confirm="Endgültig löschen" final {check} action={empty} ondone={done} onclose={() => (open = "")}>
    <p>Zusammen {files} {files === 1 ? "Datei" : "Dateien"}, {num(size)} MB:</p>
    <dl class={folders}>
      {#each data.trash.filter((t) => t.files) as t}<dt class="font-mono text-[12.5px]">{bin(t.folder)}</dt><dd>{t.files} {t.files === 1 ? "Datei" : "Dateien"}, {num(t.mb)} MB</dd>{/each}
    </dl>
    <Note tone="bad">Diese Dateien werden für immer gelöscht. Das lässt sich nicht rückgängig machen.</Note>
  </TypedConfirm>
{/if}
