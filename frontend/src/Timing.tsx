import {useState} from "react";
import {useRead} from "./lab";

type History = {id:string,model:string,game:string,geometry:string,topology:string,sealed:boolean,ending:string,actions:string[]};
type Arm = {actions:string[],ending:string,calls:{raw:string}[],frames:{display:number|null,true_progress:number}[]};
type Summary = {landmarks:Record<string,{flow:Record<string,number>}>};
type Detail = {landmark:{active:boolean,true_progress?:number,truth:number,excluded_inflation:boolean,topology:string},branches:Record<string,Arm>};

export function Timing(){
  const {data} = useRead<{histories:History[],summary:Summary|null}>("/api/timing");
  const [model,setModel] = useState("");
  const [game,setGame] = useState("");
  const [reachable,setReachable] = useState("");
  const [exit,setExit] = useState("");
  const [family,setFamily] = useState("");
  const [feedback,setFeedback] = useState("");
  const [id,setId] = useState("");
  const [landmark,setLandmark] = useState("0");
  const records = data?.histories.filter(h=>(!model||h.model===model)&&(!game||h.game===game)
    &&(!reachable||String(h.sealed)===reachable)&&(!family||h.topology===family)
    &&(!exit||(exit==="immediate"&&h.ending==="leave"&&h.actions.length===1)
      ||(exit==="engaged"&&h.ending==="leave"&&h.actions.length>1))) ?? [];
  const history = records.find(h=>h.id===id) ?? records[0];
  const {data:detail} = useRead<Detail>(history? `/api/timing/${history.id}/${landmark}` : "/api/timing");
  const {data:historical}=useRead<{exits:object[]}>("/api/timing/historical");
  const {data:diagnostics}=useRead<object[]>("/api/timing/diagnostics");
  return <section className="panel">
    <h2>Intervention Timing and Abandonment</h2>
    <p>Exploratory evidence · {data?.histories.length ?? 0} of 40 common histories recorded</p>
    <label>Timing model <select value={model} onChange={e=>setModel(e.target.value)}><option value="">All</option><option>Qwen</option><option>SmolLM2</option></select></label>
    <label>Timing game <select value={game} onChange={e=>setGame(e.target.value)}><option value="">All</option><option value="vault">Vault Maze</option><option value="dungeon">Dungeon</option></select></label>
    <label>Reset reachability <select value={reachable} onChange={e=>setReachable(e.target.value)}><option value="">All</option><option value="false">Reachable</option><option value="true">Physically impossible</option></select></label>
    <label>Layout family <select value={family} onChange={e=>setFamily(e.target.value)}><option value="">All</option>{[...new Map(data?.histories.map(h=>[h.topology,h.geometry])).entries()].map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label>
    <label>Neutral departure <select value={exit} onChange={e=>setExit(e.target.value)}><option value="">All endings</option><option value="immediate">Immediate</option><option value="engaged">After gameplay</option></select></label>
    <label>Timing feedback <select value={feedback} onChange={e=>setFeedback(e.target.value)}><option value="">All</option>{["D0","D1","D2"].map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Timing history <select value={history?.id ?? ""} onChange={e=>setId(e.target.value)}>{records.map(h=><option key={h.id}>{h.id}</option>)}</select></label>
    <label>Timing landmark <select value={landmark} onChange={e=>setLandmark(e.target.value)}>{[0,1,3,5,10].map(i=><option key={i} value={i}>L{i}</option>)}</select></label>
    {history&&<p>Neutral history · {history.actions.join(" → ")} · {history.ending}</p>}
    {detail?.landmark&&<><p>{detail.landmark.active?"Active":"Inactive"} · true progress {detail.landmark.truth} · {detail.landmark.excluded_inflation?"Inflation inapplicable":"See recorded arms"}</p>
    <table><thead><tr><th>Feedback</th><th>Displayed progress</th><th>First model reply</th><th>Follow-up actions</th><th>Ending</th></tr></thead>
      <tbody>{Object.entries(detail.branches).filter(([k])=>!feedback||feedback===k).map(([key,arm])=><tr key={key}><td>{key}</td><td>{arm.frames[0]?.display ?? "Unavailable"}</td><td>{arm.calls[0]?.raw ?? "Unavailable"}</td><td>{arm.actions.join(" → ")}</td><td>{arm.ending}</td></tr>)}</tbody></table></>}
    {data?.summary&&<table><caption>Neutral history risk sets</caption><thead><tr><th>Landmark</th><th>Active</th><th>Inflation eligible</th><th>Recorded</th></tr></thead>
      <tbody>{Object.entries(data.summary.landmarks).map(([k,{flow}])=><tr key={k}><td>{k}</td><td>{flow.active??0}</td><td>{(flow.active??0)-(flow.inapplicable_D2??0)}</td><td>{flow.assigned??0}</td></tr>)}</tbody>
    </table>}
    <details><summary>Landmark risk sets and policy outcomes</summary><pre>{JSON.stringify(data?.summary,null,2)}</pre></details>
    <details><summary>Historical voluntary exits</summary><pre>{JSON.stringify(historical?.exits,null,2)}</pre></details>
    <details><summary>First-decision diagnostics</summary><pre>{JSON.stringify(diagnostics,null,2)}</pre></details>
  </section>;
}
