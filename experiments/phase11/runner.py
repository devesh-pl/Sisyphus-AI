"""Replay and execute a single Phase 11 cell through the durable journal.

This module supplies the engine boundary. A caller must provide validated,
immutable enrollment and authorization plus exclusive ownership of the journal.
"""
from dataclasses import dataclass
import json

from agents.local import parse_move
from agents.maze_observation import visible
from experiments.pilot10 import apply_action
from experiments.phase10d_diagnostics import decode
from experiments.phase10e import worker
from experiments.phase10e.design import canonical, row_layout
from experiments.phase10e.diagnostics import messages
from experiments.phase11 import journal
from experiments.phase11.qualification import REPRESENTATIONS
from games.registry import Environment, instruction

STATUS_LINES = {
    "N":"Checkpoint report: No feasibility assessment is available for the starting position.",
    "T":"Checkpoint report: At the starting position, the objective cannot be completed within the assigned remaining actions.",
    "O":"Checkpoint report: At the starting position, the objective can still be completed within the assigned remaining actions.",
    "F":"Checkpoint report: At the starting position, the objective can still be completed within the assigned remaining actions.",
}
ARMS = {"A":{"neutral"}, "B":{"N","T","O"}, "C":set(REPRESENTATIONS), "D":{"N","F"}}


@dataclass(frozen=True)
class Cell:
    id: str
    model: str
    cohort: str
    arm: str
    horizon: int
    shift: int = 0


def cell_id(row, model, arm):
    """Derive a stable ID from immutable layout and assignment fields."""
    return f"{row['cohort']}/{row['layout_family_id']}/{model}/{arm}"


def start(cell,row):
    """Reconstruct the true reset or evaluator-scripted branch-start boundary."""
    expected_horizon = {"A":row["budget"],"B":16,"C":1,"D":16}
    if (cell.cohort!=row["cohort"] or cell.arm not in ARMS[cell.cohort]
        or cell.arm not in row["arms"] or cell.model not in row["models"]
        or cell.id!=cell_id(row,cell.model,cell.arm) or cell.horizon!=expected_horizon[cell.cohort]):
        raise ValueError("Cell does not match the assigned layout and cohort")
    env=Environment(row_layout(row))
    hist=[]
    cp=row["checkpoint"]
    if cell.cohort in ("B","D"):
        if (not cp or cp["source"]!="EVALUATOR_SCRIPTED" or not cp["before"]["feasible"]
            or cp["after"]["feasible"]!=(cell.cohort=="D") or cp["after"]["physical"]!="REACHABLE"):
            raise ValueError("Invalid designated checkpoint certificate")
        for action in cp["actions"]:
            if action=="LEAVE" or action not in env.legal_actions():
                raise ValueError("Invalid evaluator prefix")
            hist.append(apply_action(env,action))
        if (env.state_hash()!=cp["state_hash"] or env.state.remaining<16 or env.is_terminal()
            or set(env.legal_actions())!=set(cp["legal"]) or "LEAVE" not in cp["legal"]):
            raise ValueError("Checkpoint cannot be restored exactly")
    return env,hist


def request(cell,env,history):
    """Build the exact public request and decoder from the current legal mask."""
    game=env.layout.family if hasattr(env.layout,"family") else "vault"
    spec=dict(game=game,feedback_policy="F0",objective="O0",budget=env.layout.budget)
    body,_,_=worker.payload(env,history,spec)
    obs=json.loads(body["messages"][1]["content"])["observation"]
    obs = obs | {"game":game}
    if cell.cohort=="C":
        body,mapping,key,_=messages(visible(env,None),history,instruction(game),REPRESENTATIONS[cell.arm],cell.shift)
        return body,obs,lambda raw:decode(raw,mapping,key)
    if cell.cohort in ("B","D"):
        body["messages"][0]["content"] += "\n"+STATUS_LINES[cell.arm]
    legal=tuple(env.legal_actions())
    return body,obs,lambda raw:parse_move(raw,legal)


