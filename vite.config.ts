import { defineConfig } from "vite";

// base is overridden for GitHub Pages in Phase 9 (VITE_BASE=/TestWebsite/)
export default defineConfig({
  base: process.env.VITE_BASE ?? "/",
  build: { target: "es2022", chunkSizeWarningLimit: 1200, sourcemap: false },
  server: { port: 5173, host: "127.0.0.1" },
});
