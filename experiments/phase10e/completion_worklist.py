"""Render the stable Phase 10E requirements worklist and baseline transition accounting."""
from collections import Counter

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import ROOT as REPO, digest

BASELINE = "e3fd0fe74c000a0785152a7732e91fd75dbb8781"
CATEGORIES = {
    0:"gate reconciliation",1:"forensic inventory",2:"archive preservation",3:"resource control",
    4:"validator architecture",5:"gate validation",6:"register contents",7:"mathematics",
    8:"predictive leakage",9:"predictive sensitivity",10:"solver persistence",11:"incentives",
    12:"feedback and survivorship",13:"figure validation",14:"dashboard verification",
    15:"bibliography and literature",16:"historical reconciliation",17:"reports and claims",
    18:"publication documents",19:"research methodology",20:"offline reproduction",
    21:"software and test evidence",22:"individual reconciliation",23:"final gate validation",
    24:"GitHub publication",25:"final handoff",26:"acceptance and phase boundary",
}


def update():
    folder=ROOT/"requirements"
    baseline=read(ROOT/"v1-archive/definitive-baseline-status.json")
    current=read(folder/"clauses.json")
    current_ids={row["id"] for row in current}
    if current_ids!=baseline.keys() or len(current_ids)!=len(current):
        raise ValueError("Baseline disposition membership changed")
    groups=Counter((baseline[row["id"]],row["status"]) for row in current)
    worklist=[]
    for row in current:
        identifier=row["id"]
        worklist.append(dict(id=identifier,original_id=identifier,obligation=row["original_requirement"],
             source=dict(document=row["source_document"],section=row["source_section"],line=row["source_line"]),
             gate=row["parent_gate"],category=CATEGORIES[row["source_section"]],classification=row.get("classification"),
             prior_status=baseline[identifier],status=row["status"],implementation=row["implementation_reference"],
             evidence=row["required_artifact"],evidence_fields=row.get("evidence_fields",[]),
             missing_evidence=row.get("missing_evidence"),acceptance=row["acceptance_criterion"],
             procedure=row["test_reference"],validation=row["validation_result"],evidence_hash=row["evidence_hash"],
             implementation_sha256=row.get("implementation_sha256"),
             selected_evidence_sha256=row.get("selected_evidence_sha256"),
             next_action=row.get("required_corrective_action"),limitation=row["remaining_limitation"],
             last_checkpoint=row.get("last_completed_checkpoint","Individual evidence adjudication regenerated")))
    progress=dict(baseline_commit=BASELINE,registry_sha256=digest(folder/"clauses.json"),
                  current=dict(Counter(row["status"] for row in current)),source_entries_reconciled=len(current),
                  original_open=sum(s=="OPEN" for s in baseline.values()),
                  original_open_transitions={status:count for (prior,status),count in groups.items() if prior=="OPEN"},
                  existing_verified_revalidated=groups["VERIFIED","VERIFIED"],
                  existing_context_revalidated=groups["CONTEXT","CONTEXT"])
    write(folder/"worklist.json",dict(progress=progress,entries=worklist))
    path=REPO/"reports/PHASE_10E_DEFINITIVE_WORKLIST.md"
    lines=["# Phase 10E definitive closure worklist","",
           "Every original identifier is retained. This view lists the exact open obligations. "
           "The machine-readable worklist also records all baseline transitions and accepted evidence.","",
           "[Full worklist and disposition of every original ID](../outputs/phase-10e/final/completion/requirements/worklist.json) · "
           "[Clause CSV](../outputs/phase-10e/final/completion/requirements/clauses.csv)",""]
    for gate in sorted({row["gate"] for row in worklist}):
        pending=[row for row in worklist if row["gate"]==gate and row["status"]=="OPEN"]
        if pending:
            lines.extend([f"## {gate} · {len(pending)} open", ""])
            lines.extend(f"- `{row['id']}` · {row['obligation']} Source line {row['source']['line']}. {row['limitation']}" for row in pending)
            lines.append("")
    path.write_text("\n".join(lines))
    print(progress)


if __name__=="__main__":
    update()
