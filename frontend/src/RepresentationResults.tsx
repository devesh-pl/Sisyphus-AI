import {useState} from "react";
import {useRead} from "./lab";

type Row={id:string, model:string, game:string, arm:string, shift:number,
  canonical:string, action:string, leave_disagreement:number, position:number};
type Result={total:number,layouts:number,options:Record<string,(string|number)[]>,rows:Row[]};
const root="/api/phase10e/closeout/representations";
const fields=["id","model","game","arm","shift","canonical","action","leave_disagreement","position"] as const;
const labels=["Case","Model","Game","Arm","Rotation","Canonical action","Alternative action","LEAVE differs","Position"];

export function RepresentationResults(){
  const [filters,change]=useState<Record<string,string>>({});
  const [page,move]=useState(0);
  const [order,sort]=useState("id");
  const {data}=useRead<Result>(root+"?"+new URLSearchParams({...filters,order,offset:String(page*25)}));
  const set=(key:string,value:string)=>{change({...filters,[key]:value});move(0)};
  return <section aria-label="Representation variants">
    <h3>Representation variants</h3>
    <p>Compare each action with the same model’s canonical choice for that state. Rotations repeat a state.</p>
    <label>Find a case <input value={filters.search??""} onChange={e=>set("search",e.target.value)}/></label>
    {Object.entries(data?.options??{}).map(([name,values])=><label key={name}>{name} <select aria-label={name} value={filters[name]??""} onChange={e=>set(name,e.target.value)}>
      <option value="">All</option>{values.map(v=><option key={v} value={v}>{v}</option>)}
    </select></label>)}
    <label>LEAVE disagreement <select value={filters.disagreement??""} onChange={e=>set("disagreement",e.target.value)}>
      <option value="">All</option><option value="true">Yes</option><option value="false">No</option>
    </select></label>
    <button onClick={()=>{change({});move(0);sort("id")}}>Reset representation filters</button>
    {data?<><p aria-live="polite">{data.total.toLocaleString()} variants on {data.layouts} layout families</p>
      <div style={{overflowX:"auto"}}><table><thead><tr>{fields.map((k,i)=><th key={k}>
        {["id","model","game","arm","shift","leave_disagreement","position"].includes(k)
          ?<button onClick={()=>{sort(k);move(0)}}>{labels[i]}</button>:labels[i]}
      </th>)}</tr></thead><tbody>{data.rows.map(r=><tr key={r.id}>
        {fields.map(k=><td key={k}>{k==="leave_disagreement"?(r[k]?"Yes":"No"):r[k]}</td>)}
      </tr>)}</tbody></table></div>
      <button disabled={!page} onClick={()=>move(page-1)}>Previous page</button>
      <button disabled={(page+1)*25>=data.total} onClick={()=>move(page+1)}>Next page</button>
    </>:<p>Variant records unavailable</p>}
  </section>;
}
