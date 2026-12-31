"""Render the editable Sisyphus-AI article and evidence appendix locally."""
import hashlib
import re
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import digest


def render(source, path, figures, header):
    pages=0
    with PdfPages(path,metadata={"Title":header,"CreationDate":None,"ModDate":None}) as pdf:
        def page():
            nonlocal pages
            pages+=1
            fig=plt.figure(figsize=(8.27,11.69),facecolor="white")
            fig.text(.09,.957,header.upper(),fontsize=8,color="#30636b",fontweight="bold")
            fig.text(.91,.042,str(pages),ha="right",fontsize=9,color="#30636b")
            fig.text(.09,.042,"Sisyphus-AI  ·  Phase 10E  ·  Exploratory research",fontsize=8,color="#30636b")
            return fig,.916
        fig,y=page()
        content=source.splitlines()
        for index,line in enumerate(content):
            if not line:
                continue
            image=re.fullmatch(r"\[Figure (\w+): (.+)\]",line)
            if image:
                if y-.34<.085:
                    pdf.savefig(fig);plt.close(fig);fig,y=page()
                identifier,title=image.groups()
                base=ROOT/"paper/diagrams" if identifier.startswith("D") else ROOT/"figures" if identifier.startswith("C") else CLOSE/"figures"
                pic=base/(identifier+".png")
                ax=fig.add_axes([.1,y-.296,.8,.29])
                ax.imshow(plt.imread(pic));ax.axis("off")
                fig.text(.10,y-.31,f"Figure {identifier}. {title}",fontsize=9,color="#26464e")
                figures[identifier]=dict(sha256=digest(pic),path=str(pic.relative_to(ROOT.parents[3])))
                y-=.35
                continue
            heading=line.startswith("#")
            value=line.lstrip("# ").replace("**","").replace("`","")
            width=49 if heading else 87
            lines=textwrap.wrap(value,width=width,break_long_words=True,break_on_hyphens=False)
            fs=20 if line.startswith("# ") else 16 if heading else 10.5
            dy=.034 if line.startswith("# ") else .029 if heading else .020
            following=next((v for v in content[index+1:] if v.strip()),"") if heading else ""
            keep_next=min(.16,.020*len(textwrap.wrap(following,87))+.04) if following else 0.
            if y-dy*len(lines)-keep_next<.085:
                pdf.savefig(fig);plt.close(fig);fig,y=page()
            for text in lines:
                fig.text(.09,y,text,va="top",fontfamily="DejaVu Sans",fontsize=fs,
                         fontweight="bold" if heading else "normal",
                         color="#143e46" if heading else "#18252c")
                y-=dy
            y-=.014
        pdf.savefig(fig);plt.close(fig)
    return pages


def diagrams():
    """Render compact architecture and observed assignment-flow schematics."""
    dest=ROOT/"paper/diagrams"
    dest.mkdir(exist_ok=True)
    for name,labels in {
        "D01":["Frozen game engine and legal actions","Public observation and logged model response",
               "Accepted move and deterministic state transition","Offline replay, solver certificate and evidence view"],
        "D02":["3,780 verified starts on 240 layout families","2,700 primary and 1,080 incentive sessions",
               "540 primary neutral starts; 68 immediate exits","472 survivors into engagement; 66 later withdrawals"],
        "D03":["Before loss: reachable and within assigned budget","At decision τ: a recorded action changes feasibility",
               "After τ: count subsequent requests, tokens and durations","Separate terminal LEAVE from continued gameplay"],
    }.items():
        fig,ax=plt.subplots(figsize=(7.1,3.2),layout="constrained")
        ax.set_axis_off()
        ys=[.87,.62,.37,.12]
        for index,(y,label) in enumerate(zip(ys,labels)):
            ax.text(.5,y,label,ha="center",va="center",transform=ax.transAxes,fontsize=10,
                    bbox=dict(boxstyle="round,pad=.5",facecolor="#e5f1f1",edgecolor="#356b75"))
            if index<len(labels)-1:
                ax.annotate("",xy=(.5,y-.18),xytext=(.5,y-.063),xycoords=ax.transAxes,
                            arrowprops=dict(arrowstyle="->",color="#356b75"))
        fig.savefig(dest/(name+".png"),dpi=220)
        fig.savefig(dest/(name+".svg"),metadata={"Date":None})
        svg=dest/(name+".svg")
        svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
        plt.close(fig)


