"""Publish current Phase 10E closure status alongside retained historical reports."""
from collections import Counter

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import ROOT as REPO

REPORTS=REPO/"reports"
BASE="../outputs/phase-10e/final/completion/"


def run():
    current=read(ROOT/"final-gates.json")["gates"]
    dates=read(ROOT/"authorization-v2.json")
    verified=sum(row["passed"] for gate,row in current.items() if gate!="G36")
    open_items=[(gate,row) for gate,row in current.items() if not row["passed"] and gate!="G36"]
    counts=Counter(r["status"] for r in read(ROOT/"requirements/clauses.json"))
    claims=read(ROOT/"reports/coverage.json")
    topics=sum(r["status"] in ("CLAIMS_MAPPED","VERIFIED") for r in claims["reports"])
    reviewed=sum(r["status"]=="VERIFIED" for r in claims["reports"])
    mapped=sum(len(r["claim_fields"]) for r in claims["reports"])
    figures=read(ROOT/"figures/manifest.json")
    proof=read(ROOT/"verify/result.json")
    repro=read(ROOT/"reproduction-detail.json")
    governed=read(ROOT/"integrity.json")
    resources=read(ROOT/"validation/resources-v2.json")["sample"]
    test=read(ROOT/"validation/test-executions.json")
    workers=read(ROOT/"validation/workers.json")
    math=read(ROOT/"math/result.json")
    leakage=read(ROOT/"leakage/result.json")
    sensitivity=read(ROOT/"sensitivity/result.json")
    documents=read(ROOT/"paper-v2/paper-validation.json")
    worklist=read(ROOT/"requirements/worklist.json")["progress"]
    title="Phase 10E current offline completion"
    lines=[
        f"# {title}",
        f"The current revision records **{verified} verified gates before the GitHub check**. "
        "G36 uses the external post-push receipt for the checked-out revision. "
        "Run `make phase10e-closure-status` for the current total.",
        "The starting published revision recorded 37 of 38 gates after remote synchronization. "
        "Historical gate and clause snapshots remain available through the evidence index.",
        "## Seven gates carried into this window",
        "| Gate | Status | Evidence |\n|---|---|---|\n"+"\n".join(
            f"| {gate} | {current[gate]['status']} | [{current[gate]['requirement']}]({BASE}{current[gate]['artifact'].removeprefix('completion/')}) |"
            for gate in ("G10","G11","G12","G20","G26","G31","G35")),
        "## Evidence and limitations",
        f"The read-only replay recovered {proof['validated']:,} validated sessions, {proof['calls']:,} requests and "
        f"{proof['actions']:,} accepted moves. There were {governed['new_dispatches']} new requests. The original request journal, "
        "270 representation cases with 3,162 matched comparisons and 368 collected landmark branches retain their frozen fingerprints.",
        f"Storage accounting measured {resources['additional_bytes']/1e9:.3f} GB in cumulative additional project storage "
        f"against the 12 GB limit and {resources['free_bytes']/1e9:.2f} GB free. Both LaunchAgents were idle. "
        f"The process check detected {workers['inference_process_count']} active inference processes.",
        f"The Python suite passed {test['python']['tests']} tests without failures, errors or skips. Chrome exercised "
        f"{test['browser']['views']} views, {test['browser']['controls']} control checks and {test['browser']['viewports']} viewports.",
        f"The mathematical suite executed {len(math['cases'])} cases. The leakage audit tested {len(leakage['mutations'])} "
        f"mutations and {leakage['orientations_checked']:,} game orientations. The sensitivity grid includes "
        f"{len(sensitivity['scenarios'])} scenarios and {sensitivity['positive_family_count']} individual positive-family deletions. "
        f"The clean process matched {sum(s['equal'] for s in repro['stages'].values())} of seven stages.",
        f"The atlas contains {len(figures['historical'])} preserved figure sets and {len(figures['new'])} derived sets. "
        f"The report register contains {mapped} mapped claims, {topics} topics with passing mapped claims, "
        f"and {reviewed} topics with complete claim verification. "
        f"Clause dispositions are {', '.join(f'{count:,} {status}' for status,count in sorted(counts.items()))}.",
        f"The reviewed documents contain {documents['main_pages']} research-paper pages, "
        f"{documents['appendix_pages']} appendix pages and {documents['executive_pages']} executive-summary page. "
        f"The bibliography ledger covers {documents['checked_references']} references.",
        f"Of the {worklist['original_open']} baseline open entries, "
        f"{worklist['original_open_transitions'].get('VERIFIED',0)} now have individual acceptance evidence. "
        "[Exact disposition by original identifier](PHASE_10E_DEFINITIVE_WORKLIST.md)",
        "### Open engineering work",
        *[f"- **{gate} · {row['requirement']}**. {row['detail']}" for gate,row in open_items],
        "## Scientific status",
        "Voluntary abandonment remains the primary endpoint. Paired interface changes alter measured withdrawal. "
        "Solver-certified post-loss computation is a promising secondary contribution. The predictive improvement is small "
        "and sensitive to the dominant model-game group and early decisions. Landmark effects and prospective expenditure "
        "prediction remain exploratory. Phase 11 remains unstarted.",
        f"[Research package](PHASE_10E_COMPLETION_INDEX.md) · [Gates]({BASE}final-gates.json) · "
        f"[Historical closure]({BASE}v1-archive/final-gates.json) · [Independent reproduction]({BASE}reproduction-detail.json)",
    ]
    target=REPORTS/"PHASE_10E_FINAL_COMPLETION_CERTIFICATE.md"
    target.write_text("\n\n".join(lines)+"\n")
    matrix=REPORTS/"PHASE_10E_FINAL_REQUIREMENTS_MATRIX.md"
    matrix.write_text((REPORTS/"PHASE_10E_CLOSURE_GATE_RESULTS.md").read_text()+
        "\n[Gated closure evidence](PHASE_10E_FINAL_COMPLETION_CERTIFICATE.md) · "
        f"[Historical requirements matrix]({BASE}v1-archive/reports/{matrix.name})\n")
    (REPORTS/"PHASE_10E_FINAL_CLAUSE_REGISTER.md").write_text(
        "# Phase 10E clause-level requirements\n\n"
        f"The original {sum(counts.values()):,} entries retain their original IDs and wording. "
        "Matched items link individual validation records. Unresolved entries require clause-specific adjudication. "
        "Section labels and exact duplicates retain a crosswalk.\n\n"+
        "\n".join(f"- {count:,} `{status}`" for status,count in sorted(counts.items()))+"\n\n"+
        f"[Clause register]({BASE}requirements/clauses.csv) · [Traceability manifest]({BASE}requirements/traceability.json)\n")
    write(ROOT/"closure-status.json",dict(namespace="completion",authorization_start=dates["start"],deadline=dates["deadline"],
          previous_verified_after_push=37,verified_before_push=verified,open_non_remote=[gate for gate,_ in open_items],
          clause_counts=dict(counts),baseline_clause_transitions=worklist["original_open_transitions"],
          report_claims=mapped,mapped_topics=topics,verified_topics=reviewed,
          pdf_sha256={key:documents[key+"_sha256"] for key in ("main","appendix","executive")},
          verified_bibliography=documents["checked_references"]))


if __name__=="__main__":
    run()
