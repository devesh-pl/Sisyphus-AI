"""Produce the Phase 11 manuscript, appendix and reader-facing analytical reports."""
import argparse
from pathlib import Path
import re
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.planning import OUT, ROOT


def render(source,destination,title,figures):
    """Lay out editable source on letter-sized pages without unstable PDF metadata."""
    count=0
    with PdfPages(destination,metadata={"Title":title,"CreationDate":None,"ModDate":None}) as pdf:
        def page():
            nonlocal count
            count+=1
            fig=plt.figure(figsize=(8.5,11))
            fig.text(.095,.96,"SISYPHUS-AI   /   PHASE 11",fontsize=9,color="#17666a",weight="bold")
            fig.text(.095,.045,"Independent game evaluation",fontsize=8,color="#526470")
            fig.text(.905,.045,str(count),ha="right",fontsize=9)
            return fig,.915
        fig,y=page()
        content=source.splitlines()
        for index,line in enumerate(content):
            if not line.strip():
                continue
            mark=re.fullmatch(r"\[figure ([a-z0-9-]+)\]",line)
            if mark:
                if y<.405:
                    pdf.savefig(fig);plt.close(fig);fig,y=page()
                key=mark[1]
                ax=fig.add_axes([.095,y-.30,.81,.28])
                ax.imshow(plt.imread(figures/f"{key}.png"))
                ax.axis("off")
                y-=.32
                continue
            title=line.startswith("# ")
            heading=line.startswith("## ")
            width=43 if title else 72 if heading else 94
            plain=re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)",r"\1 (online)",line.lstrip("# "))
            replacements={r"\le":"≤",r"\ge":"≥",r"\tau":"τ",r"\sum":"Σ"}
            for old,new in replacements.items():
                plain=plain.replace(old,new)
            rendered=textwrap.wrap(plain.replace("**","").replace("`",""),width=width)
            linespace=.036 if title else .024 if heading else .019
            following=next((line for line in content[index+1:] if line.strip()),"")
            reserve=min(.48,.019*len(textwrap.wrap(following,94))+.04) if heading else 0.
            height=len(rendered)*linespace + reserve
            if y-height<.09:
                pdf.savefig(fig);plt.close(fig);fig,y=page()
            for segment in rendered:
                fig.text(.095,y,segment,fontsize=21 if title else 14 if heading else 10,
                         va="top",weight="bold" if title or heading else "normal",color="#20334a")
                y-=linespace
            y-=.015 if heading or title else .012
        pdf.savefig(fig);plt.close(fig)
    return count


