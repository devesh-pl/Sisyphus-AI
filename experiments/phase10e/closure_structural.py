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


def published_obligations():
    """Select a concrete tracked artifact for each applicable handoff item."""
    completion="outputs/phase-10e/final/completion/"
    report="reports/"
    def published(name):
        return completion+name
    def pdf(name):
        return published(f"paper-v3/Sisyphus-AI-Phase-10E-{name}.pdf")
    shared={
        76:pdf("Research-Paper"),77:pdf("Technical-Appendix"),78:pdf("Executive-Summary"),
        79:published("paper-v3/paper-source/article.md"),80:report+"PHASE_10E_FINAL_REQUIREMENTS_MATRIX.md",
        81:published("requirements/clauses.csv"),82:published("final-gates.json"),83:published("math/result.json"),
        84:published("leakage/result.json"),85:published("convergence/historical-comparison.csv"),
        86:published("persistence/result.json"),87:published("feedback/result.json"),
        88:published("literature/review.json"),89:report+"PHASE_10E_ORIGINALITY_AUDIT.md",
        90:published("figures/manifest.json"),91:published("dashboard/screenshots/overview.png"),
        92:report+"PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md",93:report+"PHASE_10E_FINAL_COMPLETION_CERTIFICATE.md",
    }
    package={
        23:"experiments/phase10e/convergence_fit.py",24:"experiments/phase10e/completion_gates.py",
        25:"tests/test_phase10e_convergence.py",26:shared[83],27:published("convergence/scenario-results.json"),
        28:shared[85],29:"frontend/src/CompletionResearch.tsx",30:shared[90],31:published("prediction/principal.json").replace("/prediction/","/convergence/prediction/"),
        32:published("literature/bibliographic-verification.json"),33:shared[92],34:shared[79],35:shared[76],
        36:shared[77],37:published("reproduction-detail.json"),38:"README.md",39:shared[82],
    }
    return {f"S{section}-{i:03d}":path for section,group in ((24,package),(25,shared)) for i,path in group.items()}


def shared_publication():
    """Bind artifact handoff references to blobs in a verified publication."""
    import hashlib
    import subprocess
    from experiments.phase10e.final_gates import synchronization
    if not synchronization():
        raise ValueError("Independent remote receipt required")
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip()
    artifacts={}
    for key,path in published_obligations().items():
        result=subprocess.run(["git","show",f"{revision}:{path}"],cwd=REPO,capture_output=True)
        if result.returncode==0 and result.stdout and result.stdout==(REPO/path).read_bytes():
            artifacts[key]=dict(path=path,bytes=len(result.stdout),sha256=hashlib.sha256(result.stdout).hexdigest())
    write(ROOT/"requirements/shared-evidence.json",dict(revision=revision,artifacts=artifacts))
