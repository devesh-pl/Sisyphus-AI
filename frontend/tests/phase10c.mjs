import {chromium,expect} from "@playwright/test";

const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
try {
  const page=await browser.newPage();
  const url=process.env.LAB_URL;
  const evidence=await (await page.request.get(url+"/api/phase10c")).json();
  await page.goto(url+"/#pilot");
  await expect(page.getByRole("heading",{name:"Phase 10C Research"})).toBeVisible();
  if (evidence.episodes?.length) {
    await page.getByLabel("10C Episode").selectOption(evidence.episodes[0].id);
    await page.getByLabel("10C Landmark").selectOption("0");
    await expect(page.getByRole("heading",{name:evidence.episodes[0].id,exact:true})).toBeVisible();
  }
  if (process.env.PHASE10C_CAPTURE==="1") await page.screenshot({path:"outputs/phase-10c/screenshots/pilot.png",fullPage:true});
} finally { await browser.close(); }
