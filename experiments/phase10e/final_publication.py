"""Build the final research brief, audit prior figures and index the verified artifacts."""
import csv
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import sys
import textwrap
import xml.etree.ElementTree as XML

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import ROOT, digest
from experiments.phase10e.final_offline import FINAL


def figure_audit():
    from PIL import Image
    result=[]
    for item in read(CLOSE/"figures/manifest.json"):
        files={ext:CLOSE/"figures"/f"{item['id']:02d}.{ext}" for ext in ("csv","png","svg")}
        for ext,p in files.items():
            if digest(p)!=item["files"][ext]:
                raise ValueError(f"Figure checksum mismatch: {p.name}")
        with Image.open(files["png"]) as im:
            im.verify()
        XML.parse(files["svg"])
        with files["csv"].open() as f:
            rows=list(csv.DictReader(f))
        if not rows or not item["caption"] or item["denominator"]<1:
            raise ValueError(f"Empty figure evidence: {item['id']}")
        result.append(dict(id=item["id"],title=item["title"],source_rows=len(rows),status="HASH_AND_FORMAT_VERIFIED",
                           denominator=item["denominator"],families=item["families"],
                           provenance=str(files["csv"].relative_to(ROOT))))
    write(FINAL/"figures/audit.json",result)
    return result


def brief():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    s=read(FINAL/"statistics/results.json")
    b=read(FINAL/"verification/enrollment-verification-final.json")
    integ=read(FINAL/"audit/integrity.json")
    research=ROOT/"reports/PHASE_10E_FINAL_RESEARCH_REPORT.md"
    p=FINAL/"reports/phase10e-final.pdf"
    p.parent.mkdir(parents=True,exist_ok=True)
    def page(pdf, title, sections, number):
        fig=plt.figure(figsize=(8.27,11.69),facecolor="#f6f8f8")
        fig.text(.09,.935,"SISYPHUS-AI  /  PHASE 10E",fontweight="bold",fontsize=10,color="#176373")
        fig.text(.09,.886,title,fontsize=25,fontweight="bold",color="#192a30")
        y=.819
        for heading,body in sections:
            lines=textwrap.wrap(body,81)
            fig.text(.09,y,heading,fontsize=12,fontweight="bold",color="#176373")
            fig.text(.09,y-.031,"\n".join(lines),va="top",fontsize=11,linespacing=1.6,color="#192a30")
            y-=.08+len(lines)*.021
        fig.text(.09,.043,"Exploratory research  /  Evidence and methods in the accompanying Markdown report",fontsize=8,color="#526166")
        fig.text(.89,.043,str(number),fontsize=9,color="#526166")
        pdf.savefig(fig);plt.close(fig)
    with PdfPages(p,metadata={"Title":"Phase 10E offline research closeout","CreationDate":None,"ModDate":None}) as pdf:
        page(pdf,"Evidence and measurement",[
          ("Independent evidence",f"{b['validated']:,} original sessions were replayed. {b['calls']:,} historical requests produced {b['actions']:,} accepted actions. Original runs were preserved and the offline analysis added {integ['new_experimental_inference']} model requests."),
          ("The action instrument changes decisions",f"Numeric action names disagreed with the canonical LEAVE-versus-play decision in {s['measurement']['R1']['overall']['leave']['events']} of {s['measurement']['R1']['overall']['n']} matched variants. All 3,162 variants were reconciled. Rotations reuse the same game state."),
          ("Matched feedback","All 368 eligible branches were observed. Neither optimistic nor pessimistic matched comparisons produced a departure discordance. Both comparisons have eight eligible layout families, which limits precision."),
          ("Survival and loss","The analysis treats budget exhaustion and victory as terminal competing events. Post-loss resource accounting starts after the recorded certified loss boundary.")],1)
        page(pdf,"Prediction and research decision",[
          ("Forecasting","Gameplay history improved the original held-out Brier score by 0.0000757. The improvement disappeared after removing SmolLM2 Dungeon. The observed comparisons do not establish calibration or transfer across all models and games."),
          ("Resources after certified loss",f"The verified game trajectories contain {s['persistence']['totals']['post_gameplay']:,} continued gameplay actions and {s['persistence']['totals']['post_leave']:,} terminal LEAVE decisions after infeasibility. Resource forecasting at a boundary known to the evaluator has exploratory support."),
          ("Research conclusion","Sisyphus-AI offers paired evidence about the withdrawal instrument and post-loss gameplay expenditure. Independent replication and a revised measurement design are needed before extending the scientific claims."),
          ("Reproduction","The final offline runner reads the original local evidence and writes a separate analytical namespace. The project report links the proof, figures and exact commands. Phase 11 remains unstarted.")],2)
    if not research.is_file():
        raise ValueError("Missing companion research report")
    return p


def index():
    files={}
    for p in FINAL.rglob("*"):
        if p.is_file() and p.suffix in (".json",".csv",".bib",".pdf",".png",".md") and not any(
            x in p.parts for x in ("clean","attempts")
        ) and p.name not in ("artifact-index.json","input.json"):
            files[str(p.relative_to(ROOT))]=digest(p)
    for p in sorted((ROOT/"reports").glob("PHASE_10E_FINAL*.md")):
        files[str(p.relative_to(ROOT))]=digest(p)
    write(FINAL/"reproduction/artifact-index.json",files)
    write(FINAL/"reproduction/environment.json",dict(python=sys.version,dependencies={p:version(p) for p in ("numpy","matplotlib","pillow","fastapi")}))
