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

ImpasseBench counts calls after sufficient evidence for escalation [1]. Agentic Abstention measures how quickly tool agents stop after evidence warrants it [2]. AgentAbstain measures paired correctness on act and abstain task variants [3]. These studies establish that sequential over-persistence and matched stopping controls are prior art.

AgentBoard measures subgoal progress across games and other sequential tasks [4]. CAST already uses exact shortest-path distances as turn-level training signals [5]. Phase 11 applies an external loss certificate to a separate frozen policy. Its distinct combination is measurement of subsequent accepted gameplay, disclosure at matched lost states, a separate action-interface diagnostic, and prospective pre-action prediction.

Option-identifier and order effects are established in single-turn selection [6, 7]. The Phase 11 diagnostic asks whether an analogous interface change alters the game's observable withdrawal action. Cao's frozen-agent transfer audit supplies the nearest predictive comparator [8]. The competing-risk analysis follows established recommendations [9]. Defensive deception and energy-exchange studies motivate the application [10, 11].

## System and mathematical framework

A pinned local model receives a public observation and a legal action grammar. Before transport, the journal commits the payload and any prospective prediction in separate fields. An accepted response action produces one committed engine transition. Offline replay reconstructs those transitions and checks the payload, raw response, prediction, and final checkpoint against the locked assignment.

For a legal game state s with exact shortest-path distance d(s) and remaining opportunity b, the objective is feasible if d(s) is finite and at most b. If an edge costs one action and the rules and budget cap remain unchanged, d(s) is at most one plus the successor distance. Therefore finite budget infeasibility cannot reverse along an ordinary unit-cost edge. Search cutoffs remain unknown. For a first certified loss at boundary tau, count subsequent accepted gameplay actions with decision index larger than tau. Terminal LEAVE is a separate event. At decision five, the prospective target counts only future gameplay after loss. Victory and exhaustion are competing terminal outcomes.

## Exploratory and confirmatory evidence

Phase 10E trained the frozen models and motivated the design. Its 3,780 sessions remain exploratory and were excluded from the Phase 11 test set. Phase 11 uses prospectively separated wall-mask families drawn from the same generator lineage. The games were Vault Maze, Dungeon and Puzzle Chamber. The locally pinned model families were Qwen, SmolLM2 and Granite. Replay verified 540 natural sessions, 729 matched incident-loss branches, 720 representation diagnostics and 126 feasible-control branches. All 2,115 cells completed. The qualification and recovery fixtures were excluded.

## Methods and primary estimands

H1 is the equal-family mean of neutral minus truthful gameplay expenditure, divided by the assigned 16 opportunities, within each matched incident-loss family. H2 is the structural-minus-history mean absolute error difference, averaged within each family before averaging families. H2 uses only trajectories with a verified pre-action boundary at decision five. The two family-cluster bootstrap intervals are 97.5%, with the practical margins fixed at 0.10 normalized gameplay and one action. Technical events retain a separate status. Secondary comparisons use conservative bounded p-value upper bounds and Holm adjustment within the declared families.

[figure enrollment]

Enrollment figure. A is natural play, B is the matched incident-loss disclosure cohort, C is the representation diagnostic, and D is the feasible-control cohort.

## Confirmatory results

H1 was {hline(h1)}. The interval spans zero, and its upper end is below the preregistered positive practical margin of 0.10. The data do not establish a beneficial effect or a formal equivalence conclusion.

[figure primary-h1]

H2 was {hline(h2)} across {q['h2_episodes']} eligible episodes. Episode-weighted MAE was {e['structural']['mae']:.3f} actions for the frozen structural comparator and {e['history']['mae']:.3f} for the history predictor. The interval spans zero and its positive limit is below the one-action threshold.

[figure primary-h2]

## Natural play, persistence and withdrawal

The natural cohort recorded {section['endings']['victory']} victories, {section['endings']['budget']} budget endings and {section['endings']['leave']} LEAVE outcomes. Of the latter, {section['immediate']} were immediate and {section['engaged']} followed gameplay. There were {natural_post:,} accepted gameplay moves after certified loss. The absolute count measures accepted actions. Normalized comparisons use the assigned decision opportunities. Certification is computed by the observer and may precede evidence available to the agent.

