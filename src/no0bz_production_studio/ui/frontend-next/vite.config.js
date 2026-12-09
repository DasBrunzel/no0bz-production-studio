import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import tailwindcss from "@tailwindcss/vite";

// API-Adresse fuer den Dev-Server (Port wie in config/local.toml [ui] port).
const api = process.env.STUDIO_API || "http://127.0.0.1:8765";
const old = fileURLToPath(new URL("../frontend/src", import.meta.url));

// Das neue Frontend nutzt die Logik des alten (API-Client, Store, Router, Modulliste) unveraendert mit,
// damit beide dasselbe Verhalten haben. Nur Darstellung und Bedienung sind neu.
export default defineConfig({
  plugins: [tailwindcss(), svelte()],
  base: "./",
  resolve: { alias: { "@old": old, "@lib": `${old}/lib` } },
  build: {
    // Wird mitversioniert, damit der Betrieb ohne Node laeuft. Das Studio liefert es unter /next/ aus.
    outDir: process.env.STUDIO_UI_OUT || fileURLToPath(new URL("../static-next", import.meta.url)),
    emptyOutDir: true,
    assetsInlineLimit: 0,
  },
  server: {
    host: "127.0.0.1",
    port: 5174,
    fs: { allow: [".." ] },
    proxy: { "/api": { target: api, changeOrigin: true } },
  },
});
