"""Render the corrected article, figures and comparisons directly from the refits."""
from collections import Counter
import csv
from pathlib import Path
import re
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.completion_paper import render
from experiments.phase10e.design import ROOT as REPO, digest

DEST=ROOT/"convergence"
KEYS=("original","exclude_SmolLM2_dungeon","after_5","after_10")
LABELS=("All engaged decisions","Without SmolLM2 Dungeon","After decision five","After decision ten")


def postloss():
    """Independently join each replayed loss boundary to the accepted action sequence."""
    sessions={r["session_id"]:r for r in read(CLOSE/"datasets/sessions.json")}
    inventory=read(CLOSE/"analyses/solver-persistence.json")["episodes"]
    if len(inventory)!=len(sessions) or {r["id"] for r in inventory}!=sessions.keys():
        raise ValueError("Mismatched loss inventory")
    counts=Counter()
    for row in inventory:
        tau=row["resource"]["tau"]
        if tau is not None:
            actions=sessions[row["id"]]["actions"]
            if not 0<=tau<=len(actions):
                raise ValueError("Boundary outside observed episode")
            counts["initial" if tau==0 else "incident"]+=sum(a!="LEAVE" for a in actions[tau:])
    counts["total"]=counts["initial"]+counts["incident"]
    if counts["total"]!=read(ROOT/"persistence/result.json")["loss"]["totals"]["post_gameplay"]:
        raise ValueError("Replayed action counts disagree")
    return dict(counts)


def charts(scenarios, old, fits):
    folder=DEST/"figures"
    folder.mkdir(exist_ok=True)
    manifest={}
    plt.rcParams["svg.hashsalt"]="sisyphus-phase10e"
    def save(name,title,source,columns,rows,plot):
        csvpath=folder/(name+".csv")
        with csvpath.open("w",newline="") as stream:
            writer=csv.writer(stream,lineterminator="\n");writer.writerow(columns);writer.writerows(rows)
        fig,ax=plt.subplots(figsize=(8.6,4.6),layout="constrained")
        plot(ax)
        ax.set_title(title,loc="left",weight="bold")
        ax.spines[["right","top"]].set_visible(False)
        for ext in ("png","svg"):
            fig.savefig(folder/(name+"."+ext),dpi=160,metadata={"Date":None} if ext=="svg" else {})
        svg=folder/(name+".svg")
        svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
        plt.close(fig)
        manifest[name]=dict(title=title,source=source,source_sha256=digest(ROOT/source),
            files={ext:digest(folder/(name+"."+ext)) for ext in ("csv","png","svg")})
    rows=[(n,old[n]["paired"]["brier"]["decision"],scenarios[n]["paired"]["brier"]["decision"],
           *scenarios[n]["paired"]["brier"]["decision_ci"]) for n in KEYS]
    def effects(ax):
        for y,(_,a,b,l,h) in enumerate(rows):
            ax.plot([l*1e6,h*1e6],[y,y],color="#007b83")
            ax.scatter([a*1e6,b*1e6],[y+.12,y],c=["#a5572c","#007b83"],s=34)
        ax.axvline(0,color=".6",lw=1)
        ax.set(yticks=range(4),yticklabels=LABELS,xlabel="Brier gain × 1,000,000  ·  brown historical, teal converged with conditional 95% interval")
    save("effects","History advantage depends on the risk set","convergence/scenario-results.json",
        ("scenario","historical","converged","lower","upper"),rows,effects)
    rs=[(d["fit_id"],d["historical"]["pre_update_gradient_linf"],d["final_gradient_linf"]) for d in fits]
    def residuals(ax):
        for i,label in ((1,"Historical"),(2,"Converged")):
            vals=np.sort([r[i] for r in rs]);ax.plot(vals,np.arange(1,len(vals)+1)/len(vals),label=label)
        ax.axvline(.0001,color="#a5572c",ls="--");ax.set(xscale="log",xlabel="Gradient infinity norm",ylabel="Fraction of fits");ax.legend()
    save("residuals","Numerical residual across all sensitivity fits","convergence/fit-diagnostics.json",("fit","historical","converged"),rs,residuals)
    rows2=[(d["fit_id"],d["baseline"],d["iterations"]) for d in fits]
    def iterations(ax):
        for b in (7,8):
            ax.hist([v for _,k,v in rows2 if k==b],bins=15,alpha=.55,label=f"B{b}")
        ax.set(xlabel="BFGS iterations",ylabel="Fits");ax.legend()
    save("iterations","Iterations to the gradient stopping criterion","convergence/fit-diagnostics.json",("fit","baseline","iterations"),rows2,iterations)
    changes=Counter()
    for k,r in scenarios.items():
        if r["paired"]:
            direction=lambda v:"positive" if v>0 else "negative" if v<0 else "zero"
            changes[direction(old[k]["paired"]["brier"]["decision"])+" → "+direction(r["paired"]["brier"]["decision"])]+=1
    for name,title,counts,source in [
        ("directions","Direction of the paired Brier estimate",changes,"convergence/scenario-results.json"),
        ("coverage","Numerical fitting coverage",Counter({"Historical above 0.0001":sum(d["historical"]["pre_update_gradient_linf"]>.0001 for d in fits),
             "Converged at 0.0000001":sum(d["final_gradient_linf"]<=1e-7 for d in fits)}),"convergence/fit-diagnostics.json"),
        ("clauses","Original requirements by disposition",Counter(r["status"] for r in read(ROOT/"requirements/clauses.json")),"requirements/clauses.json")]:
        values=sorted(counts.items())
        def bars(ax):
            labels,n=zip(*values)
            ax.barh(labels,n,color="#28767c");ax.set_xlabel("Original clauses" if name=="clauses" else "Fits" if name=="coverage" else "Paired scenarios")
        save(name,title,source,("category","count"),values,bars)
    write(folder/"manifest.json",manifest)


