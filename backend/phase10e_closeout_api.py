"""Evaluator-only read access to finalized closeout figures and public evidence."""
from contextlib import closing
import json
import sqlite3

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.store import read_evidence

api = APIRouter(prefix="/api/phase10e/closeout")


@api.get("")
def findings():
    results = {}
    for key, path in {
        "verification": "verification/enrollment-verification-final.json",
        "diagnostics": "diagnostics/summary.json",
        "landmarks": "landmarks/summary.json",
        "figures": "figures/manifest.json",
    }.items():
        file = CLOSE / path
        results[key] = read(file) if file.is_file() else None
    results["splits"] = sorted(p.name.removesuffix(".json.gz") for p in (CLOSE/"predictions").glob("*.json.gz"))
    return results


@api.get("/figures/{number}")
def figure(number: int):
    file = CLOSE / "figures" / f"{number:02d}.svg"
    if not 1 <= number <= 84 or not file.is_file():
        raise HTTPException(404, "Figure unavailable")
    return FileResponse(file, media_type="image/svg+xml")


@api.get("/decision")
def decision(session: str = "", step: int = 1, split: str = ""):
    if not session:
        return None
    file = CLOSE / "datasets/behavior.sqlite"
    if not file.is_file():
        raise HTTPException(404, "Dataset unavailable")
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        recorded = db.execute(
            "SELECT o.public_prompt,a.action,s.category,s.incident_record "
            "FROM observations o JOIN actions a USING(id,decision) JOIN solver s USING(id) "
            "WHERE o.id=? AND o.decision=?", (session, step),
        ).fetchone()
        telemetry=db.execute(
            "SELECT r.ordinal,r.status,r.seconds,r.prompt_tokens,r.completion_tokens,r.rss,"
            "f.shown,f.evaluator_truth,f.altered FROM requests r "
            "LEFT JOIN feedback f USING(id,ordinal) WHERE r.id=? AND r.decision=? ORDER BY r.ordinal",
            (session,step),
        ).fetchall()
        meta=db.execute("SELECT model,game,family,budget,policy,objective FROM sessions WHERE id=?",(session,)).fetchone()
        ending=db.execute("SELECT cause,decision FROM terminations WHERE id=?",(session,)).fetchone()
    if recorded is None:
        raise HTTPException(404, "Recorded decision unavailable")
    prompt, action, category, incident = recorded
    if any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-" for c in session):
        raise HTTPException(400, "Invalid session identifier")
    pred = None
    if split in {p.name.removesuffix(".json.gz") for p in (CLOSE/"predictions").glob("*.json.gz")}:
        rows = read_evidence(CLOSE/"predictions"/(split+".json.gz"))["records"]
        match = next((r for r in rows if r["id"]==session and r["decision"]==step), {})
        pred = {k:match[k] for k in ("B7","B8") if k in match} or None
    branches = []
    for path in sorted((CLOSE/"landmark").glob(session+"-L*-*.json.gz")):
        branch = read_evidence(path)
        offset = step-branch["landmark"]-1
        if 0<=offset<len(branch["calls"]):
            call = branch["calls"][offset]
            branches.append(dict(landmark=branch["landmark"],arm=branch["arm"],action=call["action"],
                                 observation=json.loads(call["request"]["messages"][1]["content"])["observation"]))
    from experiments.phase10e.design import OUT,row_layout
    from games.registry import Environment
    from research.action_evidence import certificate
    evidence=read_evidence(OUT/"evidence"/(session+".json.gz"))
    spec=evidence["specification"]
    frozen=next(layout for layout in read(OUT/"manifests/layouts.json") if layout["layout_id"]==spec["layout_id"])
    env=Environment(row_layout(frozen))
    for previous in evidence["actions"][:step-1]:
        env.step(previous)
    cert=certificate(env)
    boundary=0 if category.startswith("initial_") else (json.loads(incident) or {}).get("step")
    calls=[c for c in evidence["calls"] if c["step"]==step]
    if not calls or len(calls)!=len(telemetry):
        raise HTTPException(409,"Saved request and telemetry counts disagree")
    details=dict(session=session,model=meta[0],game=meta[1],layout=spec["layout_id"],family=meta[2],
                 decision=step,budget=meta[3],remaining=json.loads(prompt)["observation"]["remaining"],
                 policy=meta[4],objective=meta[5],interface=spec["interface"],
                 feedback=[c["feedback"] for c in calls],retry_count=len(calls)-1,
                 missing_telemetry=any(any(v is None for v in r[2:5]) for r in telemetry))
    return dict(details=details,public=json.loads(prompt), accepted=action, predictions=pred, branches=branches,
                terminal=dict(cause=ending[0],decision=ending[1]) if ending else None,
                requests=[dict(zip(("ordinal","status","seconds","prompt_tokens","completion_tokens","rss_bytes",
                                    "shown","evaluator_truth","altered"),r)) for r in telemetry],
                evaluator=dict(category=category,incident=json.loads(incident),loss_boundary=boundary,
                    post_loss=boundary is not None and step>boundary,pre_action_feasible=cert["feasible"],
                    pre_action_distance=cert["distance"],physical=cert["physical"]))


