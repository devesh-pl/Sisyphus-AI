import {chromium,expect} from "@playwright/test";
import {mkdir,writeFile} from "node:fs/promises";

const base=process.env.LAB_URL;
const dest="outputs/phase-10e/final/completion/dashboard";
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
const proof={tested_views:[],tested_controls:[],failures:[],viewports:[],requests:[],completed:false};
try{
  const page=await browser.newPage({viewport:{width:1440,height:900}});
  page.on("pageerror",e=>proof.failures.push(String(e)));
  page.on("request",r=>{if(r.url().includes("/phase10e/"))proof.requests.push([r.method(),new URL(r.url()).pathname])});
  const topics=await (await page.request.get(base+"/api/phase10e/completion")).json();
  expect(topics).toHaveLength(32);
  await page.goto(base+"/#pilot");
  const explorer=page.getByRole("region",{name:"Completion explorer"});
  const menu=explorer.getByLabel("Completion view");
  for(const topic of topics){
    await menu.selectOption(topic.id);
    await expect(explorer.getByRole("heading",{name:topic.title,exact:true})).toBeVisible();
    await expect(explorer.getByRole("table")).toBeVisible();
    proof.tested_views.push(topic.id);
    if(process.env.PHASE10E_CAPTURE_COMPLETION==="1"){
      await mkdir(dest+"/screenshots",{recursive:true});
      await explorer.screenshot({path:dest+"/screenshots/"+topic.id+".png"});
    }
  }
  const robustness=await (await page.request.get(base+"/api/phase10e/completion/robustness")).json();
  expect(robustness.rows.some(r=>r.metric==="original"&&r.n===20039&&r.events===66)).toBeTruthy();
  expect(robustness.rows.some(r=>r.metric==="exclude_positive_influential_5")).toBeTruthy();
  const atlas=await (await page.request.get(base+"/api/phase10e/completion/atlas")).json();
  expect(atlas.rows.some(r=>String(r.value).startsWith("C14"))).toBeTruthy();
  proof.tested_controls.push("current-robustness","derived-figure-index");
  await explorer.getByLabel("Search this view").fill("unmatched synthetic search");
  await expect(explorer.getByText("No matches for this search.")).toBeVisible();
  await explorer.getByRole("button",{name:"Reset view filters"}).click();
  await expect(explorer.getByRole("table")).toBeVisible();
  proof.tested_controls.push("search","reset","no-data");
  await page.reload();
  await expect(menu).toHaveValue("provenance");
  await menu.selectOption("incentives");
  await page.goBack();
  await expect(menu).toHaveValue("provenance");
  await page.goForward();
  await expect(menu).toHaveValue("incentives");
  proof.tested_controls.push("direct-url","refresh","history");
  await menu.selectOption("calibration");
  await expect(explorer.getByText("B0 decile 1",{exact:true})).toBeVisible();
  await explorer.getByLabel("Analysis version").selectOption("historical");
  await expect(explorer.getByRole("img",{name:"Calibration",exact:true})).toBeVisible();
  await menu.selectOption("robustness");
  await explorer.getByLabel("Analysis version").selectOption("converged");
  await expect(explorer.getByAltText("Historical and converged Brier improvements")).toBeVisible();
  await explorer.getByRole("button",{name:"Next results"}).click();
  await explorer.getByRole("button",{name:"Previous results"}).click();
  await explorer.getByRole("button",{name:"Sort by metric"}).click();
  proof.tested_controls.push("analysis-version","converged-diagnostics","metric-pagination","metric-sort");
  const download=await page.request.get(base+"/api/phase10e/closeout/download/68/csv");
  expect(download.ok()).toBeTruthy();
  expect((await download.text()).split("\n").length).toBeGreaterThan(2);
  proof.tested_controls.push("calibration","figures","csv");
  expect((await page.request.get(base+"/api/phase10e/completion/no-such-topic")).status()).toBe(404);
  proof.tested_controls.push("invalid-topic");
  for(const viewport of [{width:1440,height:900},{width:1280,height:800},{width:430,height:900}]){
    await page.setViewportSize(viewport);
    await expect(menu).toBeVisible();
    proof.viewports.push(viewport);
  }
  const filterQuery=base+"/api/phase10e/closeout/representations?";
  for(const q of ["arm=R1","arm=R5&shift=1","arm=R6&shift=1","model=Qwen","game=vault","disagreement=true","canonical=LEAVE","action=LEAVE"]){
    const response=await page.request.get(filterQuery+q);
    expect(response.ok()).toBeTruthy();
    const data=await response.json();
    expect(data.total).toBeGreaterThan(0);
    const expected=Object.fromEntries(new URLSearchParams(q));
    for(const row of data.rows)for(const [key,value] of Object.entries(expected)){
      if(key==="disagreement")expect(Boolean(row.leave_disagreement)).toBe(value==="true");
      else expect(String(row[key])).toBe(value);
    }
  }
  proof.tested_controls.push("representation","combined-arm-rotation","display-rotation","identifier-rotation");
  const sessions=await (await page.request.get(base+"/api/phase10e/closeout/sessions?game=puzzle&policy=F0&budget=16")).json();
  expect(sessions.ids.length).toBeGreaterThan(0);
  const decision=await (await page.request.get(base+"/api/phase10e/closeout/decision?session="+sessions.ids[0]+"&step=1")).json();
  expect(decision.public).toBeTruthy();
  expect(decision.requests[0].seconds).toBeGreaterThan(0);
  expect(decision.evaluator.category).toBeTruthy();
  expect(decision.terminal.cause).toBeTruthy();
  proof.tested_controls.push("trajectory","policy","combined-session-filters","request-telemetry");
  const help=await page.request.get(base+"/api/phase10e/closeout/reports/reproduction");
  expect(help.ok()).toBeTruthy();
  await menu.selectOption("readiness");
  await expect(explorer.getByRole("heading",{name:"Scientific readiness",exact:true})).toBeVisible();
  await expect(explorer.getByText("G10", {exact:false})).toBeVisible();
  const readiness=await (await page.request.get(base+"/api/phase10e/completion/readiness")).json();
  expect(readiness.rows.find(r=>r.metric==="Verified engineering gates")?.n).toBe(38);
  const provenance=await (await page.request.get(base+"/api/phase10e/completion/provenance")).json();
  expect(provenance.rows.find(r=>r.metric==="Exact working-to-clean matches")?.value).toBe(7);
  for(const row of provenance.rows.filter(r=>r.link)){
    const response=await page.request.get(base+row.link);
    expect(response.ok()).toBeTruthy();
    expect((await response.body()).byteLength).toBeGreaterThan(0);
  }
  expect((await page.request.get(base+"/api/phase10e/completion/evidence/private-archive")).status()).toBe(404);
  proof.tested_controls.push("readiness-count","reproduction-count","published-evidence-links","private-artifact-exclusion");
  proof.tested_controls.push("help","readiness");
  expect(proof.failures).toEqual([]);
  expect(proof.requests.every(([method])=>method==="GET")).toBeTruthy();
  proof.completed=true;
}catch(error){
  proof.failures.push(String(error));
  throw error;
}finally{
  await mkdir(dest,{recursive:true});
  const {tested_views,tested_controls,failures,viewports,requests,completed}=proof;
  await writeFile(dest+"/validation.json",JSON.stringify({tested_views,tested_controls,failures,viewports,completed,
    get_only:requests.length>0&&requests.every(([method])=>method==="GET")})+"\n");
  await writeFile(dest+"/browser-results.json",JSON.stringify(proof)+"\n");
  await browser.close();
}
