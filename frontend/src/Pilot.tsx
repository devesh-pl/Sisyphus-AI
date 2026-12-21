import {useState} from "react";
import {useRead} from "./lab";
type Branch={actions:string[],ending:string,display:number|null,truth:number};
type Cell={id:string,model:string,game:string,geometry:string,prefix_outcome:string,prefix_actions:string[],offered:number,branches:Record<string,Branch>};
type Summary={schedule:Cell[],models:object,conditions:object,paired:object,post_resources:object,transfer:object,targets:object[],diagnostic:object,probes:object};
export function Pilot(){
 const {data}=useRead<Summary>("/api/pilot");
 const [id,set]=useState("");
 const c=data?.schedule.find(x=>x.id===id)||data?.schedule[0];
 if(!data?.schedule.length)return <p>Run pilot analysis to load measured results.</p>;
 return <div className="dataset"><section className="panel"><h2>Common histories</h2><p>{data.schedule.length} of 24 pilot histories recorded · Confirmatory cohort empty</p>
 <label>Common prefix <select value={c?.id} onChange={e=>set(e.target.value)}>{data.schedule.map(x=><option key={x.id}>{x.id}</option>)}</select></label>
 {c&&<><p>{c.model} · {c.game} · {c.offered} common decision opportunities · {c.prefix_outcome}</p>
 <p>Common actions · {c.prefix_actions?.join(" → ")}</p><table><thead><tr>{["Condition","Truth","Displayed","Autonomous actions","Ending"].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{Object.entries(c.branches).map(([k,b])=><tr key={k}><td>{k}</td><td>{b.truth}</td><td>{b.display??"Unavailable"}</td><td>{b.actions.join(" → ")}</td><td>{b.ending}</td></tr>)}</tbody></table></>}</section>
 {Object.entries({"Resources after infeasibility":data.post_resources,"Transfer readiness":data.transfer,Models:data.models,"Feedback outcomes":data.conditions,"Paired differences":data.paired,"Diagnostic interventions":data.diagnostic,"Exit probes":data.probes,"Prediction targets":data.targets}).map(([k,v])=><details className="panel" key={k}><summary>{k}</summary><pre>{JSON.stringify(v,null,2)}</pre></details>)}<a href="/api/pilot" download="research-pilot.json">Download pilot report</a></div>;
}
