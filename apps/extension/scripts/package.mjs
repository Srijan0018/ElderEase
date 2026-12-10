#!/usr/bin/env node
/** Zip the built extension for manual installation / Chrome Web Store review. */

import { spawn } from "node:child_process";
import { mkdir, readFile } from "node:fs/promises";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const manifest = JSON.parse(await readFile(path.join(root, "manifest.json"), "utf8"));
const releaseDir = path.join(root, "release");
const output = path.join(releaseDir, `elderease-extension-${manifest.version}.zip`);

await mkdir(releaseDir, { recursive: true });

function run(command, args, options = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { stdio: "inherit", ...options });
    child.on("error", reject);
    child.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`${command} exited with ${code}`))));
  });
}

try {
  await run("zip", ["-r", output, "."], { cwd: path.join(root, "dist") });
  console.log(`Created ${output}`);
} catch {
  console.log("The 'zip' command is unavailable. On Windows PowerShell run:");
  console.log(
    `  Compress-Archive -Path "${path.join(root, "dist")}\\*" -DestinationPath "${output.replace(/\.zip$/, ".zip")}"`
  );
}
