import { defineConfig } from "vite";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  server: {
    host: "0.0.0.0",
    allowedHosts: true,
    port: 5174,
    strictPort: true,
    fs: {
      // The shared design tokens live outside this app's root.
      allow: [resolve(here, "../..")],
    },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
});
