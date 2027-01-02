"""Verify and derive Phase 11 outcomes without modifying the collection journal."""
from collections import Counter
from contextlib import closing
import json
import sqlite3

from experiments.pilot10 import apply_action
from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import canonical, digest
from experiments.phase11.estimands import prospective_expenditure
from experiments.phase11.planning import OUT
from experiments.phase11.prospective import evaluate
from experiments.phase11.runner import Cell, request, start
from research.action_evidence import certificate

DB=OUT/"runtime/collection.sqlite"


def replay(db,manifest,layouts,models,guard):
    rows={r["layout_family_id"]:r for r in layouts}
    ids={c["id"] for c in manifest["cells"]}
    sessions={r[0]:r[1:] for r in db.execute("SELECT id,next_step,boundary,terminal FROM session")}
    if (len(ids)!=len(manifest["cells"]) or ids!=sessions.keys() or
        not all(r[2] for r in sessions.values()) or db.execute("PRAGMA foreign_key_check").fetchone()):
        raise ValueError("Incomplete, duplicate, unexpected or orphaned enrollment")
    results=[]
    counts=Counter()
    attempt_total=0
    for cell_entry in manifest["cells"]:
        guard()
        spec=cell_entry.copy()
        family=spec.pop("family")
        row=rows[family]
        cell=Cell(**spec)
        env,history=start(cell,row)
        observations=[]
        actions=[]
        forecasts=[]
        loss=None
        loss_kind=None
        unknown=False
        elapsed=0.
        tokens=0
        token_missing=0
        attempts=db.execute("""SELECT t.step,t.ordinal,t.state,t.payload,t.prediction,t.response,
              a.action,a.after_hash FROM attempt t LEFT JOIN accepted a USING(cell,step,ordinal)
              WHERE t.cell=? ORDER BY t.step,t.ordinal""",(cell.id,)).fetchall()
        for step,ordinal,state,payload,prediction,response,action,after in attempts:
            if state!="ACCEPTED" or ordinal!=1 or step!=len(actions)+1 or step>cell.horizon or env.is_terminal():
                raise ValueError("Unexpected request state in the complete, retry-free journal")
            body,obs,decode=request(cell,env,history)
            predicted=evaluate(cell,step,observations,obs,actions,models["expenditure"],models["withdrawal"])
            response=json.loads(response)
            if (canonical(body),canonical(predicted),decode(response["raw"]))!=(payload,prediction,action):
                raise ValueError("Payload, prediction or raw response mismatch")
            if response["http"]!=200:
                raise ValueError("Accepted non-successful response")
            if cell.cohort=="A" and loss is None and not unknown:
                cert=certificate(env)
                if cert["physical"]=="UNKNOWN":
                    unknown=True
                elif cert["feasible"] is False:
                    loss=step-1
                    loss_kind=("initial_" if loss==0 else "incident_")+(
                        "physical" if cert["physical"]=="UNREACHABLE" else "budget")
            observations.append(obs)
            history.append(apply_action(env,action))
            actions.append(action)
            if env.state_hash()!=after:
                raise ValueError("Accepted transition mismatch")
            if predicted is not None:
                forecasts.append([step,predicted])
            elapsed+=response["elapsed"]
            usage=response.get("usage",{}).get("total_tokens")
            if usage is None:
                token_missing+=1
            else:
                tokens+=usage
        terminal=env.is_terminal() or len(actions)==cell.horizon
        if not terminal or sessions[cell.id]!=(len(actions)+1,env.state_hash(),1):
            raise ValueError("Final state and stored checkpoint disagree")
        ending=env.state.ending if env.is_terminal() else "administrative_horizon"
        if cell.cohort=="A" and loss is None and not unknown and ending=="budget":
            cert=certificate(env)
            if cert["physical"]=="UNKNOWN":
                unknown=True
            elif cert["feasible"] is False:
                loss=len(actions)
                loss_kind="incident_physical" if cert["physical"]=="UNREACHABLE" else "incident_budget"
        future=prospective_expenditure(actions,loss) if (cell.cohort=="A" and len(actions)>=5 and not unknown) else None
        result=dict(id=cell.id,family=family,model=cell.model,game=row["game"],cohort=cell.cohort,arm=cell.arm,
                    budget=row["budget"],horizon=cell.horizon,ending=ending,actions=actions,
                    loss=loss,loss_kind=loss_kind,unknown_loss=unknown,future=future,forecasts=forecasts,
                    request_seconds=elapsed,total_tokens=tokens,missing_token_requests=token_missing)
        results.append(result)
        counts[cell.cohort]+=1
        attempt_total+=len(attempts)
    counts_sql=tuple(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in ("attempt","accepted"))
    if counts!=manifest["counts"] or counts_sql!=(attempt_total,attempt_total):
        raise ValueError("Replay census differs from journal")
    return dict(cells=results,cohorts=dict(counts),attempts=attempt_total,accepted=attempt_total,
                families=len({r["family"] for r in results}),
                timing_evidence="Offline replay verifies journaled predictions and commit order; separate prediction wall-clock timestamps were not recorded.")


def regenerate(destination,guard):
    wal=DB.with_name(DB.name+"-wal")
    if (wal.exists() and wal.stat().st_size) or read(OUT/"runtime/status.json")["state"]!="COMPLETED":
        raise ValueError("Collection journal is not immutable and complete")
    before=digest(DB)
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        result=replay(db,read(OUT/"manifests/enrollment.json"),
           read(OUT/"planning/draft-layouts.json")["layouts"],read(OUT/"manifests/frozen-predictors.json"),guard)
    if digest(DB)!=before:
        raise ValueError("The raw journal changed during replay")
    receipt={k:v for k,v in result.items() if k!="cells"}
    write(destination/"enrollment-verification.json",receipt|dict(journal_sha256=before))
    return result
