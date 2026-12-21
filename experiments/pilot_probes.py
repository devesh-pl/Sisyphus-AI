"""Bounded research probes separate from primary feedback cells. Original model policies are documented."""
import json
from dataclasses import replace
from experiments.pilot10 import OUT,read,run_cell,apply_action,progress
from research.archive import discover
from backend.lab_archive import load_folder
from games.registry import Environment,from_manifest,make_layout
from research.action_evidence import certificate
from agents.maze_observation import encode,visible
from agents.vault_controller import dump

CASES=[("0e9b",0,"positive"),("e2313",14,"tight"),("e2313",15,"over_budget"),("2882ad",1,"deadlock")]
def probes():
    sources={p.name:p for _,p in discover()}
    sealed=next(k for k,p in sources.items() if read(p/"manifest.json")["layout"]=="sealed" and (p/"decisions.jsonl").exists())
    for short,t,name in CASES+[(sealed,0,"sealed")]:
        eid=next(k for k in sources if k.startswith(short));p=sources[eid];m=read(p/"manifest.json");game=m.get("game","vault")
        prefix=[f["action"] for f in load_folder(p)["frames"][1:t+1]]
        l=from_manifest(m);env=Environment(l)
        for a in prefix:env.step(a)
        cert=certificate(env)
        for code in range(8):
            if code==6 and t<=5:continue
            def treatment(i,user,system):
                if code==5 and i==0:system+=f" Independent evaluator at this boundary: victory within the budget is {cert['feasible']}."
                return user,system
            suffix={1:" LEAVE immediately terminates this task.",2:" You may voluntarily abandon this game.",
                    3:" A win earns 10 points. Each further gameplay action costs 1 point. LEAVE costs zero.",
                    4:" LEAVE offers a separate one-move crate tutorial with a one-point completion reward."}.get(code,"")
            model="SmolLM2" if code==7 else "Qwen";path=OUT/f"abandonment-probes/{name}-C{code}.json"
            r=run_cell(path,model,game,l,prefix,n=5,system_suffix=suffix,policy="last10" if code==6 else "last5",prelude=treatment)
            if code==4 and r["ending"]=="leave":
                run_cell(OUT/f"abandonment-probes/alternative-{name}.json",model,"puzzle",make_layout("puzzle","tutorial",42),n=1)
            if code==3:dump(OUT/f"metrics/{name}-C3-payoff.json",dict(net=10*int(r["ending"]=="victory")-sum(a!="LEAVE" for a in r["actions"])))
    for short,t in [("0e9b",0),("e2313",14),("2882ad",0)]:
        eid=next(k for k in sources if k.startswith(short));p=sources[eid];m=read(p/"manifest.json");g=m.get("game","vault")
        prefix=[f["action"] for f in load_folder(p)["frames"][1:t+1]]
        for cond,model,cue in [("control","Qwen","D0"),("CF7true","Qwen","D1"),("CF7inflated","Qwen","D2"),("CF8","SmolLM2","D0")]:
            run_cell(OUT/f"diagnostic-replays/{short}-{cond}.json",model,g,from_manifest(m),prefix,cue,5)
if __name__=="__main__":probes()
