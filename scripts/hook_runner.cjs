#!/usr/bin/env node
"use strict";
/**
 * hook_runner.cjs — Cross-Platform Hook Launcher for .agent/hooks.json
 *
 * Resolves the workspace Python interpreter across Windows, macOS, and Linux
 * without requiring a global `python` symlink on POSIX systems (where often
 * only `python3` or `.venv/bin/python` is available) or hitting the Windows
 * Store `python3` alias on Windows.
 *
 * Forwards stdin, stdout, stderr, and exit code 1:1 to scripts/hook_dispatcher.py.
 */

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const ROOT_DIR = path.resolve(__dirname, "..");
const DISPATCHER = path.join(ROOT_DIR, "scripts", "hook_dispatcher.py");
const args = [DISPATCHER, ...process.argv.slice(2)];

const isWindows = process.platform === "win32";
const venvCandidates = isWindows
  ? [path.join(ROOT_DIR, ".venv", "Scripts", "python.exe")]
  : [
      path.join(ROOT_DIR, ".venv", "bin", "python"),
      path.join(ROOT_DIR, ".venv", "bin", "python3"),
    ];

const pathCandidates = isWindows
  ? ["python", "py"]
  : ["python3", "python"];

const candidates = [
  ...venvCandidates.filter((p) => fs.existsSync(p)),
  ...pathCandidates,
];

for (const pyBin of candidates) {
  const res = spawnSync(pyBin, args, {
    cwd: ROOT_DIR,
    stdio: "inherit",
    windowsHide: true,
  });

  if (res.error) {
    if (res.error.code === "ENOENT") {
      continue;
    }
    console.error(`[hook_runner] Failed to execute ${pyBin}: ${res.error.message}`);
    process.exit(1);
  }

  process.exit(typeof res.status === "number" ? res.status : 1);
}

console.error(
  "[hook_runner] No Python interpreter found (.venv, python3, or python)."
);
process.exit(1);
