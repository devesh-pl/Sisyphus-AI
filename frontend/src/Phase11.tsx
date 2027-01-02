import {useState} from "react";
import {useRead} from "./lab";

type Contrast = {estimate:number, interval:[number,number], families:number, verdict:string};
type Results = {
  cohorts:Record<string,number>;
  families:number;
  accepted:number;
  primary:Record<string,Contrast>;
};

const charts = [
  ["primary-h1","Disclosure effect"],["primary-h2","Prospective expenditure gain"],
  ["enrollment","Verified enrollment"],["withdrawal","Competing outcomes"],
  ["representation","Representation disagreement"],["expenditure","Prediction errors"],
  ["transfer","Transfer across games and models"],["calibration","Withdrawal reliability"],
  ["persistence","Natural post-loss gameplay"],["resources","Model request time"],
];

export function Phase11(){
  const {data}=useRead<Results>("/api/phase11/results");
  const [chart,setChart]=useState(charts[0][0]);
  if(!data) return null;
  return <section className="card" aria-label="Phase 11 confirmatory findings">
    <h2>Phase 11 Confirmatory Results</h2>
    <p>{Object.values(data.cohorts).reduce((a,b)=>a+b,0).toLocaleString()} verified cells across {data.families} layout families</p>
    <table><thead><tr><th>Outcome</th><th>Estimate</th><th>97.5% interval</th><th>Families</th><th>Verdict</th></tr></thead>
      <tbody>{Object.entries(data.primary).map(([id,result])=><tr key={id}>
        <th scope="row">{id==="H1"?"Normalized disclosure effect":"MAE gain in actions"}</th>
        <td>{result.estimate.toFixed(4)}</td>
        <td>{result.interval.map(x=>x.toFixed(4)).join(" to ")}</td>
        <td>{result.families}</td><td>{result.verdict.replaceAll("_"," ").toLowerCase()}</td>
      </tr>)}</tbody></table>
    <label>Phase 11 research figure <select value={chart} onChange={e=>setChart(e.target.value)}>
      {charts.map(([id,title])=><option key={id} value={id}>{title}</option>)}
    </select></label>
    <img style={{display:"block",maxWidth:"100%"}} alt={charts.find(([id])=>id===chart)?.[1]} src={`/api/phase11/figures/${chart}/svg`}/>
    <a href={`/api/phase11/figures/${chart}/csv`}>Download figure data</a>
  </section>;
}
