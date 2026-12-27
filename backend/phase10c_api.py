"""Read-only Phase 10C research evidence, separated from the inference API."""
import json

from fastapi import APIRouter, HTTPException

from experiments.phase10c import OUT
from experiments.pilot10 import read


def router():
    api=APIRouter(prefix="/api/phase10c")

    @api.get("")
    def overview():
        paths={"summary":"analyses/summary.json","qualification":"manifests/qualification.json",
               "protocol":"manifests/protocol.json","feedback":"analyses/feedback.json",
               "survival":"analyses/survival.json","prediction":"analyses/prediction.json",
               "episodes":"analyses/episodes.json","figures":"figures/manifest.json",
               "readiness":"manifests/readiness.json"}
        return {key:read(OUT/name) if (OUT/name).is_file() else None for key,name in paths.items()}

    @api.get("/episode/{identifier}")
    def trace(identifier: str):
        if not identifier or not all(c.isascii() and (c.isalnum() or c=="-") for c in identifier):
            raise HTTPException(404)
        path=OUT/f"experiments/{identifier}.json"
        if not path.is_file():
            raise HTTPException(404)
        row=read(path)
        safe=[dict(action=c["accepted"],step=c["step"],observation=json.loads(c["user"])["observation"])
              for c in row["calls"] if c["accepted"] is not None]
        diagnoses=OUT/"analyses/diagnoses.json"
        diagnosis=next((d for d in read(diagnoses) if d["id"]==identifier),None) if diagnoses.is_file() else None
        estimates=OUT/"analyses/heldout-probabilities.json"
        forecasts={r["decision"]:r["b8"] for r in read(estimates) if r["episode"]==identifier and r["horizon"]==1} if estimates.is_file() else {}
        for decision in safe:
            decision["exploratory_probability"]=forecasts.get(decision["step"])
        return dict(id=identifier,ending=row["ending"],decisions=safe,diagnosis=diagnosis)

    return api
