"""Check outcome-blind Phase 11 enrollment and derive deterministic worker order."""
from collections import Counter
from dataclasses import asdict
from pathlib import Path
import re
import subprocess

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.planning import MANDATORY_MODELS, OUT, ROOT
from experiments.phase11.runner import Cell, cell_id, start

TARGET={"A":540,"B":729,"C":720,"D":126}


def derive(draft):
    """Group by local model to avoid loading more than one model at a time."""
    if draft["counts"]!={"A":180,"B":243,"C":180,"D":63}:
        raise ValueError("Unexpected Phase 11 family plan")
    rows={r["layout_family_id"]:r for r in draft["layouts"]}
    if len(rows)!=666:
        raise ValueError("Incomplete or repeated layout family")
    shifts=Counter()
    schedule=[]
    for model in MANDATORY_MODELS:
        for key,row in sorted(rows.items(),key=lambda item:item[1]["seed"]):
            if model not in row["models"]:
                continue
            cohort=row["cohort"]
            horizon={"A":row["budget"],"B":16,"C":1,"D":16}[cohort]
            for arm in row["arms"]:
                shift=0
                if cohort=="C" and arm=="R1":
                    group=(model,row["game"])
                    base=Cell(cell_id(row,model,arm),model,cohort,arm,horizon)
                    env,_=start(base,row)
                    shift=shifts[group]%len(env.legal_actions())
                    shifts[group]+=1
                cell=Cell(cell_id(row,model,arm),model,cohort,arm,horizon,shift)
                start(cell,row)
                schedule.append(asdict(cell)|{"family":key})
    if len({c["id"] for c in schedule})!=len(schedule) or Counter(c["cohort"] for c in schedule)!=TARGET:
        raise ValueError("Enrollment counts or identities differ from the approved plan")
    return schedule


def draft_schedule():
    path=OUT/"planning/draft-layouts.json"
    schedule=derive(read(path))
    write(OUT/"planning/execution-order.json",dict(
        status="DRAFT_DO_NOT_ENROLL",layout_sha256=digest(path),cells=schedule))


def admission():
    """Verify frozen local bytes and a verified Git publication before collection."""
    lock=OUT/"manifests/protocol-lock.json"
    receipt=OUT/"runtime/publication-receipt.json"
    if not lock.is_file() or not receipt.is_file():
        raise ValueError("Confirmatory collection requires a published protocol lock and verification receipt")
    protocol=read(lock)
    proof=read(receipt)
    sha=proof["remote_sha"]
    if (protocol["status"]!="FROZEN_CONFIRMATORY" or proof["lock_sha256"]!=digest(lock)
        or re.fullmatch(r"[0-9a-f]{40}",sha) is None or proof["branch"]!="main"
        or proof["remote"]!="https://github.com/devesh-pl/Sisyphus-AI.git"):
        raise ValueError("Publication receipt does not bind the frozen protocol")
    hashes=protocol["sha256"]
    required={"outputs/phase-11/manifests/enrollment.json","outputs/phase-11/manifests/analysis-plan.json",
              "outputs/phase-11/manifests/frozen-predictors.json","outputs/phase-11/planning/draft-layouts.json",
              "experiments/phase11/runner.py","experiments/phase11/collection.py",
              "experiments/phase11/prospective.py","experiments/phase11/journal.py"}
    if not required<=hashes.keys():
        raise ValueError("Frozen protocol is missing mandatory files")
    dependencies=hashes | {str(lock.relative_to(ROOT)):digest(lock)}
    if proof["file_sha256"]!=dependencies:
        raise ValueError("Incomplete verified remote artifact hashes")
    import hashlib
    for name,want in dependencies.items():
        path=(ROOT/name).resolve()
        if (not path.is_relative_to(ROOT) or digest(path)!=want
            or hashlib.sha256(subprocess.check_output(["git","show",f"{sha}:{name}"],cwd=ROOT)).hexdigest()!=want):
            raise ValueError(f"Locked bytes changed: {name}")
    manifest=read(OUT/"manifests/enrollment.json")
    if manifest["cells"]!=derive(read(OUT/"planning/draft-layouts.json")):
        raise ValueError("Frozen enrollment is not the approved schedule")
    return protocol,manifest,sha


if __name__=="__main__":
    draft_schedule()
