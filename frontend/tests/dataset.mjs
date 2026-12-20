/** Exercise all nine filters, six detail tables and deep replay links against the disposable import. */
import { chromium, expect } from "@playwright/test";
import { mkdirSync } from "node:fs";
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME_PATH ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
  });
  await page.goto(process.env.LAB_URL + "/#dataset");
  await expect(page.getByText(/40 imported · 40 verified/)).toBeVisible();
  const pick = (k, v) => page.getByLabel(k, { exact: true }).selectOption(v);
  for (const [k, v] of Object.entries({
    game: "dungeon",
    model: "qwen2.5-1.5b-instruct-q4_k_m.gguf",
    layout: "tutorial",
    orientation: "original",
    source: "autonomous",
    outcome: "technical_failure",
    phase: "7",
    budget: "12",
    eligibility: "engineering only",
  }))
    await pick(k, v);
  await expect(
    page.locator(".dataset section").first().locator("tbody tr"),
  ).toHaveCount(2);
  await expect(
    page.getByText("invalid", { exact: true }).first(),
  ).toBeVisible();
  if (process.env.DATASET_CAPTURE === "1") {
    mkdirSync("outputs/phase-08/screenshots", { recursive: true });
    await page.screenshot({
      path: "outputs/phase-08/screenshots/dungeon-attempts.png",
      fullPage: true,
    });
  }
  await pick("Record table", "transitions");
  await expect(page.getByText("No records.")).toBeVisible();
  for (const [v, key] of Object.entries({
    failure_events: "event",
    observable_features: "elapsed",
    solver_evaluations: "physical",
    prediction_targets: "horizon",
  })) {
    await pick("Record table", v);
    await expect(
      page.getByRole("columnheader", { name: key, exact: true }).first(),
    ).toBeVisible();
  }
  if (process.env.DATASET_CAPTURE === "1")
    await page.screenshot({
      path: "outputs/phase-08/screenshots/target-availability.png",
      fullPage: true,
    });
  await page.getByRole("link", { name: "Open episode replay" }).click();
  await expect(
    page.getByRole("heading", { name: "Episode Replay", exact: true }),
  ).toBeVisible();
  console.log(
    "PASS dataset explorer: filters, attempts, zero transitions, evaluation, targets and replay",
  );
} finally {
  await browser.close();
}
