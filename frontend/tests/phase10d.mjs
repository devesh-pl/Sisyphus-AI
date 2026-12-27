import {chromium,expect} from "@playwright/test";

const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
try{
  const page=await browser.newPage();
  const base=process.env.LAB_URL;
  const evidence=await (await page.request.get(base+"/api/phase10d")).json();
  await page.goto(base+"/#pilot");
  await expect(page.getByRole("heading",{name:"Phase 10D Measurement and Long-Horizon Study"})).toBeVisible();
  if(evidence.episodes?.length){
    await page.getByLabel("10D Episode").selectOption(evidence.episodes[0].id);
    await page.getByLabel("10D Decision").fill("1");
    await expect(page.getByRole("heading",{name:evidence.episodes[0].id,exact:true})).toBeVisible();
  }
  if(process.env.PHASE10D_CAPTURE==="1") await page.screenshot({path:"outputs/phase-10d/screenshots/research.png",fullPage:true});
}finally{await browser.close();}