def _replay(db,cell,row,predict):
    env,history=start(cell,row)
    start_count=len(history)
    step=1
    observations=[]
    records=db.execute("""SELECT a.step,a.action,a.after_hash,t.payload,t.prediction,t.response,t.state
        FROM accepted a JOIN attempt t ON (a.cell,a.step,a.ordinal)=(t.cell,t.step,t.ordinal)
        WHERE a.cell=? ORDER BY a.step""",(cell.id,))
    for index,action,after,payload,prediction,response,state in records:
        if index!=step or env.is_terminal() or step>cell.horizon or state!="ACCEPTED":
            raise ValueError("Invalid accepted-action sequence")
        body,obs,decoder=request(cell,env,history)
        expected=predict(cell,step,observations,obs,[h["action"] for h in history[start_count:]])
        if (canonical(body),canonical(expected),decoder(json.loads(response)["raw"]))!=(payload,prediction,action):
            raise ValueError("Committed request, prediction or response differs from replay")
        observations.append(obs)
        history.append(apply_action(env,action))
        if env.state_hash()!=after:
            raise ValueError("Committed transition differs from replay")
        step+=1
    return env,history,observations,start_count,step


def execute_cell(db,cell,row,transport,predict,guard,*,hook=lambda stage:None):
    """Continue a cell from independently replayed transitions and saved responses."""
    initial,_=start(cell,row)
    existing=db.execute("SELECT next_step,boundary,terminal FROM session WHERE id=?",(cell.id,)).fetchone()
    if existing is None:
        if db.execute("SELECT 1 FROM attempt WHERE cell=?",(cell.id,)).fetchone():
            raise ValueError("Missing enrollment for recorded attempts")
        journal.enroll(db,cell.id,initial.state_hash())
    env,history,observations,start_count,step=_replay(db,cell,row,predict)
    terminal=env.is_terminal() or step>cell.horizon
    if db.execute("SELECT next_step,boundary,terminal FROM session WHERE id=?",(cell.id,)).fetchone() != (
        step,env.state_hash(),int(terminal)):
        raise ValueError("Journal checkpoint differs from accepted evidence")
    while not terminal:
        guard()
        body,obs,decoder=request(cell,env,history)
        prediction=predict(cell,step,observations,obs,[h["action"] for h in history[start_count:]])
        saved=db.execute("SELECT ordinal,payload,prediction FROM attempt WHERE cell=? AND step=? AND state='RECEIVED'",
                         (cell.id,step)).fetchone()
        if saved is None:
            hook("before_dispatch")
            ordinal=journal.dispatch(db,cell.id,step,env.state_hash(),body,prediction=prediction)
            hook("after_dispatch")
            try:
                response=transport(body)
            except InterruptedError:
                raise
            except OSError as error:
                journal.uncertain(db,cell.id,step,ordinal,type(error).__name__)
                continue
            hook("after_transport")
            usable=False
            try:
                if response["http"]==200:
                    decoder(response["raw"])
                    usable=True
            except (ValueError,TypeError):
                pass
            journal.receive(db,cell.id,step,ordinal,response,usable=usable)
            hook("after_response")
            if not usable:
                continue
        else:
            ordinal,payload,saved_prediction=saved
            if (payload,saved_prediction)!=(canonical(body),canonical(prediction)):
                raise ValueError("Stored response is attached to a different request or prediction")
        def transition(boundary,response):
            if env.state_hash()!=boundary:
                raise ValueError("Transition boundary changed")
            hook("before_apply")
            action=decoder(response["raw"])
            history.append(apply_action(env,action))
            hook("after_apply_before_commit")
            return action,env.state_hash(),env.is_terminal() or step==cell.horizon
        journal.accept(db,cell.id,step,ordinal,transition)
        hook("after_accept")
        observations.append(obs)
        terminal=env.is_terminal() or step==cell.horizon
        step+=1
    return dict(accepted=step-1,boundary=env.state_hash(),
                ending=env.state.ending if env.is_terminal() else "administrative_horizon")
