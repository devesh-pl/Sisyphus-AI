import {chromium,expect} from "@playwright/test";
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
try{
  const page=await browser.newPage();
  const base=process.env.LAB_URL;
  const actual=await (await page.request.get(base+"/api/phase10e")).json();
  await page.goto(base+"/#pilot");
  const monitor=page.getByRole("heading",{name:"Phase 10E Full Enrollment Monitor"}).locator("..");
  await expect(monitor).toBeVisible();
  if(actual.progress.planned) await expect(monitor.getByText(/\d+ \/ 3780/)).toBeVisible();
  if(process.env.PHASE10E_CAPTURE==="1") await monitor.screenshot({path:"outputs/phase-10e/screenshots/monitor.png"});
}finally{await browser.close();}
