import {chromium, expect} from "@playwright/test";
const browser = await chromium.launch({executablePath:process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
try {
  const page=await browser.newPage();
  const base=process.env.LAB_URL;
  const data=await (await page.request.get(base+"/api/pilot")).json();
  await page.goto(base+"/#pilot");
  if (data.schedule.length) {
    const c=data.schedule.find(c=>Object.keys(c.branches).length) || data.schedule[0];
    await page.getByLabel("Common prefix").selectOption(c.id);
    await expect(page.getByRole("heading",{name:"Common histories"}).locator("..").locator("tbody tr")).toHaveCount(Object.keys(c.branches).length);
    await expect(page.getByText("Confirmatory cohort empty",{exact:false})).toBeVisible();
    if (process.env.PILOT_CAPTURE==="1") await page.screenshot({path:"outputs/phase-10/screenshots/matched-feedback.png",fullPage:true});
  } else await expect(page.getByText("Run pilot analysis",{exact:false})).toBeVisible();
} finally { await browser.close(); }
