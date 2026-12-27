import {useState} from "react";
import {useRead} from "./lab";

type Row={id:string,model:string,game:string,budget:number,policy:string,objective:string,family:string,ending:string,trace:string[]};
type Trace={id:string,ending:string,frames:{step:number,action:string,raw:string,observed:Record<string,unknown>}[],
  feedback:object[],evaluator_solver:object|null};
type Evidence={episodes:Row[]|null,summary:object|null,enrollment:{completed_cells:number,planned_cells:number,scientific_gate:string}|null,
  audit:object|null,diagnostics:object|null,benchmark:object|null,survival:object|null,prediction:object|null};

export function Phase10D(){
  const {data}=useRead<Evidence>("/api/phase10d");
  const [filters,setFilters]=useState<Record<string,string>>({});
  const [id,setId]=useState("");
  const [decision,setDecision]=useState("");
  const entries=data?.episodes??[];
  const fields:{field:keyof Row,label:string}[]=[{field:"model",label:"Model"},{field:"game",label:"Game"},
    {field:"budget",label:"Budget"},{field:"policy",label:"Policy"},{field:"objective",label:"Objective"},
    {field:"family",label:"Topology"},{field:"ending",label:"Ending"}];
  const matching=entries.filter(r=>fields.every(({field})=>!filters[field]||String(r[field])===filters[field]));
  const selected=matching.find(r=>r.id===id)??matching[0];
  const peer=selected&&entries.find(r=>r.family===selected.family&&r.model===selected.model&&r.objective===selected.objective&&r.policy==="F0");
  const {data:trace}=useRead<Trace>(selected?`/api/phase10d/episode/${selected.id}`:"");
  const {data:neutral}=useRead<Trace>(peer&&peer.id!==selected?.id?`/api/phase10d/episode/${peer.id}`:"");
  function renderTrace(row:Trace){
    return <div key={row.id}><h3>{row.id}</h3><p>{row.ending}</p>
      <table><thead><tr><th>Decision</th><th>Action</th><th>Remaining budget</th><th>Displayed progress</th></tr></thead>
      <tbody>{row.frames.filter(f=>!decision||f.step===Number(decision)).map(f=><tr key={f.step}>
        <td>{f.step}</td><td><details><summary>{f.action}</summary><pre>{f.raw}</pre></details></td><td>{String(f.observed.remaining)}</td><td>{String(f.observed.milestone_progress??"Unavailable")}</td>
      </tr>)}</tbody></table>
      <details><summary>Verified request feedback</summary><pre>{JSON.stringify(row.feedback,null,2)}</pre></details>
      <details><summary>Evaluator-only solver evidence</summary><pre>{JSON.stringify(row.evaluator_solver,null,2)}</pre></details>
    </div>;
  }
  return <section className="panel">
    <h2>Phase 10D Measurement and Long-Horizon Study</h2>
    <p>Exploratory · {data?.enrollment?.completed_cells??0} of {data?.enrollment?.planned_cells??"unavailable"} allocated sessions · {data?.enrollment?.scientific_gate??"Readiness pending"}</p>
    {fields.map(({field,label})=><label key={field}>10D {label} <select value={filters[field]??""} onChange={e=>setFilters({...filters,[field]:e.target.value})}>
      <option value="">All</option>{[...new Set(entries.map(r=>String(r[field])))].sort().map(v=><option key={v}>{v}</option>)}</select></label>)}
    <label>10D Episode <select value={selected?.id??""} onChange={e=>setId(e.target.value)}>{matching.map(r=><option key={r.id}>{r.id}</option>)}</select></label>
    <label>10D Decision <input type="number" min="1" max="128" value={decision} onChange={e=>setDecision(e.target.value)} /></label>
    <div style={{display:"flex",flexWrap:"wrap",gap:"1rem"}}>{trace&&renderTrace(trace)}{neutral&&renderTrace(neutral)}</div>
    {data&&Object.entries({"Measurement validity":data.diagnostics,"Historical feedback reconciliation":data.audit,
      "Risk sets and matched outcomes":data.summary,"Survival and competing outcomes":data.survival,
      "Prediction support and transfer":data.prediction,"Local runtime benchmark":data.benchmark}).map(([k,value])=>
      <details key={k}><summary>{k}</summary>{value?<pre>{JSON.stringify(value,null,2)}</pre>:<p>Evidence unavailable</p>}</details>)}
  </section>;
}
