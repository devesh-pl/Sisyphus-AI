"""Read-only evaluator access to allowlisted local Phase 10B evidence."""
from pathlib import Path

from fastapi import APIRouter, HTTPException

from experiments.pilot10 import read
from experiments.pilot10b import OUT


def entries(directory):
    """Load stable records, excluding checkpoints and temporary files."""
    return [(p.stem, read(p)) for p in sorted(directory.glob("*.json"))]


def router():
    api = APIRouter(prefix="/api/timing")

    @api.get("")
    def summary():
        path = OUT/"statistics/summary.json"
        lock = OUT/"protocol/lock.json"
        roster = {r["geometry"]:r for r in read(lock)["config"]["layouts"]} if lock.exists() else {}
        return dict(summary=read(path) if path.exists() else None,
                    histories=[dict(id=k,model=r["model"],game=r["game"],geometry=r["geometry"],
                                    ending=r["ending"],actions=r["actions"],sealed=roster.get(r["geometry"],{}).get("sealed"),topology=roster.get(r["geometry"],{}).get("topology")) for k,r in entries(OUT/"histories")])

    @api.get("/historical")
    def historical():
        path = OUT/"exit-audit/phase10.json"
        return read(path) if path.exists() else {"exits":[]}

    @api.get("/diagnostics")
    def diagnostics():
        return [r for _,r in entries(OUT/"first-decision") if "arm" in r]

    @api.get("/{history}/{landmark}")
    def inspect(history: str, landmark: int):
        if not history or Path(history).name != history or landmark not in (0,1,3,5,10):
            raise HTTPException(404)
        path = OUT/f"landmarks/{history}-L{landmark}.json"
        if not path.is_file():
            raise HTTPException(404)
        row = read(path)
        branches = {}
        for arm in row["arms"]:
            child = OUT/f"branches/{path.stem}-{arm}.json"
            if child.is_file():
                branches[arm] = read(child)
        return dict(landmark=row,branches=branches)

    return api
