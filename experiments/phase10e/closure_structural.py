"""Source-identity, historical-correction and current independent-gate evidence."""
from collections import Counter
from pathlib import Path
import sys

from experiments.phase10e.closeout_verify import read,write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import ROOT as REPO,digest


FIELDS=("id","parent_gate","source_document","source_section","original_requirement","acceptance_criterion",
    "implementation_reference","test_reference","required_artifact","validation_result","status","remaining_limitation",
    "additional_inference_required","evidence_hash")


def structural():
    baseline=read(ROOT/"v1-archive/clauses.json")
    cross=read(ROOT/"requirements/source-crosswalk.json")
    rows=read(ROOT/"requirements/clauses.json")
    ids=[r["id"] for r in rows]
    if len(set(ids))!=len(rows) or ids!=[r["id"] for r in baseline] or set(ids)!=set(cross["index"]):
        raise ValueError("Original clause identity changed")
    fields={}
    for name in FIELDS:
        if not all(name in row for row in rows):
            raise ValueError(f"Missing ledger field {name}")
        if name in ("id","parent_gate","source_document","source_section","original_requirement"):
            if any(a[name]!=b[name] for a,b in zip(rows,baseline)):
                raise ValueError("Original ledger identity mismatch")
        fields[name]=dict(rows=len(rows),original_ids=len(ids),nullable=name in
            ("implementation_reference","test_reference","required_artifact","remaining_limitation","evidence_hash"))
    files={}
    for r in rows:
        path=REPO/r["original_requirement"]
        if r["source_section"]==1 and path.is_file():
            files[r["id"]]=dict(path=str(path.relative_to(REPO)),bytes=path.stat().st_size,sha256=digest(path))
    changes=read(ROOT/"history/crosswalk.json")
    corrections={}
    for i,c in enumerate(changes["corrections"]):
        path=REPO/c["source"]
        if not c["correction"] or not path.is_file():
            raise ValueError("Uncorroborated historical record")
        corrections[str(i)]=dict(c,sha256=digest(path))
    sources={r["id"]:r["parent_gate"] for r in baseline if r["source_section"]==0}
    if any(source!=f"S00-{int(gate[1:]):03d}" for source,gate in sources.items()):
        raise ValueError("Original gate crosswalk changed")
    write(ROOT/"convergence/structural.json",dict(fields=fields,files=files,corrections=corrections,
        original_sha256=digest(ROOT/"v1-archive/clauses.json"),source_sha256=cross["source_sha256"],
        coverage=len(ids),unique_ids=len(set(ids)),derived_gate_entries=sources))


def gate_snapshot(source):
    """Exclude G35's changing ledger and G36's post-publication receipt by construction."""
    entries=read(source)["gates"]
    results={}
    for gate,row in entries.items():
        if gate in ("G35","G36"):
            continue
        path=ROOT.parent/row["artifact"]
        if not path.is_file():
            path=REPO/row["artifact"]
        if row["validator_sha256"]!=digest(REPO/"experiments/phase10e/final_gates.py") or row["artifact_sha256"]!=digest(path):
            raise ValueError("Gate dependencies changed: "+gate)
        if row.get("validation") and row["validation"]["passed"]!=row["passed"]:
            raise ValueError("Contradictory gate evidence")
        results[gate]=row
    write(ROOT/"convergence/independent-gates.json",dict(gates=results))


if __name__=="__main__":
    structural()
    if len(sys.argv)>1:
        gate_snapshot(Path(sys.argv[1]))
