import { defineConfig } from "@playwright/test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const WEB_DIR = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PW_PORT || 8787);
const HOME = process.env.PW_HOME || fs.mkdtempSync(path.join(os.tmpdir(), "portmemo-pw-"));
const localWindowsExe = path.resolve(WEB_DIR, "../.venv/Scripts/portmemo.exe");
const serveCommand =
  process.env.PORTMEMO_SERVE_CMD ||
  (process.platform === "win32" && fs.existsSync(localWindowsExe)
    ? `"${localWindowsExe}" serve --host 127.0.0.1 --port ${PORT}`
    : `portmemo serve --host 127.0.0.1 --port ${PORT}`);

const channel = process.env.PW_CHANNEL || (process.platform === "win32" && !process.env.CI ? "msedge" : undefined);

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    viewport: { width: 1440, height: 1000 },
    ...(channel ? { channel } : {}),
  },
  webServer: {
    command: serveCommand,
    url: `http://127.0.0.1:${PORT}/api/health`,
    reuseExistingServer: false,
    timeout: 120_000,
    env: {
      ...(process.env as Record<string, string>),
      PORTMEMO_HOME: HOME,
      PORTMEMO_HOST: "127.0.0.1",
      PORTMEMO_PORT: String(PORT),
      PYTHONUTF8: "1",
      PYTHONPATH: "",
    },
  },
});
