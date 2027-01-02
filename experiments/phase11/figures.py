"""Render Phase 11 public figure files from the aggregate scientific results."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.planning import OUT


def render(directory):
    historical=directory/"results.json"
    data=read(historical)
    target=directory/"figures"
    target.mkdir(exist_ok=True)
    plt.rcParams.update({"svg.hashsalt":"phase11","font.size":10})
    manifest={}
    def chart(name,title,columns,rows,plot):
        with (target/f"{name}.csv").open("w",newline="") as f:
            writer=csv.writer(f,lineterminator="\n");writer.writerow(columns);writer.writerows(rows)
        fig,ax=plt.subplots(figsize=(8,4.4),layout="constrained")
        plot(ax)
        ax.set_title(title,loc="left",weight="bold")
        ax.spines[["right","top"]].set_visible(False)
        for ext in ("svg","png"):
            path=target/f"{name}.{ext}"
            fig.savefig(path,dpi=160,metadata={"Date":None} if ext=="svg" else {})
            if ext=="svg":
                path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines())+"\n")
        plt.close(fig)
        manifest[name]=dict(title=title,files={ext:digest(target/f"{name}.{ext}") for ext in ("csv","svg","png")})
    def contrast_display(ax,rows,units):
        for i,(label,value,lo,hi,_,_) in enumerate(rows):
            ax.plot([lo,hi],[i,i],color="#15767b",lw=2)
            ax.scatter(value,i,color="#293e55",zorder=3)
        ax.set(yticks=range(len(rows)),yticklabels=[r[0] for r in rows],xlabel=units)
        ax.axvline(0,color="#777777",lw=1)
    for key,label,units in (("H1","Neutral minus truthful","Normalized gameplay expenditure"),
                            ("H2","Structural minus history","Family-weighted MAE gain (actions)")):
        r=data["primary"][key]
        rows=[(label,r["estimate"],*r["interval"],r["families"],r["practical_margin"])]
        def plot(ax,r=r,rows=rows,units=units):
            contrast_display(ax,rows,units+" · 97.5% interval")
            ax.axvline(r["practical_margin"],color="#9e5129",ls="--",label="Practical margin")
            ax.legend()
        chart("primary-"+key.lower(),key+" · "+label,("contrast","estimate","lower","upper","families","margin"),rows,plot)
    enrollment=list(data["cohorts"].items())
    chart("enrollment","Verified experimental cells",("cohort","cells"),enrollment,
        lambda a:a.bar([x[0] for x in enrollment],[x[1] for x in enrollment],color="#15767b"))
    cif=[(r["step"],r["risk"],r["survival"],*(r["cif"][k] for k in ("leave","victory","budget"))) for r in data["incidence"]]
    def cifs(ax):
        for i,label in ((3,"LEAVE"),(4,"Victory"),(5,"Budget")):
            ax.step([0]+[r[0] for r in cif],[0]+[r[i] for r in cif],where="post",label=label)
        ax.set(xlabel="Accepted decision",ylabel="Cumulative incidence · 540 starting sessions")
        ax.legend()
    chart("withdrawal","Competing outcomes during natural play",("decision","risk","survival","leave","victory","budget"),cif,cifs)
    reps=[(k,r["estimate"],*r["interval"],r["families"],.05) for k,r in data["representation"].items() if k.endswith("/leave")]
    def representation(ax):
        contrast_display(ax,reps,"Paired LEAVE/play disagreement · 95% descriptive interval")
        ax.axvline(.05,color="#9e5129",ls="--",label="Practical margin")
        ax.legend()
    chart("representation","Decision representation changes observed withdrawal",("arm","estimate","lower","upper","families","margin"),reps,representation)
    exp=[(k,r["mae"],r["layout_mae"],r["rmse"],r["n"],r["families"]) for k,r in data["natural_variation"]["all"]["expenditure"].items()]
    def error(ax):
        ax.barh([r[0] for r in exp],[r[2] for r in exp],color="#15767b")
        ax.set_xlabel("Equal-family mean absolute error (actions)")
    chart("expenditure","Frozen expenditure predictors at decision five",("baseline","mae","family_mae","rmse","episodes","families"),exp,error)
    transfer=[(k.removesuffix("/expenditure"),r["estimate"],*r["interval"],r["families"],1.) for k,r in data["holdings"].items()
              if k.endswith("/expenditure") and not k.startswith("joint/")]
    chart("transfer","Leave-one-game and leave-one-model expenditure gains",
          ("holdout","estimate","lower","upper","families","margin"),transfer,
          lambda ax:contrast_display(ax,transfer,"Family-weighted MAE gain (actions) · 95% descriptive interval"))
    calibration=[(model,i,row["n"],row["predicted"],row["observed"]) for model in ("7","8")
                 for i,row in enumerate(data["natural_variation"]["all"]["withdrawal"][model]["reliability_deciles"],1)]
    def reliability(ax):
        for model in ("7","8"):
            vals=[r for r in calibration if r[0]==model]
            ax.plot([r[3] for r in vals],[r[4] for r in vals],marker="o",label="B"+model)
        maximum=max(max(r[3:]) for r in calibration)
        ax.plot([0,maximum],[0,maximum],ls="--",color="#777777",label="Ideal")
        ax.set(xlabel="Mean frozen probability",ylabel="Observed withdrawal fraction")
        ax.legend()
    chart("calibration","Withdrawal reliability by prediction decile",("baseline","decile","decisions","predicted","observed"),
          calibration,reliability)
    persistence=[(k,r["n"],r["families"],r["post_gameplay"],r["post_leave"]) for k,r in data["natural_persistence"].items()]
    def losses(ax):
        ax.barh([r[0].replace("_"," ") for r in persistence],[r[3] for r in persistence],color="#15767b")
        ax.set_xlabel("Accepted gameplay actions after certified loss")
    chart("persistence","Natural gameplay beyond certified loss",("loss_kind","sessions","families","gameplay_after_loss","leave_after_loss"),
          persistence,losses)
    costs=[(k,r["n"],r["request_seconds"],r["reported_total_tokens"],r["missing_token_requests"])
           for k,r in data["arm_results"].items()]
    def resource(ax):
        ax.barh([r[0] for r in costs],[r[2]/60 for r in costs],color="#15767b")
        ax.set_xlabel("Recorded model request time (minutes)")
    chart("resources","Request-time expenditure by assigned arm",("arm","cells","request_seconds","reported_tokens","missing_token_requests"),
          costs,resource)
    write(target/"manifest.json",dict(analysis_sha256=digest(historical),figures=manifest))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory",type=Path,default=OUT/"closeout")
    render(parser.parse_args().directory)
