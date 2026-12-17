import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const IMAGES_DIR = path.resolve(process.cwd(), "../docs/images");

const SAMPLE_SNAPSHOT = `## Identity
- Maya Chen is a product strategy lead based in Lisbon.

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

test("DigitalMate phone opens with sample memory, memory sheet, history and screenshots", async ({ page }) => {
  fs.mkdirSync(IMAGES_DIR, { recursive: true });
  await page.goto("/");
  await expect(page.getByTestId("dm-phone")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Bring your memory to DigitalMate" })).toBeVisible();
  // The GUI is a DigitalMate surface, never a landing page.
  await expect(page.getByText("Move your context. Keep your memory where it belongs.")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Copy message" })).toBeVisible();
  const providerNames = await page.locator(".provider-card strong").allTextContents();
  expect(providerNames).toEqual([
    "Kimi",
    "Doubao",
    "Qwen",
    "DeepSeek",
    "Yuanbao",
    "Wenxiaoyan",
    "Xiaoyi",
    "Zhipu Qingyan",
    "iFlytek Spark",
    "MiniMax",
    "ChatGPT",
    "OpenAI Dots",
    "Claude",
    "Claude Duet",
    "Gemini",
    "Gemini Minis",
    "Meta Muse",
    "Copilot",
    "Grok",
    "Grok Bot",
    "Perplexity",
    "Mistral Le Chat",
  ]);
  const phone = page.getByTestId("dm-phone");
  await phone.screenshot({ path: path.join(IMAGES_DIR, "import.png") });

  await page.locator(".dm-tabbar").getByRole("link", { name: "Memory" }).click();
  await expect(page.getByTestId("dm-memory-profile")).toBeVisible();
  await expect(page.getByTestId("dm-profile-name")).toHaveText("Maya Chen");
  await expect(page.getByTestId("dm-memory-section").filter({ hasText: "Private — only you" })).toBeVisible();
  await expect(page.getByTestId("dm-memory-section").filter({ hasText: "Communication style" })).toBeVisible();
  await phone.screenshot({ path: path.join(IMAGES_DIR, "memory.png") });

  await page.locator(".dm-tabbar").getByRole("link", { name: "History" }).click();
  await expect(page.getByRole("heading", { name: "Everything you’ve brought in" })).toBeVisible();
  await expect(page.getByTestId("history-card").filter({ hasText: "Maya's memory from ChatGPT (fictional sample)" })).toBeVisible();
  await phone.screenshot({ path: path.join(IMAGES_DIR, "history.png") });

  await page.locator(".dm-tabbar").getByRole("link", { name: "Service" }).click();
  await expect(page.getByRole("heading", { name: "The import engine behind DigitalMate" })).toBeVisible();
  await expect(page.getByRole("link", { name: /MCP access/ })).toBeVisible();
  // Technical console screenshot stays in docs/images for reference, not in the README screenshots.
  await page.locator(".svc-metrics__note").evaluate((element) => {
    (element as HTMLElement).style.display = "none";
  });
  await page.screenshot({
    path: path.join(IMAGES_DIR, "service.png"),
    clip: { x: 0, y: 0, width: 1440, height: 660 },
  });
});

test("import from ChatGPT: prompt, trusted-click parse, review, add to DigitalMate memory", async ({ page, context, request }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/#/");
  await expect(page.getByRole("heading", { name: "Bring your memory to DigitalMate" })).toBeVisible();
  await page.getByTestId("provider-chatgpt").click();
  await expect(page.getByTestId("import-prompt")).toContainText("migrate context from one AI assistant to another");
  await page.getByTestId("copy-prompt").click();
  await expect(page.getByTestId("toast")).toContainText("Message copied");
  await expect(page.getByTestId("toast")).toBeHidden({ timeout: 8000 });
  await expect(page.getByTestId("open-provider")).toHaveAttribute("href", "https://chatgpt.com/");

  await page.getByTestId("raw-input").fill(SAMPLE_SNAPSHOT);
  await page.getByTestId("parse-answer").click();
  await expect(page.getByRole("heading", { name: "Choose what to import" })).toBeVisible();
  await expect(page.getByTestId("candidate-row")).toHaveCount(6);
  await expect(page.getByText("secret removed").first()).toBeVisible();
  await expect(page.getByText("inferred · confirm")).toBeVisible();
  await expect(page.locator(".dm-screen")).not.toContainText("may be truncated");
  await expect(page.locator('[data-testid="candidate-row"] input[type="checkbox"]:checked')).toHaveCount(4);
  const statements = await page
    .getByTestId("candidate-statement")
    .evaluateAll((elements) => elements.map((element) => (element as HTMLTextAreaElement).value));
  expect(statements.join(" ")).not.toContain("hunter2secret");
  // Live preview shows where DigitalMate will keep the selected memories.
  const preview = page.getByTestId("dm-preview");
  await expect(preview).toContainText("Maya Chen in DigitalMate");
  await expect(preview).toContainText("Background");
  await expect(preview).toContainText("Communication style");
  await expect(preview).toContainText("Current focus");
  await page.locator(".dm-screen").evaluate((element) => element.scrollTo(0, 0));
  await page.getByTestId("dm-phone").screenshot({ path: path.join(IMAGES_DIR, "review.png") });

  await page.getByTestId("add-to-digitalmate").click();
  await expect(page.getByTestId("done-panel")).toBeVisible();
  await expect(page.getByRole("heading", { name: /You’re all set, Maya Chen/ })).toBeVisible();
  await expect(page.getByTestId("dm-profile-name")).toHaveText("Maya Chen");
  await expect(page.getByTestId("dm-memory-section").filter({ hasText: "Current focus" })).toContainText("Atlas");
  await page.getByTestId("dm-phone").screenshot({ path: path.join(IMAGES_DIR, "done.png") });

  const transfers = (await (await request.get("/api/transfers")).json()).transfers;
  expect(transfers).toHaveLength(2);
  const imported = transfers.find((transfer: { demo: boolean }) => !transfer.demo);
  expect(imported.title).toContain("ChatGPT → DigitalMate");
  expect(imported.item_count).toBe(4);
  const detail = await (await request.get(`/api/transfers/${imported.id}`)).json();
  expect(JSON.stringify(detail)).not.toContain("hunter2secret");

  await page.getByTestId("view-memory").click();
  await expect(page).toHaveURL(new RegExp(`#/memory/${imported.id}`));
  await expect(page.getByTestId("dm-memory-profile")).toBeVisible();
  await expect(page.getByTestId("dm-memory-profile")).toContainText("From ChatGPT");
  await expect(page.getByTestId("dm-profile-name")).toHaveText("Maya Chen");
});