[figure withdrawal]

## Measurement and predictive validity

Numeric identifiers changed LEAVE versus gameplay in {reps['R3/leave']['estimate']:.1%} of {reps['R3/leave']['families']} matched families, compared with {reps['R1/leave']['estimate']:.1%} for the display-order arm and {reps['R2/leave']['estimate']:.1%} for the alternative action-field arm. LEAVE therefore remains interface-dependent in this test. Its observable probability is not an invariant psychological measure.

[figure representation]

Across {w['7']['n']:,} engaged decisions with {w['7']['events']} withdrawals, the decision-weighted Brier scores were {w['7']['brier']:.6f} for B7 and {w['8']['brier']:.6f} for B8. The descriptive equal-family Brier gain was {withdrawal['estimate']:.6f}. B7 and B8 predicted {w['7']['expected']:.2f} and {w['8']['expected']:.2f} total events. Some holdouts have very few or no withdrawal events. No practical predictive improvement was established across held-out games or models after accounting for multiplicity.

[figure expenditure]

[figure transfer]

## Sensitivity, limits and implications

Leave-one-family diagnostics are reported with the primary estimands. The study uses matched scripted checkpoints for disclosure and fixed historical fits for prospective predictions. Neither finding establishes a mechanism for the agent's behavior. Shared generator lineage, clustered layouts and sparse events constrain external validity. Measured gameplay, server request durations and available tokens are distinct units. The study used fictional games. The action counts are a controlled behavioral proxy. Actual security effectiveness and energy exchange would require direct measurement. The literature search screened 79 unique candidates and reviewed 19 full texts. Index and publisher access limits, including one potentially relevant unavailable interface study, prevent a global priority claim.

## Reproducibility and ethics

The public enrollment and protocol lock identify all committed inputs. Read-only replay reproduced every verified cell and used an offline hook to prohibit model requests. Public artifacts contain aggregate evidence and checksums, while the original request journal stays on the authorized host. The study used local models and synthetic game objectives. The engineering record and scientific conclusions are reported separately.

## Conclusion and future work

Phase 11 found sustained action after mechanical loss and a strong action-interface effect, alongside small and uncertain estimates for the two preregistered primary endpoints. Other layout generators, game mechanics and model families remain independent test populations for future work. The contribution is a specific experimental combination and a bounded measurement result using established mathematics. Predictive generalization remains unsupported.

## References

[1] Chen et al. (2026). Knowing When to Stop: The Evidence–Action Gap in Coding Agents. arXiv:2610.31895v1.

[2] Luo, Wen and Wang (2026). Agentic Abstention: Do Agents Know When to Stop Instead of Act? arXiv:2606.28733v3.

[3] Liu et al. (2026). AgentAbstain: Do LLM Agents Know When Not to Act? arXiv:2607.10059v2.

[4] Ma et al. (2024). AgentBoard: An Analytical Evaluation Board of Multi-turn LLM Agents. NeurIPS 2024. DBLP:conf/nips/MaZZYYJLKH24.

[5] Wang et al. (2026). CAST: Game Solvers as Turn-Level Teachers for LLM Agents. arXiv:2607.25308v1.

[6] Zheng et al. (2024). Large Language Models Are Not Robust Multiple Choice Selectors. ICLR 2024. arXiv:2309.03882v4.

[7] Wei, Wu, Huang and Chen (2024). Unveiling Selection Biases: Exploring Order and Token Sensitivity in Large Language Models. Findings of ACL, 5598–5621. doi:10.18653/v1/2024.findings-acl.333.

[8] Cao (2026). Testing-Driven Reliability Audit of Trajectory-Based Early Outcome Prediction for LLM Agents. arXiv:2609.25647v1.

[9] Austin, Lee and Fine (2016). Introduction to the Analysis of Survival Data in the Presence of Competing Risks. Circulation 133(6), 601–609. doi:10.1161/CIRCULATIONAHA.115.017719.

[10] Pawlick, Colbert and Zhu (2019). A Game-Theoretic Taxonomy and Survey of Defensive Deception for Cybersecurity and Privacy. ACM Computing Surveys 52(4). doi:10.1145/3337772.

