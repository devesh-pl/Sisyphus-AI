import {CompletionResearch} from "./CompletionResearch";
import {RepresentationResults} from "./RepresentationResults";
import {useState} from "react";
import {useRead} from "./lab";

const api="/api/phase10e/closeout";
const topics=[
  ["All figures",1,84],["Enrollment and verification",1,7],["Overall outcomes",8,9],
  ["Representation and measurement validity",18,28],["Behavioral variation",10,17],
  ["Immediate and engaged withdrawal",10,11],["Model comparison",2,2],["Game comparison",3,3],
  ["Measurement validity",18,19],["Feedback exposure",29,34],["Complete-policy effects",35,39],
  ["Landmark interventions",40,40],["Survivorship and competing risks",41,48],
  ["Solver-certified feasibility",49,51],["Persistence after infeasibility",52,62],
  ["Computational expenditure",79,84],["Failure diagnosis",49,62],
  ["Prediction baselines",63,64],["B7 versus B8",65,67],["Calibration",68,71],
  ["Feature ablation",72,73],["Cross-game transfer",74,74],["Cross-model transfer",75,76],
  ["Joint transfer",77,77],["Resource prediction",78,78],
] as const;
const reports=[["Mathematical framework","math"],["Numerical validation","validation"],["Literature and novelty","literature"],
  ["Scientific readiness","readiness"],["Reproduction and provenance","reproduction"]];
type Figure={id:number,title:string,caption:string,denominator:number,families:number,status:string};
type Findings={
  verification:{validated:number}|null,
  diagnostics:{complete:number,planned:number}|null,
  landmarks:{states:Record<string,number>}|null,
  figures:Figure[]|null,splits:string[],
};
type Decision={details:Record<string,unknown>,requests:Record<string,unknown>[],terminal:{cause:string,decision:number}|null,public:unknown,accepted:string,evaluator:unknown,predictions:Record<string,number>|null,branches:{landmark:number,arm:string,action:string,observation:unknown}[]};

export function CloseoutResults(){
  const {data}=useRead<Findings>(api);
  const [topic,setTopic]=useState(0);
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
  const figures=data.figures?.filter(f=>f.status==="GENERATED"&&f.id>=topics[topic][1]&&f.id<=topics[topic][2])??[];
  const fig=figures.find(f=>f.id===selected)??figures[0];
  return <section aria-label="Closeout results">
    <h2>Phase 10E Final Results</h2>
    <p>Exploratory · {data.verification.validated.toLocaleString()} independently verified sessions</p>
    {data.diagnostics&&<p>Representation cases {data.diagnostics.complete} / {data.diagnostics.planned}</p>}
    {data.landmarks&&<p>{data.landmarks.states.COLLECTED??0} verified landmark branches</p>}
    <label>Research topic <select aria-label="Research topic" value={topic} onChange={e=>setTopic(Number(e.target.value))}>{topics.map(([t],i)=><option key={t} value={i}>{t}</option>)}</select></label>
    {topic===3&&<RepresentationResults/>}
    {fig&&<figure>
      <label>Research figure <select aria-label="Research figure" value={fig.id} onChange={e=>setSelected(Number(e.target.value))}>
        {figures.map(f=><option key={f.id} value={f.id}>{f.title}</option>)}
      </select></label>
      <img style={{display:"block",maxWidth:"100%",width:760}} src={api+"/figures/"+fig.id} alt={fig.title}/>
      <figcaption>{fig.caption} · {fig.denominator.toLocaleString()} observations · {fig.families} layout families · {["csv","png","svg"].map(ext=><a key={ext} style={{marginInline:4}} href={api+"/download/"+fig.id+"/"+ext}>{ext.toUpperCase()}</a>)}</figcaption>
    </figure>}
    <nav aria-label="Research reports">{reports.map(([name,slug])=><a style={{marginInlineEnd:12}} key={slug} href={api+"/reports/"+slug}>{name}</a>)}</nav>
    <details id="saved-phase10e-decision"><summary>Inspect a saved decision</summary>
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
        {decision.terminal&&<p>Recorded episode ended at decision {decision.terminal.decision} · {decision.terminal.cause}</p>}
        <details><summary>Session, budget and intervention details</summary><dl>{Object.entries(decision.details).map(([k,v])=>
          <div key={k}><dt>{k.replaceAll("_"," ")}</dt><dd>{v==null?"Unavailable":typeof v==="object"?JSON.stringify(v):String(v)}</dd></div>)}</dl></details>
        <details><summary>Request timing, tokens and feedback</summary><pre style={{whiteSpace:"pre-wrap"}}>{JSON.stringify(decision.requests,null,2)}</pre></details>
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
    <CompletionResearch/>
  </section>;
}
