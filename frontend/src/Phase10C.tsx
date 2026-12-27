import {useState} from "react";
import {useRead} from "./lab";

type Entry = {id:string,model:string,game:string,arm:string,stratum:string,family:string,code:string};
type Evidence = {episodes:Entry[]|null,summary:{episodes:number,actions:number,calls:number}|null,
  qualification:object|null,protocol:object|null,feedback:object|null,survival:object|null,
  prediction:Record<string,object>|null,figures:object|null,readiness:{verdict:string}|null};
type Trace = {id:string,ending:string,decisions:{step:number,action:string,exploratory_probability:number|null,observation:Record<string,unknown>}[],diagnosis:object|null};

export function Phase10C() {
  const {data}=useRead<Evidence>("/api/phase10c");
  const [filters,setFilters]=useState<Record<string,string>>({});
  const [selected,setSelected]=useState("");
  const [landmark,setLandmark]=useState("");
  const fields:{key:keyof Entry,label:string}[]=[
    {key:"model",label:"Model"},{key:"game",label:"Game"},{key:"stratum",label:"Layout stratum"},
    {key:"family",label:"Layout family"},{key:"arm",label:"Feedback policy"},{key:"code",label:"Outcome"}];
  const entries=data?.episodes??[];
  const matches=entries.filter(e=>fields.every(({key})=>!filters[key]||e[key]===filters[key]));
  const chosen=matches.find(x=>x.id===selected)??matches[0];
  const sibling=chosen&&entries.find(e=>e.family===chosen.family&&e.model===chosen.model&&e.arm==="F0");
  const {data:trace}=useRead<Trace>(chosen?`/api/phase10c/episode/${chosen.id}`:"");
  const {data:neutral}=useRead<Trace>(sibling&&sibling.id!==chosen?.id?`/api/phase10c/episode/${sibling.id}`:"");
  const table=(record:Trace)=><div key={record.id}>
    <h3>{record.id}</h3><p>{record.ending}</p>
    <table><thead><tr><th>Decision</th><th>Action</th><th>Remaining</th><th>Progress display</th><th>Held-out exploratory risk</th><th>Observed state</th></tr></thead>
    <tbody>{record.decisions.filter(x=>!landmark||x.step===Number(landmark)+1).map(x=><tr key={x.step}>
      <td>{x.step}</td><td>{x.action}</td><td>{String(x.observation.remaining)}</td>
      <td>{String(x.observation.milestone_progress??"Unavailable")}</td>
      <td>{x.exploratory_probability==null?"Unavailable":`${(100*x.exploratory_probability).toFixed(1)}%`}</td><td><details><summary>Public observation</summary><pre>{JSON.stringify(x.observation,null,2)}</pre></details></td>
    </tr>)}</tbody></table>
    {record.diagnosis&&<details><summary>Evaluator-only solver evidence</summary><pre>{JSON.stringify(record.diagnosis,null,2)}</pre></details>}
  </div>;
  return <section className="panel">
    <h2>Phase 10C Research</h2>
    <p>Exploratory · {data?.summary?.episodes??0} saved sessions · {data?.readiness?.verdict??"Readiness pending"}</p>
    {fields.map(({key,label})=><label key={key}>10C {label} <select value={filters[key]??""} onChange={e=>setFilters({...filters,[key]:e.target.value})}>
      <option value="">All</option>{[...new Set(entries.map(x=>x[key]))].sort().map(v=><option key={v}>{v}</option>)}
    </select></label>)}
    <label>10C Episode <select value={chosen?.id??""} onChange={e=>setSelected(e.target.value)}>{matches.map(x=><option key={x.id}>{x.id}</option>)}</select></label>
    <label>10C Landmark <select value={landmark} onChange={e=>setLandmark(e.target.value)}><option value="">All decisions</option>{[0,1,3,5].map(x=><option key={x} value={x}>L{x}</option>)}</select></label>
    <div style={{display:"flex",gap:"1rem",flexWrap:"wrap"}}>{trace&&table(trace)}{neutral&&table(neutral)}</div>
    {data&&Object.entries({"Model qualification and hardware":data.qualification,"Protocol and layouts":data.protocol,"Survivorship and timing":data.survival,
      "Matched feedback effects":data.feedback,"Predictive baselines, calibration, transfer and ablations":data.prediction,
      "Scientific readiness":data.readiness}).map(([label,value])=><details key={label}><summary>{label}</summary>
      {value===null?<p>Evidence unavailable</p>:<pre>{JSON.stringify(value,null,2)}</pre>}</details>)}
  </section>;
}
