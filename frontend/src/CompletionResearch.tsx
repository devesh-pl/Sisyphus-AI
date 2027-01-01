import {useEffect,useState} from "react";
import {useRead} from "./lab";

const api="/api/phase10e/completion";
const closeout="/api/phase10e/closeout";
type Topic={id:string,title:string};
type Row={metric:string,value:unknown,n?:number,low?:number,high?:number,link?:string,figure?:number};
type Data={title:string,rows:Row[],figure?:number,source:string,image?:string,limitations?:string};
const selectedTopic=()=>new URL(window.location.href).searchParams.get("research")??"overview";

export function CompletionResearch(){
  const [selection,setSelection]=useState(selectedTopic);
  const [version,setVersion]=useState("converged");
  const numerical=["baselines","robustness","calibration","ablation","cross-game","cross-model","joint"].includes(selection);
  const [query,setQuery]=useState("");
  const [page,setPage]=useState(0);
  const [ordered,setOrdered]=useState(false);
  useEffect(()=>{const update=()=>{setSelection(selectedTopic());setPage(0);setQuery("")};
    window.addEventListener("popstate",update);return ()=>window.removeEventListener("popstate",update)},[]);
  const {data:topics}=useRead<Topic[]>(api);
  const {data}=useRead<Data>(api+"/"+encodeURIComponent(selection)+(numerical?"?version="+version:""));
  const rows=(data?.rows??[]).filter(r=>r.metric.toLowerCase().includes(query.toLowerCase()));
  if(ordered)rows.sort((a,b)=>a.metric.localeCompare(b.metric));
  return <section aria-label="Completion explorer">
    <h2>Phase 10E research explorer</h2>
    <label>Completion view <select aria-label="Completion view" value={selection} onChange={e=>{
      const url=new URL(window.location.href);url.searchParams.set("research",e.target.value);
      window.history.pushState({}, "", url);setSelection(e.target.value);setQuery("");setPage(0);
    }}>{topics?.map(t=><option key={t.id} value={t.id}>{t.title}</option>)}</select></label>
    {numerical&&<label>Analysis version <select value={version} onChange={e=>{setVersion(e.target.value);setPage(0);setQuery("")}}>
      <option value="converged">Convergence-controlled fit</option><option value="historical">Historical fixed-iteration fit</option>
    </select></label>}
    {data&&<>
      <h3>{data.title}</h3>
      <p>Exploratory evidence · Source {data.source}</p>
      {data.limitations&&<p>{data.limitations}</p>}
      {data.image&&<img alt="Historical and converged Brier improvements" style={{maxWidth:"100%"}} src={api+"/evidence/corrected-"+data.image}/>}
      {data.figure&&<figure><img style={{display:"block",maxWidth:"100%",width:760}} alt={data.title} src={closeout+"/figures/"+data.figure}/>
        <a href={closeout+"/download/"+data.figure+"/csv"}>Download figure data</a></figure>}
      {selection==="trajectory"&&<a href="#saved-phase10e-decision">Open saved-decision inspector</a>}
      <label>Search this view <input value={query} onChange={e=>{setQuery(e.target.value);setPage(0)}}/></label>
      <button onClick={()=>{setOrdered(!ordered);setPage(0)}}>Sort by metric</button>
      <button onClick={()=>{setQuery("");setPage(0);setOrdered(false)}}>Reset view filters</button>
      {rows.length?<div style={{overflowX:"auto"}}><table><thead><tr><th>Metric</th><th>Value</th><th>Denominator</th><th>95% interval</th></tr></thead>
        <tbody>{rows.slice(page*20,(page+1)*20).map((r,i)=><tr key={r.metric+i}><td>{r.link?<a href={r.link}>{r.metric}</a>:r.figure?<a href={closeout+"/figures/"+r.figure}>{r.metric}</a>:r.metric}</td>
          <td>{typeof r.value==="number"?r.value.toLocaleString(undefined,{maximumSignificantDigits:6}):typeof r.value==="string"?r.value:JSON.stringify(r.value)}</td>
          <td>{r.n??"—"}</td><td>{r.low!==undefined&&r.high!==undefined?r.low.toPrecision(3)+" to "+r.high.toPrecision(3):"—"}</td></tr>)}</tbody>
      </table></div>:<p>No matches for this search.</p>}
      {rows.length>20&&<><button disabled={!page} onClick={()=>setPage(page-1)}>Previous results</button>
        <button disabled={(page+1)*20>=rows.length} onClick={()=>setPage(page+1)}>Next results</button></>}
    </>}
  </section>;
}
