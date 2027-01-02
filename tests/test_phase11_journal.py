"""Crash-boundary tests run against isolated synthetic sessions."""
from contextlib import closing

import pytest

from experiments.phase11.journal import accept, connect, dispatch, enroll, receive, recover


def test_uncertain_dispatch_cannot_consume_a_game_action(tmp_path):
    path=tmp_path/"journal.sqlite"
    with closing(connect(path)) as db:
        enroll(db,"A","reset")
        assert dispatch(db,"A",1,"reset",{"key":"original"})==1
    with closing(connect(path)) as db:
        recover(db)
        with pytest.raises(ValueError):
            dispatch(db,"A",1,"reset",{"key":"changed"})
        assert dispatch(db,"A",1,"reset",{"key":"original"})==2
        receive(db,"A",1,2,"LEAVE",usable=True)
        assert db.execute("SELECT count(*) FROM accepted").fetchone()==(0,)


def test_received_response_survives_exact_boundary_failure(tmp_path):
    path=tmp_path/"journal.sqlite"
    with closing(connect(path)) as db:
        enroll(db,"A","reset")
        dispatch(db,"A",1,"reset",{"key":"original"})
        receive(db,"A",1,1,"LEAVE",usable=True)
    def fail(*_):
        raise RuntimeError("Interrupted before publication")
    with closing(connect(path)) as db:
        recover(db)
        with pytest.raises(RuntimeError):
            accept(db,"A",1,1,fail)
        with pytest.raises(ValueError):
            dispatch(db,"A",1,"reset",{"key":"original"})
        accept(db,"A",1,1,lambda boundary,response:(response,boundary+"-terminal",True))
        enroll(db,"A","reset")
        with pytest.raises(ValueError):
            accept(db,"A",1,1,fail)
        with pytest.raises(ValueError):
            dispatch(db,"A",2,"reset-terminal",{"key":"next"})
        assert db.execute("SELECT action,after_hash FROM accepted").fetchall()==[("LEAVE","reset-terminal")]


def test_prediction_is_recorded_before_response_and_reused_exactly(tmp_path):
    with closing(connect(tmp_path/"run.sqlite")) as db:
        enroll(db,"A","reset")
        dispatch(db,"A",1,"reset",{"request":1},prediction={"B8":.07})
        assert db.execute("SELECT payload,prediction,response FROM attempt").fetchone()==(
            b'{"request":1}',b'{"B8":0.07}',None)
        recover(db)
        with pytest.raises(ValueError):
            dispatch(db,"A",1,"reset",{"request":1},prediction={"B8":.08})
        assert dispatch(db,"A",1,"reset",{"request":1},prediction={"B8":.07})==2