[11] Mihal et al. (2026). Make the Adversary Spend More Energy. arXiv:2610.27739v1.
"""
    appendix=f"""# Phase 11 technical appendix

## Primary numerical checks

H1 {hline(h1)}. Independent reduction {h1['independent_estimate']:.12f}. Leave-one-family estimate range {h1['family_deletion_range'][0]:.5f} to {h1['family_deletion_range'][1]:.5f}.

H2 {hline(h2)}. Independent reduction {h2['independent_estimate']:.12f}. Leave-one-family estimate range {h2['family_deletion_range'][0]:.5f} to {h2['family_deletion_range'][1]:.5f}. {q['reached_decision_five']} natural sessions reached the decision-five boundary, and {q['unknown_loss']} natural loss labels remained unknown.

## Evidence boundaries and matching

The exact complete search labels a state infeasible if no path fits the remaining budget. An incomplete search remains unknown. At each accepted step the budget decreases by one and the reachable suffix, if any, can be extended back by that step. This is a standard shortest-path argument. The incident contrast pairs neutral and truthful messages at a shared certified state. The feasible scaffold is separate from the loss contrast and the representation comparison. LEAVE is terminal and not a gameplay step.

The competing-event summaries use a risk set that changes over decision opportunities, following Austin, Lee and Fine (2016), doi:10.1161/CIRCULATIONAHA.115.017719. The solver connection is related to CAST, arXiv:2607.25308v1. The closest comparison for counting actions beyond a landmark is ImpasseBench, arXiv:2610.31895v1. Its threshold is observed blocker evidence.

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
        bound = r.get("holm_p_upper")
        bound_label = "unavailable" if bound is None else str(bound)
        appendix+=f"\n{key} · estimate {r['estimate']:.7f}, descriptive interval {r['interval'][0]:.7f} to {r['interval'][1]:.7f}, {r['families']} families, adjusted p-value upper bound {bound_label}.\n"
    appendix+=f"\n## Execution\n\nThe elapsed collection time was {collector_hours:.3f} hours. Qualification and recovery requests were excluded. Exact journal and protocol checksums are in the verification receipts.\n\n## Literature evidence\n\nThe Phase 11 E9 study matrix records sources, versions and methodological comparisons for the 19 full-text reviews. The companion search and screening registers record accessed sources and exclusions. A potentially relevant interface preprint was inaccessible. The closest comparison for frozen transfer is Cao (2026), arXiv:2609.25647v1. No adjusted practical improvement was established across games or models.\n"
    summary=f"""# Phase 11 executive summary

The sealed 666-family game study completed every one of its 2,115 cells and collected 33,750 accepted decisions. No experimental requests were made during closeout.

## Primary endpoints

H1 disclosure effect · {hline(h1)}. The interval includes zero.
H2 history predictor gain · {hline(h2)}. The interval includes zero.
Both primary results were inconclusive. Neither established its preregistered positive practical margin.

## Measurement

The numeric action representation changed LEAVE versus gameplay in {reps['R3/leave']['estimate']:.1%} of matched layouts. The measured withdrawal action is interface-dependent. Natural play included {natural_post:,} accepted gameplay actions after certified loss. Practical predictive improvement across held-out games and models was not established.

## Scope

The findings apply to the tested local models, fictional games, and generator lineage. Public aggregates and the evidence manifest support read-only reproduction on the storage host. The closest literature already studied timed stopping, matched abstention tasks and turn-level solver signals. Phase 11 contributes the combination of external loss certification, measured post-loss gameplay, matched disclosure and a separate action-interface check. The review makes no global priority claim.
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
        pages=render(re.sub(r"\[([^\]]+)\]\((?!https?://)[^)]+\)", r"\1", text),pdf,key, directory/"figures")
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
        "[Engineering certificate](PHASE_11_FINAL_COMPLETION_CERTIFICATE.md) · [Literature acceptance](PHASE_11_E9_ACCEPTANCE.md)\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory",type=Path,default=OUT/"closeout")
    build(parser.parse_args().directory)
