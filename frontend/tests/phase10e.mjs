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
    const variants=await page.request.get(base+"/api/phase10e/closeout/representations?arm=R1");
    if(variants.ok()){
      const source=await variants.json();
      expect(source.total).toBe(270);
      await final.getByLabel("Research topic").selectOption("3");
      const table=final.getByRole("region",{name:"Representation variants"});
      await table.getByLabel("arm",{exact:true}).selectOption("R1");
      await expect(table.getByText("270 variants", {exact:false})).toBeVisible();
      await table.getByLabel("LEAVE disagreement").selectOption("true");
      await expect(table.getByText("100 variants", {exact:false})).toBeVisible();
      await table.getByRole("button",{name:"Next page"}).click();
      await expect(table.getByRole("button",{name:"Previous page"})).toBeEnabled();
      if(process.env.PHASE10E_FINAL_CAPTURE==="1"){
        await table.screenshot({path:"outputs/phase-10e/final/screenshots/representation.png"});
      }
      await final.getByLabel("Research topic").selectOption("0");
    }
    if(process.env.PHASE10E_CLOSEOUT_CAPTURE==="1"){
      await final.screenshot({path:"outputs/phase-10e/closeout/screenshots/calibration.png"});
      await final.getByLabel("Research figure").selectOption("1");
      await final.screenshot({path:"outputs/phase-10e/closeout/screenshots/enrollment.png"});
    }
  }
  if(process.env.PHASE10E_CAPTURE==="1") await monitor.screenshot({path:"outputs/phase-10e/screenshots/monitor.png"});
}finally{await browser.close();}
