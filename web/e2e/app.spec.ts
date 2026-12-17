import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const IMAGES_DIR = path.resolve(process.cwd(), "../docs/images");

const SAMPLE_SNAPSHOT = `## Identity
- The user is Maya Chen, a product strategy lead based in Lisbon.

## Communication preferences
- The user prefers concise, recommendation-first answers.
- The user dislikes preamble and filler. (inferred)
- My password: hunter2secret

## Ongoing projects
- Atlas is a pricing and packaging redesign targeting a Q2 launch.

## Working style & values
- Budget discussions should stay out of general brainstorms.
`;

test.describe.configure({ mode: "serial" });

test("first run: fictional demo onboarding, home and transfer screenshots", async ({ page }) => {
  fs.mkdirSync(IMAGES_DIR, { recursive: true });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Move your context to a new AI assistant/ })).toBeVisible();
  await page.screenshot({ path: path.join(IMAGES_DIR, "welcome.png"), fullPage: true });
  await page.getByTestId("try-demo").click();
  await expect(page.getByRole("heading", { name: /Move your context\. Keep your memory where it belongs\./ })).toBeVisible();
  await expect(page.getByText("Demo transfer — ChatGPT → Claude (fictional Maya)").first()).toBeVisible();
  await page.screenshot({ path: path.join(IMAGES_DIR, "home.png"), fullPage: true });

  await page.getByRole("link", { name: "Open" }).first().click();
  await expect(page.getByTestId("transfer-title")).toContainText("Demo transfer");
  await expect(page.getByTestId("save-handoff")).toBeVisible();
  await expect(page.getByTestId("built-pack")).toContainText("Portmemo context pack");
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(IMAGES_DIR, "transfer.png"), fullPage: true });

  // Create a read-only MCP token through the real UI; it must be shown exactly once.
  await page.locator("#token-label").fill("README screenshot agent");
  await page.getByTestId("create-token").click();
  await expect(page.getByTestId("raw-token-banner")).toContainText("psp_");
  const bannerText = await page.getByTestId("raw-token-banner").innerText();
  expect(bannerText).toMatch(/psp_[A-Za-z0-9_-]{20,}/);
});

test("new transfer: parse, review, build handoff and review screenshot", async ({ page, request }) => {
  await page.goto("/#/new");
  await expect(page.getByRole("heading", { name: /Copy over what your other AI already knows about you/ })).toBeVisible();
  // All assistant tabs must use English product names when the UI is English.
  for (const label of ["Canonical", "Chinese (general)", "Doubao", "Qwen", "Yuanbao", "Wenxiaoyan", "Xiaoyi"]) {
    await expect(page.getByRole("button", { name: label, exact: true })).toBeVisible();
  }
  await page.getByTestId("raw-input").fill(SAMPLE_SNAPSHOT);
  await page.getByTestId("parse-answer").click();
  await expect(page.getByTestId("candidate-row")).toHaveCount(6);
  await expect(page.getByText("secret removed").first()).toBeVisible();
  // The raw textarea keeps the user's paste locally, but no parsed candidate may contain the secret.
  const statements = await page
    .getByTestId("candidate-statement")
    .evaluateAll((elements) => elements.map((element) => (element as HTMLInputElement).value));
  expect(statements.join(" ")).not.toContain("hunter2secret");
  await expect(page.locator("main")).not.toContainText("may be truncated");
  await expect(page.getByText("inferred · low confidence")).toBeVisible();
  // Only explicit normal bullets start checked: 4 of 6 here (inferred and secret-touched are unchecked).
  await expect(page.locator('[data-testid="candidate-row"] input[type="checkbox"]:checked')).toHaveCount(4);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(IMAGES_DIR, "import-review.png"), fullPage: true });

  await page.getByTestId("build-transfer").click();
  await expect(page).toHaveURL(/#\/transfer\/tr_[a-z0-9]+/);
  const id = /\/transfer\/(tr_[a-z0-9]+)/.exec(page.url())?.[1];
  expect(id).toBeTruthy();
  await expect(page.getByTestId("transfer-title")).toContainText("ChatGPT → claude");
  await expect(page.getByTestId("built-pack")).toContainText("Atlas");
  await expect(page.getByTestId("built-pack")).toContainText("Portmemo context pack");
  await expect(page.locator("body")).not.toContainText("hunter2secret");
  const detail = await (await request.get(`/api/transfers/${id}`)).json();
  expect(detail.items).toHaveLength(4);
  expect(detail.packs).toHaveLength(1);
  expect(detail.packs[0].pack_type).toBe("work");
  expect(JSON.stringify(detail)).not.toContain("hunter2secret");
});

