import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";

// API-Adresse fuer den Dev-Server (Port wie in config/local.toml [ui] port).
const api = process.env.STUDIO_API || "http://127.0.0.1:8765";

export default defineConfig({
  plugins: [svelte()],
  base: "./",
  build: {
    // Das Ergebnis wird mitversioniert, damit der Betrieb ohne Node laeuft.
    outDir: process.env.STUDIO_UI_OUT || fileURLToPath(new URL("../static", import.meta.url)),
    emptyOutDir: true,
    assetsInlineLimit: 0,
  },
  server: { host: "127.0.0.1", port: 5173, proxy: { "/api": { target: api, changeOrigin: true } } },
});
