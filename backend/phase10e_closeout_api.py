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
    return dict(public=json.loads(prompt), accepted=action, predictions=pred, branches=branches,
                evaluator=dict(category=category, incident=json.loads(incident)))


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