test("transfer session: build a second personal handoff and keep policy guards", async ({ page, request }) => {
  await page.goto("/#/transfers");
  await page.getByRole("link", { name: "Open transfer" }).first().click();
  await expect(page).toHaveURL(/#\/transfer\/tr_[a-z0-9]+/);
  const id = /\/transfer\/(tr_[a-z0-9]+)/.exec(page.url())?.[1];
  await expect(page.getByTestId("save-handoff")).toBeVisible();
  // Optional AI polish stays unavailable while the AI endpoint is off.
  await expect(page.getByTestId("ai-polish")).toBeDisabled();
  await page.getByTestId("handoff-purpose").selectOption("Personal admin");
  await page.getByTestId("handoff-pack-type").selectOption("personal");
  await expect(page.getByTestId("preview-pack")).toContainText("Purpose: Personal admin");
  await expect(page.getByTestId("preview-pack")).toContainText("Context: Personal");
  await page.getByTestId("save-handoff").click();
  await expect(page.getByTestId("toast")).toContainText("Handoff saved.");
  await expect(page.getByTestId("toast")).toBeHidden({ timeout: 8000 });
  const detail = await (await request.get(`/api/transfers/${id}`)).json();
  expect(detail.packs).toHaveLength(2);
  expect(detail.packs[1]).toMatchObject({ purpose: "Personal admin", pack_type: "personal" });
  await expect(page.getByRole("button", { name: /claude · Personal admin/ })).toBeVisible();
});

test("agents and settings pages render, audit is populated and screenshots are refreshed", async ({ page }) => {
  await page.goto("/#/agents");
  await expect(page.getByRole("heading", { name: "MCP connections" })).toBeVisible();
  await expect(page.getByText("README screenshot agent").first()).toBeVisible();
  await expect(page.getByText("/mcp", { exact: false }).first()).toBeVisible();
  await page.screenshot({ path: path.join(IMAGES_DIR, "agents.png"), fullPage: true });

  await page.goto("/#/settings");
  await expect(page.getByRole("heading", { name: "Control, export, delete" })).toBeVisible();
  await expect(page.getByText("Audit log")).toBeVisible();
  await expect(page.locator("table tbody tr").first()).toBeVisible();
  await expect(page.getByText("What leaves your machine: nothing by default.")).toBeVisible();
  await page.screenshot({ path: path.join(IMAGES_DIR, "settings.png"), fullPage: true });
});

test("offline PWA: cached shell loads and local draft is preserved", async ({ page, context }) => {
  test.setTimeout(90_000);
  await page.goto("/#/new");
  await expect(page.getByTestId("raw-input")).toBeVisible();
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
  });
  // Reload once so the service worker controls the page (and boot cache is populated).
  await page.reload({ waitUntil: "networkidle" });
  await expect(page.getByTestId("raw-input")).toBeVisible();
  const draftText = "## Identity\n- The user is offline-ready and edits drafts on this device.\n";
  await page.getByTestId("raw-input").fill(draftText);
  await page.waitForTimeout(150);
  await context.setOffline(true);
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator(".offline-banner")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByTestId("raw-input")).toHaveValue(draftText);
  await expect(page.getByTestId("parse-answer")).toBeDisabled();
  await expect(page.getByTestId("build-transfer")).toHaveCount(0);
  await context.setOffline(false);
});
