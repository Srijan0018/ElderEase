#!/usr/bin/env node
/** Build the MV3 extension into apps/extension/dist using esbuild. */

import { context, build } from "esbuild";
import { cp, mkdir, readFile, rm } from "node:fs/promises";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const dist = path.join(root, "dist");
const watch = process.argv.includes("--watch");

const manifestPath = path.join(root, "manifest.json");
const manifest = JSON.parse(await readFile(manifestPath, "utf8"));

// Fail fast on an invalid manifest rather than shipping a broken extension.
if (manifest.manifest_version !== 3) throw new Error("manifest.json must be Manifest V3");
if (!manifest.background?.service_worker) throw new Error("manifest.json is missing the service worker");
for (const size of [16, 32, 48, 128]) {
  if (!manifest.icons?.[String(size)]) throw new Error(`manifest.json is missing the ${size}px icon`);
}

await rm(dist, { recursive: true, force: true });
await mkdir(dist, { recursive: true });

const shared = {
  bundle: true,
  target: "chrome116",
  logLevel: "info",
  loader: { ".css": "text" },
  legalComments: "none",
  sourcemap: false,
};

const configs = [
  {
    ...shared,
    entryPoints: [path.join(root, "src/background.ts")],
    outfile: path.join(dist, "background.js"),
    format: "esm",
  },
  {
    ...shared,
    entryPoints: [path.join(root, "src/content/index.ts")],
    outfile: path.join(dist, "content.js"),
    format: "iife",
  },
  {
    ...shared,
    entryPoints: [path.join(root, "src/popup/popup.ts")],
    outfile: path.join(dist, "popup.js"),
    format: "iife",
  },
  {
    ...shared,
    entryPoints: [path.join(root, "src/options/options.ts")],
    outfile: path.join(dist, "options.js"),
    format: "iife",
  },
];

async function copyStatic() {
  await cp(manifestPath, path.join(dist, "manifest.json"));
  await cp(path.join(root, "src/popup/popup.html"), path.join(dist, "popup.html"));
  await cp(path.join(root, "src/popup/popup.css"), path.join(dist, "popup.css"));
  await cp(path.join(root, "src/options/options.html"), path.join(dist, "options.html"));
  await cp(path.join(root, "src/options/options.css"), path.join(dist, "options.css"));
  await cp(path.join(root, "public/icons"), path.join(dist, "icons"), { recursive: true });
}

await copyStatic();

if (watch) {
  const contexts = await Promise.all(configs.map((config) => context(config)));
  await Promise.all(contexts.map((ctx) => ctx.watch()));
  console.log("ElderEase extension: watching for changes (reload the unpacked extension to see them).");
} else {
  await Promise.all(configs.map((config) => build(config)));
  console.log("ElderEase extension built into apps/extension/dist");
  console.log("Load it with chrome://extensions → Developer mode → Load unpacked → apps/extension/dist");
}
