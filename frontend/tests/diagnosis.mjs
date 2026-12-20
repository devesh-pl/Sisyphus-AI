import { chromium, expect } from "@playwright/test";
import { mkdirSync } from "node:fs";
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME_PATH ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
  });
  await page.goto(process.env.LAB_URL + "/#diagnosis");
  await page.getByLabel("Game", { exact: true }).selectOption("puzzle");
  await page.getByLabel("Category", { exact: true }).selectOption("F03");
  await page.getByRole("button", { name: "Before decisive action" }).click();
  await expect(page.getByText(/Boundary 0 of/)).toBeVisible();
  await page.getByLabel("Alternative").selectOption("LEFT");
  await expect(page.getByText(/Shortest witness/)).toBeVisible();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByText(/Boundary 1 of/)).toBeVisible();
  await page.getByRole("button", { name: "Previous", exact: true }).click();
  if (process.env.DIAGNOSIS_CAPTURE === "1") {
    mkdirSync("outputs/phase-09/screenshots", { recursive: true });
    await page.screenshot({
      path: "outputs/phase-09/screenshots/puzzle-decision.png",
    });
  }
  console.log(
    "PASS diagnosis filter, decisive boundary, alternative, witness and replay controls",
  );
} finally {
  await browser.close();
}
