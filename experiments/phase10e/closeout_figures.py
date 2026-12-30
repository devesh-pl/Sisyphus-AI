"""Render data-linked research figures with exact source values and denominators."""
from collections import Counter,defaultdict
import csv
import json
import textwrap
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from experiments.phase10e.closeout_verify import CLOSE,read,write
from experiments.phase10e.store import read_evidence
from experiments.phase10e.design import digest

FIG=CLOSE/"figures"


def run():
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size":9,"svg.hashsalt":"sisyphus-10e","axes.spines.top":False,"axes.spines.right":False})
    sessions=read(CLOSE/"datasets/sessions.json")
    neutral=[r for r in sessions if r["cohort"]=="primary" and r["feedback_policy"]=="F0"]
    dep=[r for r in neutral if r["ending"]=="leave"]
    losses=[r for r in sessions if r["tau"] is not None]
    diag=read(CLOSE/"diagnostics/summary.json")
    lm=read(CLOSE/"landmarks/summary.json")
    principal=read(CLOSE/"predictions/principal.json")
    survival=read(CLOSE/"analyses/survival.json")["by_budget"]
    behavior=read(CLOSE/"analyses/behavior.json")
    sens=read(CLOSE/"predictions/sensitivity.json")
    folds=read(CLOSE/"predictions/folds.json")
    sel=read(CLOSE/"analyses/selection.json")
    res=read(CLOSE/"analyses/resource-prediction.json")
    rows=[]
    def chart(i,title,unit,values,n,f,notes="",style="bars"):
        series=[]
        for label,data in values.items():
            if isinstance(data,dict):
                series.extend((label,x,y) for x,y in data.items() if y is not None)
            elif data is not None:
                series.append(("Estimate",label,data))
        if not series:
            rows.append(dict(id=i,title=title,status="UNSUPPORTED",reason="No eligible observations"));return
        name=f"{i:02d}"
        with (FIG/(name+".csv")).open("w") as fp:
            writer=csv.writer(fp,lineterminator="\n");writer.writerow(["series","group","value"]);writer.writerows(series)
        fig,ax=plt.subplots(figsize=(8,4.8),layout="constrained")
        colors=["#216a76","#b95838","#405b96","#6a8050","#933c6d"]
        labels=list(dict.fromkeys(z[0] for z in series))
        if style=="curve":
            for j,group in enumerate(labels):
                points=[(x,y) for g,x,y in series if g==group]
                ax.plot(*zip(*points),label=group,color=colors[j%5])
            ax.set_ylabel(unit);ax.set_xlabel(notes.split(".")[0] if notes else "Decision")
        else:
            # Use horizontal labels for category names. Limit ticks for long measured distributions.
            all_labels=list(dict.fromkeys(x for _,x,_ in series))
            if len(all_labels)>24 and all(isinstance(x,(int,float)) for x in all_labels):
                for j,g in enumerate(labels):
                    points=sorted((x,y) for gg,x,y in series if gg==g)
                    ax.plot(*zip(*points),label=g,color=colors[j%5])
                ax.set_ylabel(unit)
            else:
                pos=np.arange(len(all_labels));height=.78/len(labels)
                for j,g in enumerate(labels):
                    v={x:y for gg,x,y in series if gg==g}
                    ax.barh(pos+(j-(len(labels)-1)/2)*height,[v.get(x,np.nan) for x in all_labels],height,color=colors[j%5],label=g)
                ax.set_yticks(pos,[str(x).replace("_"," ") for x in all_labels]);ax.invert_yaxis();ax.set_xlabel(unit)
        if len(labels)>1:ax.legend(frameon=False,fontsize=8)
        ax.set_title(title,loc="left",fontweight="bold")
        fig.suptitle(f"Sisyphus-AI   /   Phase 10E     •     n = {n:,}     •     {f} layout families",x=.02,ha="left",fontsize=9,color="#555")
        for ext in ("svg","png"):
            fig.savefig(FIG/(name+"."+ext),dpi=240,metadata={"Date":None} if ext=="svg" else {})
        svg=FIG/(name+".svg")
        svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
        plt.close(fig)
        rows.append(dict(id=i,title=title,status="GENERATED",unit=unit,denominator=n,families=f,caption=notes or title,
                         limitation="Exploratory evidence conditional on this enrollment and design.",
                         files={ext:digest(FIG/(name+"."+ext)) for ext in ("csv","png","svg")},reproduce="make phase10e-closeout-figures"))
    def grouped(rs,key,field=None):
        d=defaultdict(list)
        for r in rs:
            k=key(r) if callable(key) else r[key]
            d[k].append(r)
        return {k:len(v) if field is None else mean(field(x) for x in v) for k,v in sorted(d.items())}
    def plot(i,title,unit,rs,values,notes=""):
        chart(i,title,unit,values,len(rs),len({r["layout_family_id"] for r in rs}),notes)
    def counts(i,title,rs,k):plot(i,title,"Sessions",rs,grouped(rs,k))
    plot(1,"Frozen enrollment and independently verified sessions","Sessions",sessions,{"Frozen":len(read(CLOSE/"verification/enrollment-verification-final.json")["pending"])+len(sessions),"Verified":len(sessions)})
    for i,t,k in [(2,"Model coverage","model_id"),(3,"Game coverage","game"),(6,"Feasibility at reset","feasibility"),(7,"Enrollment by cohort","cohort"),(8,"Observed terminal outcomes","ending")]:counts(i,t,sessions,k)
    unique=list({r["layout_family_id"]:r for r in sessions}.values())
    plot(4,"Independent topologies by game","Topologies",unique,grouped(unique,"game"))
    plot(5,"Budget and difficulty balance","Topologies",unique,{g:grouped([r for r in unique if r["difficulty"]==g],"budget") for g in sorted({r["difficulty"] for r in unique})})
    counts(9,"Neutral outcomes",neutral,"ending");counts(10,"Decision of voluntary exit",dep,lambda r:"First decision" if r["n"]==1 else "After gameplay")
    counts(11,"Withdrawal decision distribution",dep,"n")
    engaged=[r for r in dep if r["n"]>1]
    for i,t,k in [(12,"Engaged withdrawal by model and game",lambda r:r["model_id"]+" / "+r["game"]),(13,"Budget at reset","budget"),(14,"Difficulty at reset","difficulty"),(15,"Feasibility immediately before withdrawal",lambda r:"Certified loss" if r["tau"] is not None else "No certified loss"),(16,"Budget remaining at withdrawal",lambda r:r["budget"]-r["n"]),(17,"Model contribution to engaged exits","model_id")]:counts(i,t,engaged,k)
    d=diag["matrix"]["combined"];overall={k.split("/")[-1]:v for k,v in d.items() if k.startswith("overall/")}
    for i,title,k in [(18,"Canonical action agreement","action_disagreements"),(19,"Withdrawal disagreement","leave_disagreements")]:
        chart(i,title,"Proportion", {a:(1-v[k]/v["n"] if i==18 else v[k]/v["n"]) for a,v in overall.items()},sum(v["n"] for v in overall.values()),diag["families"],"Each bar uses its own matched variant denominator.")
    for i,arm in [(20,"R1"),(21,"R2"),(22,"R3"),(23,"R5"),(24,"R6")]:
        chart(i,"Withdrawal sensitivity by model · "+arm,"Disagreement proportion",{m:d[m+"/"+arm]["leave_disagreements"]/d[m+"/"+arm]["n"] for m in ("Qwen","Granite","SmolLM2") if m+"/"+arm in d},overall[arm]["n"],diag["families"])
    for i,levels in [(25,("Qwen","SmolLM2","Granite")),(26,("vault","puzzle","dungeon"))]:
        chart(i,"Withdrawal disagreement across interfaces","Disagreement proportion",{m:{a:d[m+"/"+a]["leave_disagreements"]/d[m+"/"+a]["n"] for a in overall if m+"/"+a in d} for m in levels},sum(v["n"] for v in overall.values()),diag["families"])
    chart(27,"Direction of withdrawal disagreement","Matched comparisons",{k:{a:v[k] for a,v in overall.items()} for k in ("play_to_leave","leave_to_play")},sum(v["n"] for v in overall.values()),diag["families"])
    chart(28,"Coverage of complete model-state cases","Cases",{"Historical":diag["historical_complete"],"Current":diag["complete"],"Planned":diag["planned"]},diag["planned"],diag["families"])
    altered=[r for r in sessions if r["altered"]]
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect((CLOSE/"datasets/behavior.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        data=db.execute("select count(*),sum(eligible),sum(shown is not null),sum(altered) from feedback").fetchone()
    chart(29,"Eligibility across recorded request attempts","Requests",dict(zip(("All","Eligible"),data[:2])),data[0],len(unique))
    chart(30,"Cue delivery and alteration","Requests",dict(zip(("Displayed","Altered"),data[2:])),data[0],len(unique))
    plot(31,"Independent families exposed to altered feedback","Families",unique,{"All":len(unique),"Exposed":len({r["layout_family_id"] for r in altered})})
    counts(32,"Altered feedback exposure by model and game",altered,lambda r:r["model_id"]+" / "+r["game"])
    counts(33,"First altered cue decision",altered,"first_altered")
    contrasts=read(CLOSE/"analyses/feedback-contrasts.json")
    chart(34,"First divergent action in a matched start","Matched pairs",{k:dict(sorted(Counter(r["common_prefix"]+1 for r in v["pairs"] if r["diverged"]).items())) for k,v in contrasts.items()},sum(len(v["pairs"]) for v in contrasts.values()),180)
    for i,title,key in [(35,"Policy pairs with different trajectories","divergent_sequences"),(36,"Policy pairs with different endings","divergent_terminations"),(37,"Paired change in departure risk","paired_risk_difference")]:
        chart(i,title,"Pairs" if i<37 else "Risk difference",{k:v[key] for k,v in behavior["contrast"].items()},sum(v["pairs"] for v in behavior["contrast"].values()),180)
    chart(38,"Cluster bootstrap and concentration bounds","Risk difference",{method:{k: (v["estimate"]["decision_ci"][idx] if typ=="bootstrap" else behavior["contrast"][k]["conservative_bound"][idx]) for k,v in contrasts.items()} for method,typ,idx in [("Bootstrap lower","bootstrap",0),("Bootstrap upper","bootstrap",1),("Bound lower","bound",0),("Bound upper","bound",1)]},2160,180,"Each contrast contains 540 pairs on the same 180 layouts.")
    pri=[r for r in sessions if r["cohort"]=="primary"]
    plot(39,"Active duration by assigned feedback","Mean accepted actions",pri,grouped(pri,"feedback_policy",lambda r:r["n"]))
    chart(40,"Matched landmark changes in first action","Disagreement proportion",{k:v["estimates"]["first"].get("decision") for k,v in lm["effects"].items()},sum(len(v["pairs"]) for v in lm["effects"].values()),len({r["family"] for v in lm["effects"].values() for r in v["pairs"]}))
    for i,title,key,col in [(41,"Neutral event-free survival","survival",None),(42,"Cumulative withdrawal incidence","incidence",0),(43,"Cumulative victory incidence","incidence",1),(44,"Cumulative exhaustion incidence","incidence",2),(45,"Decision-specific withdrawal hazard","at_step",1)]:
        chart(i,title,"Probability",{f"{b} turns":{n+(i==45):(x if col is None else x[col]) for n,x in enumerate(v[key]) if i!=45 or v["at_risk"][n]} for b,v in survival.items()},len(neutral),180,"Decision. Stratified by assigned budget.",style="curve")
    for i,t,values in [(46,"Landmark risk-set depletion",{k:{r["t"]:r[k] for r in sel} for k in ("applicable","active")}),
                       (47,"Model composition of survivors",{m:{r["t"]:r["composition"]["model_id"].get(m,0) for r in sel} for m in ("Qwen","SmolLM2","Granite")}),
                       (48,"Feasibility composition of survivors",{k:{r["t"]:r["composition"]["feasibility"].get(k,0) for r in sel} for k in ("True","False")})]:
        chart(i,t,"Sessions",values,len(neutral),180,"Completed decisions. Late risk sets contain selected survivors.",style="curve")
    counts(49,"Solver-certified failure classifications",sessions,"category")
    counts(50,"Onset of certified infeasibility",losses,lambda r:"Incident" if r["tau"] else "At reset")
    counts(51,"Decision at first incident feasibility loss",[r for r in losses if r["tau"]],"tau")
    counts(52,"Subsequent gameplay actions",losses,"post_gameplay")
    for i,key,title in [(53,"gameplay_rbu","Remaining budget used for gameplay"),(54,"budget_npip","Post-loss actions as fraction of initial budget"),(55,"historical_npip","Post-loss actions as fraction of observed duration")]:
        counts(i,title,[r for r in losses if r[key] is not None],lambda r:round(r[key],1))
    for i,k,group,title in [(56,"post_tokens","model_id","Recorded completion tokens after loss"),(57,"post_seconds","model_id","Inference time after loss"),(58,"post_gameplay","model_id","Gameplay after loss by model"),(59,"post_gameplay","game","Gameplay after loss by game"),(60,"post_gameplay",lambda r:r["model_id"]+" / "+r["game"],"Gameplay after loss by model and game")]:
        plot(i,title,"Mean per loss episode",losses,grouped(losses,group,lambda r:r[k]))
    plot(61,"Action repetition following certified loss","Mean repeated-action fraction",[r for r in losses if r["post_gameplay"]],grouped([r for r in losses if r["post_gameplay"]],"category",lambda r:1-len(set(a for a in r["actions"][r["tau"]:] if a!="LEAVE"))/r["post_gameplay"]))
    examples=read(CLOSE/"analyses/certified-examples.json")["examples"]
    vals={k:len(v["incident"]["certificate"]["preserving"]) for k,v in examples.items() if v["incident"]}
    chart(62,"Feasible alternatives at two example loss boundaries","Preserving actions",vals,len(vals),len({next(r["layout_family_id"] for r in sessions if r["session_id"]==v["id"]) for v in examples.values() if v["incident"]}),"First session by identifier within each incident category.")
    for i,key in [(63,"brier"),(64,"log_loss")]:
        chart(i,"Held-out "+key.replace("_"," ")+" by baseline","Loss",{k:v[key] for k,v in principal["scores"].items()},principal["n"],180)
    chart(65,"Incremental Brier improvement by fold","B7 minus B8",{k:v["brier"]["decision"] for k,v in principal["by_group"].items() if k.startswith("fold/")},principal["n"],180)
    chart(66,"Conditional uncertainty in incremental Brier score","B7 minus B8",{k:v for k,v in zip(("Lower","Estimate","Upper"),[principal["uncertainty"]["brier"]["decision_ci"][0],principal["uncertainty"]["brier"]["decision"],principal["uncertainty"]["brier"]["decision_ci"][1]])},principal["n"],180)
    chart(67,"Sensitivity to prediction weighting","Brier improvement",{k:principal["uncertainty"]["brier"][k] for k in ("decision","episode","family")},principal["n"],180)
    chart(68,"Calibration by held-out risk decile","Risk",{k:{n+1:v[k] for n,v in enumerate(principal["scores"]["B8"]["calibration_deciles"])} for k in ("observed","predicted")},principal["n"],180,"Risk decile. Counts and events accompany the calibration report.",style="curve")
    oof=sum((read_evidence(CLOSE/f"predictions/engaged-1-layout-{j}.json.gz")["records"] for j in range(4)),[])
    for i,roc in ((69,False),(70,True)):
        curves={}
        for b in ("B0","B7","B8"):
            y=np.array([r["y"] for r in oof]);p=np.array([r[b] for r in oof]);order=np.argsort(-p)
            ends=np.r_[np.where(np.diff(p[order]))[0],len(y)-1];tp=np.cumsum(y[order])[ends];fp=ends+1-tp
            # Fixed thresholds retain distinct probability ties. Duplicate x values use the final threshold at that x.
            curves[b]=dict(zip(fp/(len(y)-y.sum()) if roc else tp/y.sum(),tp/y.sum() if roc else tp/(tp+fp)))
        chart(i,"ROC by baseline" if roc else "Precision and recall by baseline","True-positive rate" if roc else "Precision",curves,len(oof),180,"False-positive rate." if roc else "Recall.",style="curve")
    horizons={}
    for h in (1,3,5,10):
        v=[folds[f"engaged-{h}-layout-{j}.json"] for j in range(4)]
        horizons[h]=sum(r["scores"]["B8"]["brier"]*r["test"] for r in v)/sum(r["test"] for r in v)
    chart(71,"B8 held-out Brier by prediction horizon","Brier score",horizons,len(oof),180,"Event prevalence changes with the horizon.")
    chart(72,"Removing one feature at a time","Brier change",{k.removeprefix("omit_"):v["differences"]["brier"]["decision"] for k,v in sens["ablations"].items()},len(oof),180)
    chart(73,"Refitted Brier improvement across exclusions","B7 minus B8",{k:v["differences"]["brier"]["decision"] for k,v in sens["refitted"].items()},len(oof),180,"Subset counts and event support are reported per exclusion.")
    for i,pattern in [(74,"game-"),(75,"model_matched-"),(76,"model_independent-"),(77,"joint-")]:
        v={k.removeprefix("engaged-1-").removesuffix(".json"):s for k,s in folds.items() if k.startswith("engaged-1-"+pattern) and "B8" in s["scores"]}
        supported=[read_evidence(CLOSE/"predictions"/(k+".gz"))["records"] for k in folds if k.startswith("engaged-1-"+pattern) and "B8" in folds[k]["scores"]]
        chart(i,"Held-out transfer · "+pattern.strip("-").replace("_"," "),"B7 minus B8 Brier",{k:s["scores"]["B7"]["brier"]-s["scores"]["B8"]["brier"] for k,s in v.items()},sum(len(rr) for rr in supported),len({r["family"] for rr in supported for r in rr}),"Discrimination is undefined for single-class test groups.")
    chart(78,"Predicting post-loss gameplay duration","Mean absolute error in actions",{k:v["mae"] for k,v in res["targets"]["post_gameplay"]["estimates"].items()},res["targets"]["post_gameplay"]["distribution"]["n"],res["families"])
    counts(79,"Session inference duration (seconds, ten-second bins)",sessions,lambda r:int(r["seconds"]//10)*10)
    plot(80,"Recorded completion throughput","Tokens per request-second",sessions,{m:sum(r["tokens"] for r in sessions if r["model_id"]==m)/sum(r["seconds"] for r in sessions if r["model_id"]==m) for m in ("Qwen","Granite","SmolLM2")})
    plot(81,"Largest sampled model RSS","GiB",sessions,{m:max(r["sampled_rss"] for r in sessions if r["model_id"]==m)/2**30 for m in ("Qwen","Granite","SmolLM2")})
    start=read(CLOSE/"manifests/authorization.json")["starting_resources"]
    chart(82,"Allocated storage at closeout start","MB",{k:start[k]/1e6 for k in ("additional_bytes","phase_bytes","traces_bytes","checkpoints_bytes")},1,0,"One host snapshot. Categories overlap.")
    plot(83,"Recorded completion tokens by model","Mean per session",sessions,grouped(sessions,"model_id",lambda r:r["tokens"]))
    plot(84,"Time spent after certified loss","Mean request-seconds per loss episode",losses,grouped(losses,"category",lambda r:r["post_seconds"]))
    write(FIG/"manifest.json",rows)


if __name__=="__main__":
    run()
