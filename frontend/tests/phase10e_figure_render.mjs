import {chromium} from "@playwright/test";
import {createHash} from "node:crypto";
import {readFile, writeFile} from "node:fs/promises";
import {resolve} from "node:path";

const root=resolve("outputs/phase-10e");
const completed=root+"/final/completion/figures";
const manifest=JSON.parse(await readFile(completed+"/manifest.json","utf8"));
const historical=manifest.historical.map(r=>({id:String(r.id).padStart(2,"0"),dir:root+"/closeout/figures",files:r.files}));
const derived=manifest.new.map(r=>({id:r.id,dir:completed,files:r.file}));
const bounds={average:5, significant:0.045};
const results=[];
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"});
try {
  const page=await browser.newPage();
  for (const {id,dir,files} of [...historical,...derived]) {
    const png=await readFile(dir+"/"+id+".png");
    const svg=await readFile(dir+"/"+id+".svg");
    const fingerprints={png:createHash("sha256").update(png).digest("hex"),svg:createHash("sha256").update(svg).digest("hex")};
    if(fingerprints.png!==files.png || fingerprints.svg!==files.svg) throw new Error("Figure changed: "+id);
    const rendered=await page.evaluate(async ({png,svg})=>{
      const load=async(data,mime)=>{
        const result=new Image();
        result.src="data:"+mime+";base64,"+data;
        await result.decode();
        return result;
      };
      const raster=await load(png,"image/png");
      const vector=await load(svg,"image/svg+xml");
      const width=820;
      const height=Math.round(width*raster.naturalHeight/raster.naturalWidth);
      const aspectDelta=Math.abs(raster.naturalWidth/raster.naturalHeight-vector.naturalWidth/vector.naturalHeight);
      const canvas=document.createElement("canvas");
      canvas.width=width;
      canvas.height=height;
      const view=canvas.getContext("2d",{willReadFrequently:true});
      const pixels=image=>{
        view.fillStyle="white";
        view.fillRect(0,0,width,height);
        view.drawImage(image,0,0,width,height);
        return view.getImageData(0,0,width,height).data;
      };
      const compare=(a,b)=>{
        let total=0, significant=0;
        for(let i=0;i<a.length;i+=4) {
          const delta=Math.max(Math.abs(a[i]-b[i]),Math.abs(a[i+1]-b[i+1]),Math.abs(a[i+2]-b[i+2]));
          total+=delta;
          if(delta>50) significant++;
        }
        return {average:total/(a.length/4),significant:significant/(a.length/4)};
      };
      // Average adjacent samples so different antialias kernels do not
      // dominate the format comparison. Larger plot features stay visible.
      const downsample=source=>{
        const result=[];
        for(let y=0;y+2<height;y+=3) for(let x=0;x+2<width;x+=3) {
          for(let channel=0;channel<3;channel++) {
            let sum=0;
            for(let dy=0;dy<3;dy++) for(let dx=0;dx<3;dx++)
              sum+=source[((y+dy)*width+x+dx)*4+channel];
            result.push(sum/9);
          }
          result.push(255);
        }
        return result;
      };
      const a=pixels(raster), b=pixels(vector);
      return {width,height,aspectDelta,raw:compare(a,b),...compare(downsample(a),downsample(b))};
    },{png:png.toString("base64"),svg:svg.toString("base64")});
    results.push({id,...fingerprints,...rendered,passed:rendered.aspectDelta<.04&&
        rendered.average<=bounds.average&&rendered.significant<=bounds.significant});
  }
  await writeFile(completed+"/render-validation.json",JSON.stringify({browser:browser.version(),bounds,comparisonBlockPixels:3,results})+"\n");
  if(results.some(r=>!r.passed)) {
    console.log(results.filter(r=>!r.passed));
    process.exitCode=1;
  } else {
    console.log("Compared "+results.length+" PNG and SVG figure pairs in Chrome");
  }
} finally {
  await browser.close();
}
