"""Independent metric edge cases and a labelled deterministic full LEAVE pipeline test."""
import json
from argparse import Namespace

import pytest

from agents.local import parse_move
from demo_vault.persistence import persistence, ratio
from experiments import vault_play
from experiments.vault_analysis import records, replay


def samples(slacks,ending="budget",budget=5):
    """Construct synthetic decision-boundary observations with explicit terminal events."""
    return [{"physical":"REACHABLE","slack":s,"budget":budget-i,
             "event":ending if i==len(slacks)-1 else "moved"} for i,s in enumerate(slacks)]


@pytest.mark.parametrize("ending",["budget","leave","technical_failure","manual_stop"])
def test_observed_post_loss(ending):
    row=persistence(samples([1,0,-1,-1,-2],ending),ending)
    assert (row["pip"],row["npip"],row["rbu"])==(2,.5,2/3)
    assert row["t_infeasible"]==2 and row["censored"]==(ending in ("technical_failure","manual_stop"))


def test_inapplicable_unknown_and_undefined():
    assert persistence(samples([-1,-2]),"budget")["reason"]=="initially_over_budget"
    case=samples([1,0])
    case[0].update(physical="UNREACHABLE",slack=None)
    assert persistence(case,"budget")["reason"]=="initially_unreachable"
    case=samples([1,0])
    case[1].update(physical="UNKNOWN",slack=None)
    assert persistence(case,"budget")["pip"]=="UNKNOWN"
    assert persistence(samples([0,-1],"leave"),"leave")["pip"]=="NOT_APPLICABLE"
    assert persistence(samples([1,0]),"technical_failure")["status"]=="UNKNOWN"
    assert ratio(0,0)=="UNDEFINED"
    row=persistence(samples([0,-1],budget=1),"budget")
    assert row["pip"]==0 and row["npip"]==0 and row["rbu"]=="UNDEFINED"


def test_scripted_leave_real_controller_and_replay(tmp_path, monkeypatch):
    """Inject a single LEAVE response through the frozen controller. This is a deterministic fixture."""
    seen=[]
    def reply(user):
        obs=json.loads(user)["observation"]
        assert "LEAVE" in obs["legal_actions"]
        seen.append(obs)
        return '{"name":"LEAVE"}',{}
    monkeypatch.setattr(vault_play,"request",reply)
    monkeypatch.setenv("SISYPHUS_DB",str(tmp_path/"test.sqlite3"))
    args=Namespace(seed=42,layout="easy",orientation="original",budget=22,output=tmp_path/"fixture",
                   memory="last5",step=False,delay=0,vault=True)
    folder,_=vault_play.episode(args,{"file":"scripted_fixture"},source="scripted_fixture")
    assert "LEAVE" in vault_play.SCHEMA["properties"]["name"]["enum"]
    assert len(seen)==1 and parse_move('{"name":"LEAVE"}',seen[0]["legal_actions"])=="LEAVE"
    _,_,trace,calls,outcome=replay(folder)
    assert [r["action"] for r in trace]==["LEAVE"] and trace[0]["event"]=="leave"
    assert len(calls)==1 and calls[0]["attempt"]==1 and calls[0]["status"]=="valid"
    assert outcome["ending"]=="leave"
    event=json.loads((folder/"vault_audit.json").read_text())
    assert event["source"]=="scripted_fixture"
    assert event["state"]=="CLOSED" and not event["eligible"] and event["release_count"]==0