def publish():
    old=read(ROOT/"sensitivity/result.json")["scenarios"]
    scenarios=read(DEST/"scenario-results.json")["scenarios"]
    fits=read(DEST/"fit-diagnostics.json")
    principal=read(DEST/"prediction/principal.json")
    summary=read(DEST/"convergence-summary.json")
    counts=postloss()
    write(DEST/"postloss.json",counts)
    charts(scenarios,old,fits)
    previous=ROOT/"paper-v2"
    folder=ROOT/"paper-v3"
    src=folder/"paper-source"
    src.mkdir(exist_ok=True,parents=True)
    shutil.copytree(previous/"diagrams",folder/"diagrams",dirs_exist_ok=True)
    for name in ("effects","residuals"):
        shutil.copyfile(DEST/"figures"/(name+".png"),folder/"diagrams"/("D"+name+".png"))
    methodology=("The estimators minimize sample-weight-normalized multinomial negative log likelihood with a ridge penalty on non-intercept coefficients. "
        "Training means and population standard deviations determine feature scaling, with transformed features clipped at six standard deviations. "
        "The historical procedure records the gradient before update 450. Its class weights are divided out of held-out softmax odds. "
        "The corrected BFGS fits use the same partitions, weights and ridge penalty, with Armijo backtracking and a recomputed gradient infinity norm at most 0.0000001. "
        "An absent cause has an unbounded negative intercept in the full parameterization. Its limiting probability is zero. Optimizing over the observed causes estimates the same objective infimum. "
        "Intercepts are identifiable only up to a common additive shift. No finite coefficient for an absent class is estimated.")
    correction=(f"The historical principal gain was {old['original']['paired']['brier']['decision']:.8f}. The corrected B7 and B8 scores are "
        f"{scenarios['original']['B7']['brier']:.8f} and {scenarios['original']['B8']['brier']:.8f}. "
        "Positive gain denotes lower mean squared error with history. Each interval resamples layouts 10,000 times with held-out predictions fixed. "
        "Separate scenario refits assess changes to the training population. The intervals omit training-estimation uncertainty.")
    effectlines=[]
    for k,label in zip(KEYS,LABELS):
        r=scenarios[k]["paired"]["brier"]
        effectlines.append(f"{label}. Historical gain {old[k]['paired']['brier']['decision']:.8f}, corrected gain {r['decision']:.8f}, conditional 95% interval [{r['decision_ci'][0]:.8f}, {r['decision_ci'][1]:.8f}].")
    interpretation=("Three exclusion or later-decision point estimates changed sign. Removing SmolLM2 Dungeon leaves an interval spanning zero. "
        "After decision five the decision-weighted interval is narrowly positive, while the equal-layout interval spans zero. After decision ten both intervals span zero. "
        "These exploratory comparisons share layouts and decisions. They support neither a general stopping rule nor an independently validated predictive effect.")
    evidence=read(ROOT/"literature/bibliographic-verification.json")
    article=(previous/"paper-source/assembled-article.md").read_text()
    start=article.index("The original Brier scores were")
    end=article.index("### Engineering validation",start)
    calibration=principal["scores"]["B8"]
    expected=principal["events"]/calibration["observed_expected"]
    article=article[:start]+"\n\n".join([methodology,correction,*effectlines,interpretation,
        f"The corrected B8 forecasts sum to {expected:.2f} departures across {principal['n']:,} held-out decisions, with {principal['events']} observed. "
        f"Average precision is {calibration['average_precision']:.4f}. Training-only estimation precedes all held-out calibration diagnostics.",
        "[Figure Deffects: Historical and corrected Brier improvements]",
        "[Figure Dresiduals: Gradient residuals for paired baseline fits]",
        f"The {len(scenarios)} scenarios include all {sum('remove_family' in v['settings'] and k.startswith('exclude_positive') for k,v in scenarios.items())} positive-family deletions. "
        f"All {len(fits)} applicable sensitivity fits met the stopping criterion. The worst residual was {summary['max_residual']:.3g}.",
        ""])+ "\n"+article[end:]
    article=article.replace("80,777 gameplay actions",f"80,777 gameplay actions ({counts['initial']:,} after initial infeasibility and {counts['incident']:,} after incident infeasibility)",1)
    appendix=(previous/"paper-source/appendix.md").read_text()
    lines=[]
    for k,r in sorted(scenarios.items()):
        if r["paired"]:
            b=r["paired"]["brier"];lo,hi=b["decision_ci"]
            lines.append(f"{k.replace('_',' ')}. Decisions {r['n']:,}, departures {r['events']}. B7 {r['B7']['brier']:.8f}, B8 {r['B8']['brier']:.8f}, gain {b['decision']:.8f}, conditional interval [{lo:.8f}, {hi:.8f}].")
    appendix=appendix[:appendix.index("Each scenario")]+methodology+"\n\n"+correction+"\n\n"+"\n\n".join(lines)+"\n\n"+appendix[appendix.index("### C. Recorded"): ]
    executive=(previous/"paper-source/executive-summary.md").read_text()
    a=executive.index("History prediction");b=executive.index("\n\n",a)
    executive=executive[:a]+correction+" "+interpretation+executive[b:]
    figures={}
    outputs={}
    for file,name,text in (("article","Research-Paper",article),("appendix","Technical-Appendix",appendix),("executive-summary","Executive-Summary",executive)):
        path=folder/f"Sisyphus-AI-Phase-10E-{name}.pdf"
        (src/(file+".md")).write_text(text)
        pages=render(text,path,figures,"Phase 10E · "+name.replace("-"," "))
        outputs[file]=dict(pages=pages,sha256=digest(path),source_sha256=digest(src/(file+".md")))
    write(folder/"figure-provenance.json",figures)
    write(folder/"bibliography.json",evidence)
    write(folder/"publication.json",dict(documents=outputs,sensitivity_sha256=digest(DEST/"scenario-results.json"),
        sources={name:digest(DEST/name) for name in ("prediction/principal.json","postloss.json","fit-diagnostics.json")}))
    claims=read(previous/"claims-to-evidence.json")
    for k in KEYS:
        claims["corrected_"+k]=dict(artifact="convergence/scenario-results.json",field=f"scenarios/{k}/paired/brier",sha256=digest(DEST/"scenario-results.json"))
    write(folder/"claims-to-evidence.json",claims)
    reports=REPO/"reports"
    text="\n\n".join([methodology,correction,*effectlines,interpretation])
    (reports/"PHASE_10E_FINAL_CONVERGED_PREDICTION_RESULTS.md").write_text("# Corrected predictions\n\n"+text+"\n")
    (reports/"PHASE_10E_FINAL_HISTORICAL_VS_CONVERGED.md").write_text("# Historical and corrected estimates\n\n"+"\n\n".join(effectlines)+"\n\n"+interpretation+"\n\n[All scenario comparisons](../outputs/phase-10e/final/completion/convergence/historical-comparison.csv)\n")
    (reports/"PHASE_10E_FINAL_NUMERICAL_CONVERGENCE_AUDIT.md").write_text("# Numerical convergence audit\n\n"+methodology+
        f"\n\nThe archived diagnostic exceeded 0.0001 in {sum(d['historical']['pre_update_gradient_linf']>.0001 for d in fits)} fits. "
        f"The corrected analysis contains {len(fits)} sensitivity fits with maximum gradient residual {summary['max_residual']:.9g}. "
        f"Absent causes occurred in {summary['absent_class_fits']} fits. The nonparametric prevalence scenario requires no optimization.\n\n"
        "[Per-fit diagnostics](../outputs/phase-10e/final/completion/convergence/fit-diagnostics.json)\n")
    write(DEST/"objective-audit.json",dict(method=methodology,training_features="encode from the original baseline code",
        intended_precision="float64",historical_iterations=450,original_gradient_threshold=.0001,threshold=1e-7,
        objective_sha256=digest(Path(__file__).with_name("convergence_fit.py"))))


if __name__=="__main__":
    publish()