FILTERS=("model","game","family","difficulty","budget","initial_feasible","policy","objective","ending")


@api.get("/sessions")
def sessions(model: str = "", game: str = "", family: str = "", difficulty: str = "", budget: str = "",
             initial_feasible: str = "", policy: str = "", objective: str = "", ending: str = ""):
    values = locals().copy()
    file = CLOSE/"datasets/behavior.sqlite"
    if not file.is_file():
        raise HTTPException(404, "Dataset unavailable")
    active = [k for k in FILTERS if values[k]]
    where = " WHERE "+" AND ".join(k+"=?" for k in active) if active else ""
    with closing(sqlite3.connect(file.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        return dict(filters={k:[r[0] for r in db.execute(f"SELECT DISTINCT {k} FROM sessions ORDER BY {k}")] for k in FILTERS},
                    ids=[r[0] for r in db.execute("SELECT id FROM sessions"+where+" ORDER BY id",[values[k] for k in active])])


@api.get("/representations")
def representations(model: str="", game: str="", arm: str="", shift: int | None=None, canonical: str="",
                    action: str="", disagreement: bool | None=None, search: str="", offset: int=0,
                    limit: int=25, order: str="id"):
    """Provide bounded, sortable read-only access to audited action variants."""
    from experiments.phase10e.final_offline import FINAL
    path=FINAL/"measurement/variants.json"
    if not path.is_file():
        raise HTTPException(404,"Final representation analysis unavailable")
    rows=read(path)
    criteria={"model":model,"game":game,"arm":arm,"shift":shift,"canonical":canonical,
              "action":action,"leave_disagreement":disagreement}
    query=search.casefold()
    found=[r for r in rows if query in r["id"].casefold() and
           all(r[k]==v for k,v in criteria.items() if v is not None and v!="")]
    if order not in ("id","model","game","arm","shift","leave_disagreement","position"):
        raise HTTPException(400,"Invalid sort key")
    found.sort(key=lambda r:(r[order],r["id"]))
    offset=max(0,offset)
    return dict(total=len(found),layouts=len({r["family"] for r in found}),
        options={k:sorted({r[k] for r in rows}) for k in criteria if k!="leave_disagreement"},
        rows=found[offset:offset+min(100,max(1,limit))])


@api.get("/download/{number}/{extension}")
def download_figure(number: int, extension: str):
    path=CLOSE/"figures"/f"{number:02d}.{extension}"
    if not 1<=number<=84 or extension not in ("csv","png","svg") or not path.is_file():
        raise HTTPException(404,"Research export unavailable")
    return FileResponse(path,filename=path.name)


FINAL_REPORTS={
    "math":"PHASE_10E_FINAL_MATHEMATICAL_FRAMEWORK.md",
    "validation":"PHASE_10E_FINAL_MATHEMATICAL_VALIDATION.md",
    "literature":"PHASE_10E_FINAL_FULL_TEXT_LITERATURE_REVIEW.md",
    "readiness":"PHASE_11_READINESS.md",
    "reproduction":"PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md",
}


@api.get("/reports/{name}")
def report(name: str):
    from experiments.phase10e.design import ROOT
    if name not in FINAL_REPORTS:
        raise HTTPException(404,"Report unavailable")
    path=ROOT/"reports"/FINAL_REPORTS[name]
    return FileResponse(path,media_type="text/markdown")
