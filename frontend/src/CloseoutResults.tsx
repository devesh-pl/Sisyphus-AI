import {useState} from "react";
import {useRead} from "./lab";

const api="/api/phase10e/closeout";
type Figure={id:number,title:string,caption:string,denominator:number,families:number,status:string};
type Findings={
  verification:{validated:number}|null,
  diagnostics:{complete:number,planned:number}|null,
  landmarks:{states:Record<string,number>}|null,
  figures:Figure[]|null,splits:string[],
};
type Decision={public:unknown,accepted:string,evaluator:unknown,predictions:Record<string,number>|null,branches:{landmark:number,arm:string,action:string,observation:unknown}[]};

export function CloseoutResults(){
  const {data}=useRead<Findings>(api);
  const [selected,setSelected]=useState(1);
  const [session,setSession]=useState("");
  const [step,setStep]=useState(1);
  const [query,setQuery]=useState("");
  const [split,setSplit]=useState("");
  const [filters,setFilters]=useState<Record<string,string>>({});
  const [landmark,setLandmark]=useState("");
  const {data:roster}=useRead<{filters:Record<string,(string|number)[]>,ids:string[]}>(api+"/sessions?"+new URLSearchParams(filters));
  const {data:decision}=useRead<Decision>(api+"/decision?"+query);
  if(!data?.verification)return null;
  const figures=data.figures?.filter(f=>f.status==="GENERATED")??[];
  const fig=figures.find(f=>f.id===selected)??figures[0];
  return <section aria-label="Closeout results">
    <h2>Phase 10E Final Results</h2>
    <p>Exploratory · {data.verification.validated.toLocaleString()} independently verified sessions</p>
    {data.diagnostics&&<p>Representation cases {data.diagnostics.complete} / {data.diagnostics.planned}</p>}
    {data.landmarks&&<p>{data.landmarks.states.COLLECTED??0} verified landmark branches</p>}
    {fig&&<figure>
      <label>Research figure <select value={fig.id} onChange={e=>setSelected(Number(e.target.value))}>
        {figures.map(f=><option key={f.id} value={f.id}>{f.title}</option>)}
      </select></label>
      <img style={{display:"block",maxWidth:"100%",width:760}} src={api+"/figures/"+fig.id} alt={fig.title}/>
      <figcaption>{fig.caption} · {fig.denominator.toLocaleString()} observations · {fig.families} layout families</figcaption>
    </figure>}
    <details><summary>Inspect a saved decision</summary>
      <form onSubmit={e=>{e.preventDefault();setQuery(new URLSearchParams({session,step:String(step),split}).toString())}}>
        {roster&&<fieldset><legend>Filter by recorded conditions</legend>
          {Object.entries(roster.filters).map(([k,values])=><label key={k}>{k.replaceAll("_"," ")} <select value={filters[k]??""} onChange={e=>{setFilters({...filters,[k]:e.target.value});setSession("")}}>
            <option value="">All</option>{values.map(v=><option key={v} value={v}>{String(v)}</option>)}
          </select></label>)}
        </fieldset>}
        <label>Session ID <input list="closeout-sessions" value={session} onChange={e=>setSession(e.target.value)} required/></label>
        <datalist id="closeout-sessions">{roster?.ids.map(id=><option key={id} value={id}/>)}</datalist>
        <label>Held-out split <select value={split} onChange={e=>setSplit(e.target.value)}><option value="">None</option>{data.splits.map(x=><option key={x}>{x}</option>)}</select></label>
        <label>Decision <input type="number" min="1" value={step} onChange={e=>setStep(Number(e.target.value))}/></label>
        <button>Load decision</button>
      </form>
      {query&&!decision&&<p>Decision unavailable</p>}
      {decision&&<><p>Accepted action {decision.accepted}</p>
        <details><summary>Model-visible request</summary><pre style={{whiteSpace:"pre-wrap"}}>{JSON.stringify(decision.public,null,2)}</pre></details>
        <details><summary>Evaluator-only solver record</summary><pre style={{whiteSpace:"pre-wrap"}}>{JSON.stringify(decision.evaluator,null,2)}</pre></details>
        {decision.predictions&&<p>Held-out withdrawal probabilities {JSON.stringify(decision.predictions)}</p>}
        {!!decision.branches.length&&<><label>Matched landmark <select value={landmark} onChange={e=>setLandmark(e.target.value)}><option value="">All</option>
          {[...new Set(decision.branches.map(b=>b.landmark))].map(t=><option key={t}>{t}</option>)}
        </select></label>{decision.branches.filter(b=>!landmark||String(b.landmark)===landmark).map(b=><details key={b.landmark+b.arm}>
          <summary>{b.arm} after decision {b.landmark} · accepted {b.action}</summary>
          <pre style={{whiteSpace:"pre-wrap"}}>{JSON.stringify(b.observation,null,2)}</pre>
        </details>)}</>}
      </>}
    </details>
  </section>;
}