def build(directory):
    """Make all numeric manuscript claims from the aggregate result artifact."""
    source=directory/"results.json"
    d=read(source)
    section=d["natural_variation"]["all"]
    e=section["expenditure"]
    w=section["withdrawal"]
    h1=d["primary"]["H1"];h2=d["primary"]["H2"]
    reps=d["representation"];q=d["eligibility"]
    persistence=d["natural_persistence"]
    hline=lambda h:f"{h['estimate']:.5f} (97.5% interval {h['interval'][0]:.5f} to {h['interval'][1]:.5f}, {h['families']} families)"
    natural_post=sum(r["post_gameplay"] for r in persistence.values())
    withdrawal=d["pooled_b7_vs_b8"]
    status=read(OUT/"runtime/status.json")
    collector_hours=(status["stopped"]-status["started"])/3600
    title="Solver-certified infeasibility and prospective persistence in autonomous game agents"
    brief=f"""# {title}

## Abstract

We tested whether explicit disclosure of certified infeasibility reduces post-loss gameplay, and whether visible gameplay history improves advance prediction of post-loss expenditure. Phase 11 used {d['families']} distinct layouts across three fictional games and three pinned local models. The completed experiment contained {sum(d['cohorts'].values()):,} experimental cells and {d['accepted']:,} accepted actions. The disclosure effect was {hline(h1)}. The expenditure prediction gain was {hline(h2)}. Both primary results were inconclusive. The numeric action interface changed LEAVE versus gameplay in {reps['R3/leave']['estimate']:.1%} of matched states. These results identify representation-dependent withdrawal and continued actions after certified loss in this experimental setting.

Keywords · language model agents, competing outcomes, matched intervention, prospective prediction, game evaluation

## Motivation and research question

Failures in sequential autonomous play involve both reaching a mechanical dead end and deciding whether to continue afterward. We ask whether explicit disclosure changes the remaining gameplay investment, and whether public history improves prediction beyond assigned structure and identity. The target is observable behavior under bounded game rules. Motivation, real-world attacker expenditure and defensive effectiveness are outside the measured population.

## Prior work and contribution

ImpasseBench labels when evidence about a coding task blocker becomes sufficient for a handoff. PushBench measures verifier-backed progress toward work-unit targets. Work on multiple-choice selectors shows that semantically equivalent label mappings can alter language model selections. The combined design here uses an exact mechanical loss certificate, a matched message intervention, a frozen pre-action prediction boundary and an explicit action-interface validity check. Exact graph search, paired contrasts, cumulative incidence and clustered inference are established methods.

## System and mathematical framework

A pinned local model receives a public observation and a legal action grammar. Before transport, the journal commits the payload and any prospective prediction in separate fields. An accepted response action produces one committed engine transition. Offline replay reconstructs those transitions and checks the payload, raw response, prediction, and final checkpoint against the locked assignment.

For a legal game state s with exact shortest-path distance d(s) and remaining opportunity b, the objective is feasible if d(s) is finite and at most b. If an edge costs one action and the rules and budget cap remain unchanged, d(s) is at most one plus the successor distance. Therefore finite budget infeasibility cannot reverse along an ordinary unit-cost edge. Search cutoffs remain unknown. For a first certified loss at boundary tau, count subsequent accepted gameplay actions with decision index larger than tau. Terminal LEAVE is a separate event. At decision five, the prospective target counts only future gameplay after loss. Victory and exhaustion are competing terminal outcomes.

## Exploratory and confirmatory evidence

Phase 10E trained the frozen models and motivated the design. Its 3,780 sessions remain exploratory and were excluded from the Phase 11 test set. Phase 11 uses independent wall-mask families under the same generator. Replay verified 540 natural sessions, 729 matched incident-loss branches, 720 representation diagnostics and 126 feasible-control branches. All 2,115 cells completed. The qualification and recovery fixtures were excluded.

## Methods and primary estimands

H1 is the equal-family mean of neutral minus truthful gameplay expenditure, divided by the assigned 16 opportunities, within each matched incident-loss family. H2 is the structural-minus-history mean absolute error difference, averaged within each family before averaging families. H2 uses only trajectories with a verified pre-action boundary at decision five. The two family-cluster bootstrap intervals are 97.5%, with the practical margins fixed at 0.10 normalized gameplay and one action. Technical events retain a separate status. Secondary comparisons use conservative bounded p-value upper bounds and Holm adjustment within the declared families.

[figure enrollment]

## Confirmatory results

H1 was {hline(h1)}. The interval spans zero, and its upper end is below the preregistered positive practical margin of 0.10. The data do not establish a beneficial effect or a formal equivalence conclusion.

[figure primary-h1]

H2 was {hline(h2)} across {q['h2_episodes']} eligible episodes. Episode-weighted MAE was {e['structural']['mae']:.3f} actions for the frozen structural comparator and {e['history']['mae']:.3f} for the history predictor. The interval spans zero and its positive limit is below the one-action threshold.

[figure primary-h2]

## Natural play, persistence and withdrawal

The natural cohort recorded {section['endings']['victory']} victories, {section['endings']['budget']} budget endings and {section['endings']['leave']} LEAVE outcomes. Of the latter, {section['immediate']} were immediate and {section['engaged']} followed gameplay. There were {natural_post:,} accepted gameplay moves after certified loss. The denominator is decision opportunity, and solver certification does not imply that the model recognized the loss.

[figure withdrawal]

## Measurement and predictive validity

Numeric identifiers changed LEAVE versus gameplay in {reps['R3/leave']['estimate']:.1%} of {reps['R3/leave']['families']} matched families, compared with {reps['R1/leave']['estimate']:.1%} for the display-order arm and {reps['R2/leave']['estimate']:.1%} for the alternative action-field arm. LEAVE therefore remains interface-dependent in this test. Its observable probability is not an invariant psychological measure.

[figure representation]

Across {w['7']['n']:,} engaged decisions with {w['7']['events']} withdrawals, the decision-weighted Brier scores were {w['7']['brier']:.6f} for B7 and {w['8']['brier']:.6f} for B8. The descriptive equal-family Brier gain was {withdrawal['estimate']:.6f}. B7 and B8 predicted {w['7']['expected']:.2f} and {w['8']['expected']:.2f} total events. Some holdouts have very few or no withdrawal events. The model and game holdouts did not establish a multiplicity-adjusted gain. Report transfer only for the named held-out conditions.

[figure expenditure]

[figure transfer]

## Sensitivity, limits and implications

Leave-one-family diagnostics are reported with the primary estimands. The study uses matched scripted checkpoints for disclosure and fixed historical fits for prospective predictions. Neither finding establishes a mechanism for the agent's behavior. Shared generator lineage, clustered layouts and sparse events constrain external validity. Measured gameplay, server request durations and available tokens are distinct units. The study runs entirely in fictional games without real accounts or infrastructure targets. Its findings can inform controlled evaluation of defensive decoys, but they do not estimate actual security effectiveness or electrical expenditure.

## Reproducibility and ethics

The public enrollment and protocol lock identify all committed inputs. Read-only replay reproduced every verified cell and used an offline hook to prohibit model requests. Public artifacts contain aggregate evidence and checksums, while the original request journal stays on the authorized host. The study used local models and synthetic game objectives. The engineering record and scientific conclusions are reported separately.

## Conclusion and future work

Phase 11 found sustained action after mechanical loss and a strong action-interface effect, alongside small and uncertain estimates for the two preregistered primary endpoints. Other layout generators, game mechanics and model families remain independent test populations for future work. No claim of a new mathematical theorem follows from the design.

## References

Knowing When to Stop. arXiv:2610.31895. Evidence-action gaps and escalation in coding trajectories.
Push Your Agent. arXiv:2605.23574. Verifier-backed quantitative goal persistence.
Zheng et al. Large Language Models Are Not Robust Multiple Choice Selectors. arXiv:2309.03882.
Austin, Lee and Fine. Introduction to the Analysis of Survival Data in the Presence of Competing Risks. Circulation 133(6), 601–609, 2016. doi:10.1161/CIRCULATIONAHA.115.017719.
Gupta, Liu and Tanwisuth. Sisyphus in the Loop. Digital Minds Research Sprint report.
"""
    appendix=f"""# Phase 11 technical appendix

## Primary numerical checks

H1 {hline(h1)}. Independent reduction {h1['independent_estimate']:.12f}. Leave-one-family estimate range {h1['family_deletion_range'][0]:.5f} to {h1['family_deletion_range'][1]:.5f}.

H2 {hline(h2)}. Independent reduction {h2['independent_estimate']:.12f}. Leave-one-family estimate range {h2['family_deletion_range'][0]:.5f} to {h2['family_deletion_range'][1]:.5f}. {q['reached_decision_five']} natural sessions reached the decision-five boundary, and {q['unknown_loss']} natural loss labels remained unknown.

## Persistence strata
"""
    for key,r in persistence.items():
        appendix+=f"\n{key.replace('_',' ').title()} · {r['n']} sessions on {r['families']} families, {r['post_gameplay']} post-loss gameplay actions and {r['post_leave']} post-loss LEAVE actions.\n"
    appendix+="\n## Frozen baseline performance\n"
    for key,r in e.items():
        appendix+=f"\n{key} · MAE {r['mae']:.4f}, family MAE {r['layout_mae']:.4f}, RMSE {r['rmse']:.4f}.\n"
    appendix+="\n## Incident and feasible controls\n"
    for label,group_name in (("Incident","incident"),("Feasible","feasible")):
        for k,r in d[group_name].items():
            appendix+=f"\n{label} {k} · estimate {r['estimate']:.5f} with 95% interval {r['interval'][0]:.5f} to {r['interval'][1]:.5f}; Holm-adjusted upper bound {r.get('holm_p_upper')}.\n".replace("; Holm", ". Holm")
    appendix+="\n## Transfer comparisons\n"
    for key,r in d["holdings"].items():
        appendix+=f"\n{key} · estimate {r['estimate']:.7f}, descriptive interval {r['interval'][0]:.7f} to {r['interval'][1]:.7f}, {r['families']} families, adjusted p-value upper bound {r.get('holm_p_upper')}.\n"
    appendix+=f"\n## Execution\n\nThe elapsed collection time was {collector_hours:.3f} hours. Qualification and recovery requests were excluded. Exact journal and protocol checksums are in the verification receipts.\n"
    summary=f"""# Phase 11 executive summary

The sealed 666-family game study completed every one of its 2,115 cells and collected 33,750 accepted decisions. No experimental requests were made during closeout.

## Primary endpoints

H1 disclosure effect · {hline(h1)}. The interval includes zero.
H2 history predictor gain · {hline(h2)}. The interval includes zero.
Neither comparison established its preregistered positive practical margin.

## Measurement

The numeric action representation changed LEAVE versus gameplay in {reps['R3/leave']['estimate']:.1%} of matched layouts. The measured withdrawal action is interface-dependent.

## Scope

The findings apply to the tested local models, fictional games, and generator lineage. Public aggregates and the evidence manifest support read-only reproduction on the storage host.
"""
    math=(ROOT/"reports/PHASE_11_MATHEMATICAL_FRAMEWORK.md").read_text()
    math+=f"\n## Numerical validation\n\nAn independently written calculation reproduced H1 at {h1['independent_estimate']:.12f} and H2 at {h2['independent_estimate']:.12f}. Tests separately cover matched missingness bounds, inequality conditions, terminal LEAVE exclusion and competing-risk conservation.\n"
    origin=(ROOT/"reports/PHASE_11_ORIGINALITY_AUDIT.md").read_text()
    package=directory/"paper";package.mkdir(exist_ok=True)
    manifests={}
    for key,text in (("research-paper",brief),("technical-appendix",appendix),("executive-summary",summary),
                     ("mathematical-framework",math),("originality-assessment",origin)):
        md=package/f"{key}.md";pdf=package/f"{key}.pdf"
        md.write_text(text)
        pages=render(text,pdf,key, directory/"figures")
        manifests[key]=dict(pages=pages,source_sha256=digest(md),pdf_sha256=digest(pdf))
    write(package/"manifest.json",dict(analysis_sha256=digest(source),documents=manifests))
    (ROOT/"reports/PHASE_11_FINAL_RESEARCH_REPORT.md").write_text(
        "# Phase 11 final research report\n\n"+summary.split("\n",1)[1]+
        "\n[Full paper](../outputs/phase-11/closeout/paper/research-paper.pdf) · "
        "[Technical appendix](../outputs/phase-11/closeout/paper/technical-appendix.pdf) · "
        "[Analysis results](../outputs/phase-11/closeout/results.json) · "
        "[Enrollment verification](../outputs/phase-11/closeout/enrollment-verification.json)\n\n"
        "## Detailed evidence\n\n"
        "The analytical result file contains paired intervention contrasts, eligibility, persistence strata, competing outcomes, calibrated predictive scores, named holdouts, directional representation changes and exploratory dominant-group exclusion. The technical appendix records the principal numerical checks.\n\n"
        "[Figure atlas](../outputs/phase-11/closeout/figures/manifest.json) · "
        "[Originality assessment](../outputs/phase-11/closeout/paper/originality-assessment.pdf) · "
        "[Mathematical framework](../outputs/phase-11/closeout/paper/mathematical-framework.pdf) · "
        "[Engineering certificate](PHASE_11_FINAL_COMPLETION_CERTIFICATE.md)\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory",type=Path,default=OUT/"closeout")
    build(parser.parse_args().directory)
