"""Evaluator-only view of immutable Phase 10D observations and analyses."""
import json

from fastapi import APIRouter, HTTPException

from experiments.phase10d import OUT
from experiments.pilot10 import read


def router():
    api=APIRouter(prefix="/api/phase10d")

    @api.get("")
    def summary():
        paths=dict(summary="analyses/summary.json",enrollment="manifests/enrollment.json",
                   audit="audit/phase10c.json",episodes="datasets/enrollment.json",
                   survival="analyses/survival.json",prediction="predictions/split-support.json",
                   diagnostics="analyses/interface.json",benchmark="resources/benchmark.json")
        return {k:read(OUT/v) if (OUT/v).is_file() else None for k,v in paths.items()}

    @api.get("/episode/{identifier}")
    def trace(identifier: str):
        if not identifier or not all(c.isascii() and (c.isalnum() or c=="-") for c in identifier):
            raise HTTPException(404)
        path=OUT/f"experiments/{identifier}.json"
        if not path.is_file():
            raise HTTPException(404)
        evidence=read(path)
        frames=[dict(step=c["step"],action=c["accepted"],raw=c["raw"],observed=json.loads(c["user"])["observation"])
                for c in evidence["calls"] if c["accepted"] is not None]
        q=OUT/f"feedback/{identifier}.json"
        values=read(q) if q.is_file() else []
        diagnosis=OUT/"analyses/diagnoses.json"
        solver=next((item for item in read(diagnosis) if item["id"]==identifier),None) if diagnosis.is_file() else None
        return dict(id=identifier,ending=evidence["ending"],frames=frames,feedback=values,evaluator_solver=solver)

    return api
