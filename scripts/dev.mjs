
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

const root = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  ".."
);

const isWindows = process.platform === "win32";

const python = path.join(
  root,
  ".venv",
  isWindows ? "Scripts/python.exe" : "bin/python"
);

const npm = isWindows ? "npm.cmd" : "npm";

if (!existsSync(python)) {
  console.error("Python environment not found:", python);
  console.error("Create the project virtual environment first.");
  process.exit(1);
}

const tasks = [
  {
    name: "API",
    command: python,
    args: [
      "-m", "uvicorn",
      "app.main:app",
      "--reload",
      "--port", "8000"
    ],
    cwd: path.join(root, "services", "backend")
  },
  {
    name: "WEB",
    command: npm,
    args: ["run", "dev:web"],
    cwd: root
  },
  {
    name: "DEMO",
    command: npm,
    args: ["run", "dev:demo"],
    cwd: root
  }
];

const children = [];
let stopping = false;

function stopAll(exitCode = 0) {
  if (stopping) return;
  stopping = true;

  console.log("\nStopping ElderEase services...");

  for (const child of children) {
    if (!child.pid) continue;

    if (isWindows) {
      const killer = spawn(
        "taskkill",
        ["/pid", String(child.pid), "/T", "/F"],
        { stdio: "ignore", windowsHide: true }
      );
      killer.on("error", () => {});
    } else {
      child.kill("SIGTERM");
    }
  }

  setTimeout(() => process.exit(exitCode), 700);
}

process.on("SIGINT", () => stopAll(0));
process.on("SIGTERM", () => stopAll(0));

for (const task of tasks) {
  console.log(`Starting ${task.name}...`);

  const child = spawn(task.command, task.args, {
    cwd: task.cwd,
    shell: isWindows && task.command === npm,
    windowsHide: true,
    stdio: ["inherit", "pipe", "pipe"]
  });

  children.push(child);

  child.stdout?.on("data", data => {
    process.stdout.write(`[${task.name}] ${data}`);
  });

  child.stderr?.on("data", data => {
    process.stderr.write(`[${task.name}] ${data}`);
  });

  child.on("error", error => {
    console.error(`${task.name} failed:`, error.message);
    stopAll(1);
  });

  child.on("exit", code => {
    if (!stopping) {
      console.error(`${task.name} stopped unexpectedly (code ${code}).`);
      stopAll(code || 1);
    }
  });
}

console.log("\nElderEase AI services are starting.");
console.log("Website:  http://localhost:5173");
console.log("Practice: http://localhost:5174");
console.log("API:      http://localhost:8000/docs");
console.log("\nPress Ctrl+C to stop all services.\n");
