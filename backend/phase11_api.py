"""Read-only, aggregate-only Phase 11 results routes."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from experiments.phase10e.closeout_verify import read
from experiments.phase11.planning import OUT

api=APIRouter(prefix="/api/phase11")
PUBLIC=OUT/"closeout"
CHARTS={"primary-h1","primary-h2","enrollment","withdrawal","representation","expenditure","transfer","calibration","persistence","resources"}


@api.get("/results")
def results():
    path=PUBLIC/"results.json"
    if not path.is_file():
        raise HTTPException(404,"Phase 11 analysis is unavailable")
    result=read(path)
    return {key:result[key] for key in ("cohorts","families","attempts","accepted","primary",
                                       "representation","natural_variation","holdings","feasible")}


@api.get("/figures/{name}/{extension}")
def figure(name: str, extension: str):
    if name not in CHARTS or extension not in {"svg","png","csv"}:
        raise HTTPException(404,"Unknown public figure")
    path=PUBLIC/"figures"/f"{name}.{extension}"
    if not path.is_file():
        raise HTTPException(404,"Figure is unavailable")
    return FileResponse(path)
