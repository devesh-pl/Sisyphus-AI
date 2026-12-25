import {chromium, expect} from "@playwright/test";

const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
});
try {
  const page = await browser.newPage();
  const base = process.env.LAB_URL;
  const evidence = await (await page.request.get(base + "/api/timing")).json();
  await page.goto(base + "/#pilot");
  await expect(page.getByRole("heading", {name:"Intervention Timing and Abandonment"})).toBeVisible();
  if (evidence.histories.length) {
    await page.getByLabel("Timing history").selectOption(evidence.histories[0].id);
    await page.getByLabel("Timing landmark").selectOption("0");
    await expect(page.getByText("Inflation inapplicable",{exact:false})).toBeVisible();
  }
  if (process.env.TIMING_CAPTURE === "1") {
    await page.screenshot({path:"outputs/phase-10b/screenshots/intervention-timing.png",fullPage:true});
  }
} finally {
  await browser.close();
}