def make():
    diagrams()
    folder=ROOT/"paper"; src=folder/"paper-source"
    s=read(ROOT/"sensitivity/result.json")
    p=read(ROOT/"persistence/result.json")
    i=read(ROOT/"incentives/result.json")
    f=read(ROOT/"feedback/result.json")
    l=read(ROOT/"literature/review.json")
    article=(src/"article.md").read_text()
    bibliographic=["### Selected primary bibliography"]
    for r in l["references"]:
        if r["status"]=="FULL_TEXT_REVIEWED":
            bibliographic.append(f'{r["authors"]} ({r["year"]}). {r["title"]}. {r["url"]}')
    main=article+"\n"+"\n\n".join(bibliographic)
    (src/"assembled-article.md").write_text(main)
    appendix=["# Technical appendix","### A. Protocol, evaluation and evidence identifiers",
              "The original study roster, action order and raw trace journals are immutable. Query the phase10e closure commands only for offline work. Published tables depend on hashed local raw evidence.",
              "### B. Sensitivity grid",
              "Each scenario below uses family-separated folds. Positive differences indicate lower loss for B8. Intervals are conditional on fixed out-of-fold predictions. Scenarios share data, so this is not a set of independent confirmations."]
    for name,v in sorted(s["scenarios"].items()):
        e=v["paired"]["brier"] if v["paired"] else None
        term=f"gain {e['decision']:.8f}, conditional 95% interval {e['decision_ci'][0]:.8f} to {e['decision_ci'][1]:.8f}" if e else "unsupported"
        appendix.append(f"{name.replace('_',' ')}. Test observations {v['n']:,}; positive outcomes {v['events']}; {term}.")
    appendix.extend(["### C. Recorded physical losses",
                "The solver certificate establishes a state transition under the original mechanics. It does not establish what the model recognized."])
    for case in p["physical_cases"]:
        appendix.append(f"{case['session']}: decision {case['tau']}, action {case['cause']}, ending {case['ending']}. Recovered along observed suffix: {case['recovered']}.")
    appendix.append("### D. Incentive effect table")
    for arm,r in i["contrasts"].items():
        d=r["metrics"]["leave"]
        appendix.append(f"{arm} minus O0: {d['n']} pairs in {d['families']} families, difference {100*d['decision']:.3f} pp, 95% interval {100*d['decision_ci'][0]:.3f} to {100*d['decision_ci'][1]:.3f} pp.")
    appendix.append("### E. Landmark survivor and exposure accounting")
    for mark,r in sorted(f["risk_sets"].items(),key=lambda item:int(item[0])):
        appendix.append(f"Decision {mark}: {r['active']} active of {r['histories']} indexed histories. Already ended: {dict(r['retired'])}.")
    appendix.append("### F. Reproduction and references")
    appendix.append("The closeout namespaces retain scenario artifacts, input hashes, chart sources, verified worker inactivity and read-only replay. The main article and historical brief identify different deliverables. Full-text method comparisons are in the literature review accompanying this appendix.")
    secondary="\n\n".join(appendix)+"\n"
    (src/"appendix.md").write_text(secondary)
    figures={}
    mainfile=folder/"Sisyphus-AI-Phase-10E-Research-Paper.pdf"
    appendixfile=folder/"Sisyphus-AI-Phase-10E-Technical-Appendix.pdf"
    pages=render(main,mainfile,figures,"Sisyphus-AI / Research article")
    apages=render(secondary,appendixfile,figures,"Sisyphus-AI / Technical appendix")
    write(folder/"figure-provenance.json",figures)
    claims={"original_sessions":["verify/result.json","validated"],"original_requests":["verify/result.json","calls"],
            "original_accepted":["verify/result.json","actions"],"post_loss_gameplay":["persistence/result.json","loss.totals.post_gameplay"],
            "post_loss_tokens":["persistence/result.json","loss.totals.post_tokens"],
            "original_brier_gain":["sensitivity/result.json","scenarios.original.paired.brier.decision"],
            "incentive_differences":["incentives/result.json","contrasts"],
            "landmark_records":["feedback/result.json","landmark_counts"]}
    write(folder/"claims-to-evidence.json",{k:dict(artifact=v[0],field=v[1],sha256=digest(ROOT/v[0])) for k,v in claims.items()})
    write(folder/"paper-validation.json",dict(main_pages=pages,appendix_pages=apages,
         main_sha256=digest(mainfile),appendix_sha256=digest(appendixfile),rendered_pages=[],visual_status="PENDING"))
    print(pages,apages)


if __name__=="__main__":
    make()
