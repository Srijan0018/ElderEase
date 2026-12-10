import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));

/**
 * In development the web app calls `/api/v1/...` and Vite proxies it to the
 * FastAPI backend, so the browser only ever talks to its own origin (works in
 * the Arena preview and on any developer laptop without CORS surprises).
 */
const backend = process.env.BACKEND_API_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    allowedHosts: true,
    port: 5173,
    strictPort: true,
    fs: {
      // Shared design tokens live outside this app's root.
      allow: [resolve(here, "../..")],
    },
    proxy: {
      "/api": {
        target: backend,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
