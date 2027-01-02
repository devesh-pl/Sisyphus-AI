import {chromium,expect} from "@playwright/test";
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
try{
 const page=await browser.newPage();
 const base=process.env.LAB_URL;
 await page.goto(base+"/#pilot");
 const r=page.getByRole("region",{name:"Phase 11 confirmatory findings"});
 await expect(r.getByText("2,115 verified cells across 666 layout families")).toBeVisible();
 await expect(r.getByText("inconclusive",{exact:true})).toHaveCount(2);
 for(const id of ["primary-h1","primary-h2","enrollment","withdrawal","representation","expenditure","transfer","calibration","persistence","resources"]){
   await r.getByLabel("Phase 11 research figure").selectOption(id);
   await expect(r.getByRole("img")).toHaveAttribute("src",new RegExp(id+"/svg$"));
   expect((await page.request.get(base+`/api/phase11/figures/${id}/csv`)).ok()).toBeTruthy();
 }
 expect((await page.request.post(base+"/api/phase11/results")).status()).toBe(405);
}finally{await browser.close();}
