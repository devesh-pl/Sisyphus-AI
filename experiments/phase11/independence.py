"""Audit draft layouts against recoverable archived boards and symmetry aliases."""
from pathlib import Path
from collections import Counter

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.planning import OUT, ROOT
from research.pilot_geometry import topology


def board_signatures(board):
    """Compare wall geometry with and without empty exterior padding."""
    cells = [(x,y) for y,row in enumerate(board) for x,v in enumerate(row) if v!="#"]
    if not cells:
        return set()
    x,y=zip(*cells)
    cropped=[r[min(x):max(x)+1] for r in board[min(y):max(y)+1]]
    return {topology(board),topology(cropped)}


def boards(value):
    """Extract known serialized layout and rendered-board fields only."""
    if isinstance(value,dict):
        for key,item in value.items():
            if (key in ("rows","start","board") and isinstance(item,list) and len(item)>=3
                and all(isinstance(s,str) and len(s)==len(item[0]) for s in item)
                and any("#" in s for s in item)):
                yield item
            elif isinstance(item,(dict,list)):
                yield from boards(item)
    elif isinstance(value,list):
        for v in value:
            yield from boards(v)


def run():
    path=OUT/"planning/draft-layouts.json"
    draft=read(path)
    outputs=ROOT/"outputs"
    candidates={outputs/k for k in draft["archive_hashes"]}
    for pattern in ("phase-03/transformations.json","phase-07/demonstrations/*/manifest.json",
                    "phase-08/dungeon-smoke/*/manifest.json","phase-09/certificates/*.json",
                    "phase-10b/layouts/certificates.json","phase-10c/manifests/protocol.json",
                    "phase-10d/manifests/protocol.json","phase-10e/manifests/superseded-v1/full_enrollment.json"):
        candidates.update(outputs.glob(pattern))
    old={}
    inputs={}
    for file in sorted(candidates):
        name=str(file.relative_to(outputs))
        sig={signature for board in boards(read(file)) for signature in board_signatures(board)}
        inputs[name]=dict(sha256=digest(file),signatures=len(sig))
        for key in sig:
            old.setdefault(key,name)
    current={}
    collisions=[]
    for row in draft["layouts"]:
        family=row["layout_family_id"]
        keys=board_signatures(row["rows"])
        aliases=sorted({old[k] for k in keys if k in old}|{current[k] for k in keys if k in current})
        if aliases:
            collisions.append(dict(family=family,cohort=row["cohort"],aliases=aliases))
        for key in keys:
            current.setdefault(key,family)
    output=dict(draft_sha256=digest(path), archive_sources=inputs, archive_signatures=len(old),
                draft_signatures=len(current), collisions=collisions, collision_cohorts=Counter(c["cohort"] for c in collisions),
                scope="Recoverable board fields in listed archives; shared generator lineage; conservative wall-mask grouping")
    write(OUT/"planning/independence-audit.json",output)
    print(len(inputs),len(old),len(collisions),output["collision_cohorts"])


if __name__=="__main__":
    run()
