import {CloseoutResults} from "./CloseoutResults";
import {useEffect,useState} from "react";
import {useRead} from "./lab";

type Counts={planned:number,validated:number,blocked:number,accepted_actions:number};
type Evidence={
  progress:{planned?:number,validated?:number,outstanding?:number,states?:Record<string,number>,
    current?:{id:string,worker:number,actions:number,remaining:number,heartbeat:number}|null,cohorts?:Record<string,Counts>,
    authorized_start?:number,deadline?:number},
  watchdog:{worker_pid:number,caffeinate_pid:number,utc:number,deadline:number,resources:{
    additional_bytes:number,peak_additional_bytes:number,ceiling_bytes:number,free_bytes:number,checkpoints_bytes:number,
    traces_bytes:number,derived_bytes:number,git_bytes:number,model_bytes:number,storage_state:string,
    memory?:{free_percentage:number|null,swap:string|null}
  }}|null,
  paused:{reason:string}|null,completion:{verdict:string}|null,
  estimate:{validated_per_hour:number,end_projection:number,seconds_remaining:number,
    collection_elapsed_seconds:number,seconds_to_finish_processable:number|null}|null,
  recorded_calls?:number,uncertain_requests?:number
};

const date=(epoch?:number)=>epoch?new Date(epoch*1000).toLocaleString():"Unavailable";
const gb=(bytes?:number)=>bytes==null?"Unavailable":`${(bytes/1e9).toFixed(2)} GB`;
const hours=(seconds?:number|null)=>seconds==null?"Unavailable":`${(seconds/3600).toFixed(2)} h`;

export function Phase10E(){
  const [tick,setTick]=useState(0);
  useEffect(()=>{const id=window.setInterval(()=>setTick(t=>t+1),4000);return ()=>window.clearInterval(id)},[]);
  const {data}=useRead<Evidence>("/api/phase10e",tick);
  // Preserve the most recent measured status while periodic reads are in flight.
  const [latest,setLatest]=useState<Evidence>();
  useEffect(()=>{if(data)setLatest(data)},[data]);
  const live=data??latest;
  const p=live?.progress,w=live?.watchdog,r=w?.resources,e=live?.estimate;
  const fresh=w&&Date.now()/1000-w.utc<65;
  return <section className="panel">
    <h2>Phase 10E Full Enrollment Monitor</h2>
    <p>Exploratory · {live?.paused?.reason??live?.completion?.verdict??(fresh?"EXPERIMENT_RUNNING":"Worker status unavailable")}</p>
    <table><tbody>
      <tr><th>Validated / planned</th><td>{p?.validated??"Unavailable"} / {p?.planned??"Unavailable"}</td></tr>
      <tr><th>Outstanding</th><td>{p?.outstanding??"Unavailable"}</td></tr>
      <tr><th>Worker / sleep assertion</th><td>{w?.worker_pid??"Unavailable"} / {w?.caffeinate_pid??"Unavailable"}</td></tr>
      <tr><th>Worker heartbeat</th><td>{date(p?.current?.heartbeat??w?.utc)}</td></tr>
      <tr><th>Start / hard deadline</th><td>{date(p?.authorized_start)} / {date(p?.deadline??w?.deadline)}</td></tr>
      <tr><th>Collection elapsed / authorized remaining</th><td>{hours(e?.collection_elapsed_seconds)} / {hours(e?.seconds_remaining)}</td></tr>
      <tr><th>Rate / projected enrollment at cutoff</th><td>{e?.validated_per_hour.toFixed(1)??"Unavailable"} sessions/h / {e?.end_projection??"Unavailable"}</td></tr>
      <tr><th>Estimated time for all processable sessions</th><td>{hours(e?.seconds_to_finish_processable)}</td></tr>
      <tr><th>Current checkpoint</th><td>{p?.current?`${p.current.id}, ${p.current.actions} accepted, ${p.current.remaining} turns remaining`:"Unavailable"}</td></tr>
      <tr><th>Resolved requests / uncertain requests</th><td>{live?.recorded_calls??"Unavailable"} / {live?.uncertain_requests??"Unavailable"}</td></tr>
      <tr><th>Additional storage / remaining ceiling</th><td>{gb(r?.additional_bytes)} / {r?gb(r.ceiling_bytes-r.additional_bytes):"Unavailable"}</td></tr>
      <tr><th>Free system disk / peak additional storage</th><td>{gb(r?.free_bytes)} / {gb(r?.peak_additional_bytes)}</td></tr>
      <tr><th>Models / evidence / checkpoints / derived / Git</th><td>{[r?.model_bytes,r?.traces_bytes,r?.checkpoints_bytes,r?.derived_bytes,r?.git_bytes].map(gb).join(" / ")}</td></tr>
      <tr><th>Host memory free / swap</th><td>{r?.memory?.free_percentage==null?"Unavailable":`${r.memory.free_percentage}%`} / {r?.memory?.swap??"Unavailable"}</td></tr>
    </tbody></table>
    {p?.cohorts&&<table><caption>Frozen cohort enrollment</caption><thead><tr><th>Group</th><th>Validated</th><th>Planned</th><th>Blocked</th><th>Accepted actions</th></tr></thead>
      <tbody>{Object.entries(p.cohorts).map(([g,c])=><tr key={g}><th>{g}</th><td>{c.validated}</td><td>{c.planned}</td><td>{c.blocked}</td><td>{c.accepted_actions}</td></tr>)}</tbody>
    </table>}
    <CloseoutResults />
  </section>;
}