test("history: remove an import from DigitalMate", async ({ page, request }) => {
  await page.goto("/#/history");
  await expect(page.getByTestId("history-card")).toHaveCount(2);
  page.on("dialog", (dialog) => {
    void dialog.accept();
  });
  const sampleCard = page.getByTestId("history-card").filter({ hasText: "fictional sample" });
  await sampleCard.getByRole("button", { name: "Remove" }).click();
  await expect(page.getByTestId("history-card")).toHaveCount(1, { timeout: 15_000 });
  await expect(page.getByTestId("toast")).toContainText("Import removed");
  const transfers = (await (await request.get("/api/transfers")).json()).transfers;
  expect(transfers).toHaveLength(1);
  expect(transfers[0].demo).toBe(false);
  // Clean single-import memory screenshot for the README/hero (no sample switcher chip).
  await page.goto(`/#/memory/${transfers[0].id}`);
  await expect(page.getByTestId("dm-memory-profile")).toContainText("From ChatGPT");
  await expect(page.locator(".import-switcher")).toHaveCount(0);
  await page.getByTestId("dm-phone").screenshot({ path: path.join(IMAGES_DIR, "memory.png") });
});

test("service console: MCP token and import session detail with AI polish disabled", async ({ page }) => {
  await page.goto("/#/service");
  await expect(page.getByRole("heading", { name: "The import engine behind DigitalMate" })).toBeVisible();
  await page.getByRole("link", { name: /MCP access/ }).click();
  await expect(page.getByRole("heading", { name: "MCP connections" })).toBeVisible();

  await page.goto("/#/service/sessions");
  await page.getByRole("link", { name: "Open transfer" }).first().click();
  await expect(page).toHaveURL(/#\/service\/sessions\/tr_[a-z0-9]+/);
  await expect(page.getByTestId("built-pack")).toContainText("Portmemo context pack");
  await expect(page.getByTestId("built-pack")).toContainText("Atlas");
  await expect(page.getByTestId("ai-polish")).toBeDisabled();
  await page.locator("#token-label").fill("DM service agent");
  await page.getByTestId("create-token").click();
  await expect(page.getByTestId("raw-token-banner")).toContainText("psp_");

  await page.goto("/#/service/settings");
  await expect(page.getByRole("heading", { name: "Control, export, delete" })).toBeVisible();
  await expect(page.locator("table tbody tr").first()).toBeVisible();
});

test("offline PWA: DigitalMate shell and local draft survive an offline reload", async ({ page, context }) => {
  test.setTimeout(90_000);
  await page.goto("/#/");
  await expect(page.getByTestId("raw-input")).toBeVisible();
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
  });
  await page.reload({ waitUntil: "networkidle" });
  await expect(page.getByTestId("raw-input")).toBeVisible();
  const draftText = "## Identity\n- The user is offline-ready and edits drafts on this device.\n";
  await page.getByTestId("raw-input").fill(draftText);
  await page.waitForTimeout(150);
  await context.setOffline(true);
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator(".dm-offline")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByTestId("raw-input")).toHaveValue(draftText);
  await expect(page.getByTestId("parse-answer")).toBeDisabled();
  await context.setOffline(false);
});
