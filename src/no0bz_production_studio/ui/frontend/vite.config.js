import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import tailwindcss from "@tailwindcss/vite";

// API-Adresse fuer den Dev-Server (Port wie in config/local.toml [ui] port).
const api = process.env.STUDIO_API || "http://127.0.0.1:8765";
const src = fileURLToPath(new URL("./src", import.meta.url));

// Zustand, API-Client, Router und Modulliste liegen in src/lib, Darstellung in src/ui, src/pages usw.
export default defineConfig({
  plugins: [tailwindcss(), svelte()],
  base: "./",
  resolve: { alias: { "@lib": `${src}/lib`, "@ui": `${src}/ui` } },
  build: {
    // Wird mitversioniert, damit der Betrieb ohne Node laeuft. Das Studio liefert es unter / aus.
    outDir: process.env.STUDIO_UI_OUT || fileURLToPath(new URL("../static", import.meta.url)),
    emptyOutDir: true,
    assetsInlineLimit: 0,
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: { "/api": { target: api, changeOrigin: true } },
  },
});
