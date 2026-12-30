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
  const closeout=await (await page.request.get(base+"/api/phase10e/closeout")).json();
  if(closeout.verification){
    const final=page.getByRole("region",{name:"Closeout results"});
    await expect(final.getByRole("heading",{name:"Phase 10E Final Results"})).toBeVisible();
    if(closeout.figures?.some(f=>f.id===68&&f.status==="GENERATED")){
      await final.getByLabel("Research figure").selectOption("68");
      await expect(final.getByRole("img",{name:"Calibration by held-out risk decile"})).toBeVisible();
    }
    const roster=await (await page.request.get(base+"/api/phase10e/closeout/sessions?game=vault")).json();
    if(roster.ids?.length){
      await final.getByText("Inspect a saved decision").click();
      await final.getByLabel("Session ID").fill(roster.ids[0]);
      await final.getByRole("button",{name:"Load decision"}).click();
      await expect(final.getByText(/^Accepted action /)).toBeVisible();
      await final.getByText("Inspect a saved decision").click();
    }
    if(process.env.PHASE10E_CLOSEOUT_CAPTURE==="1"){
      await final.screenshot({path:"outputs/phase-10e/closeout/screenshots/calibration.png"});
      await final.getByLabel("Research figure").selectOption("1");
      await final.screenshot({path:"outputs/phase-10e/closeout/screenshots/enrollment.png"});
    }
  }
  if(process.env.PHASE10E_CAPTURE==="1") await monitor.screenshot({path:"outputs/phase-10e/screenshots/monitor.png"});
}finally{await browser.close();}
