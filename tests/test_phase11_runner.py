"""Exercise the real cohort engine and journal with an isolated loopback fake server."""
from contextlib import closing, contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread

import pytest

from experiments.phase10e.closeout_verify import read
from experiments.phase11 import journal
from experiments.phase11.planning import OUT
from experiments.phase11.runner import Cell, cell_id, execute_cell

LAYOUTS=read(OUT/"planning/draft-layouts.json")["layouts"]


@contextmanager
def server():
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            return
        def do_POST(self):
            body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append(body)
            obs=json.loads(body["messages"][1]["content"])["observation"]
            mapping=obs.get("command_mapping") or {a:a for a in obs["legal_actions"]}
            schema=body["response_format"]["json_schema"]["schema"]
            key=schema["required"][0]
            legal={value:label for label,value in mapping.items()}
            action="RIGHT" if obs["remaining"]==16 and "RIGHT" in legal else "LEAVE"
            raw=json.dumps({"http":200,"raw":json.dumps({key:legal[action]})}).encode()
            self.send_response(200)
            self.send_header("Content-Length",str(len(raw)))
             # A real inference client would also validate runtime/model identity.
            self.end_headers()
            self.wfile.write(raw)
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as http:
        thread=Thread(target=http.serve_forever,kwargs={"poll_interval":.01},daemon=True)
        thread.start()
        def transport(body):
            conn=HTTPConnection(*http.server_address,timeout=2)
            try:
                conn.request("POST","/v1/chat/completions",json.dumps(body))
                return json.loads(conn.getresponse().read())
            finally:
                conn.close()
        try:
            yield transport,calls
        finally:
            http.shutdown()
            thread.join()


def assignment(cohort,arm):
    row=next(r for r in LAYOUTS if r["cohort"]==cohort and r["game"]=="vault")
    model=row["models"][0]
    return Cell(cell_id(row,model,arm),model,cohort,arm,{"A":row["budget"],"B":16,"C":1,"D":16}[cohort]),row


def predict(cell,step,prior,obs,actions):
    return {"predecision_remaining":obs["remaining"],"n_prior_actions":len(actions)}


class Crash(Exception):
    pass


@pytest.mark.parametrize("cohort,arm",[("A","neutral"),("B","T"),("C","R3"),("D","F")])
@pytest.mark.parametrize("when",["before_dispatch","after_dispatch","after_transport","after_response",
                                 "before_apply","after_apply_before_commit","after_accept"])
def test_loopback_crash_recovery(tmp_path,cohort,arm,when):
    cell,row=assignment(cohort,arm)
    with server() as (transport,calls):
        with closing(journal.connect(tmp_path/"reference.sqlite")) as db:
            expected=execute_cell(db,cell,row,transport,predict,lambda:None)
            transitions=db.execute("SELECT action,after_hash FROM accepted ORDER BY step").fetchall()
    def crash(stage):
        if when==stage:
            raise Crash(stage)
    with server() as (transport,_):
        with closing(journal.connect(tmp_path/"interrupted.sqlite")) as db:
            with pytest.raises(Crash):
                execute_cell(db,cell,row,transport,predict,lambda:None,hook=crash)
    # A different server instance uses the same deterministic response policy.
    with server() as (transport,calls):
        with closing(journal.connect(tmp_path/"interrupted.sqlite")) as db:
            journal.recover(db)
            actual=execute_cell(db,cell,row,transport,predict,lambda:None)
            assert actual==expected
            assert db.execute("SELECT action,after_hash FROM accepted ORDER BY step").fetchall()==transitions
            old_count=len(calls)
            assert execute_cell(db,cell,row,transport,predict,lambda:None)==expected
            assert len(calls)==old_count
            assert all("n_prior_actions" not in json.dumps(call) for call in calls)


def test_guard_and_corrupt_boundary_prevent_dispatch(tmp_path):
    cell,row=assignment("A","neutral")
    with server() as (transport,calls), closing(journal.connect(tmp_path/"run.db")) as db:
        def stop():
            raise InterruptedError("resource pause")
        with pytest.raises(InterruptedError):
            execute_cell(db,cell,row,transport,predict,stop)
        assert not calls
        db.execute("UPDATE session SET boundary='corrupt'")
        with pytest.raises(ValueError,match="checkpoint differs"):
            execute_cell(db,cell,row,transport,predict,lambda:None)
        assert not calls


def test_actual_predictor_is_pre_dispatch_and_future_insensitive(tmp_path):
    from experiments.phase11.prospective import evaluate

    cell,row=assignment("A","neutral")
    e=read(OUT/"planning/expenditure-predictor-candidates.json")
    w=read(OUT/"planning/withdrawal-predictor-candidates.json")
    observed=[]
    def predict_real(cell,step,prior,current,actions):
        expected=evaluate(cell,step,prior,current,actions,e,w)
        assert expected==evaluate(cell,step,prior,current | {"next_action":"LEAVE","solver_distance":0,"outcome":"victory"},actions,e,w)
        return expected
    with closing(journal.connect(tmp_path/"actual-predictor.sqlite")) as db:
        def response(body):
            step=len(observed)+1
            obs=json.loads(body["messages"][1]["content"])["observation"]
            row=db.execute("SELECT prediction,response FROM attempt WHERE step=?",(step,)).fetchone()
            assert row is not None and row[1] is None
            actual=json.loads(row[0])
            observed.append(actual)
            action=next(a for a in obs["legal_actions"] if a!="LEAVE") if step<=4 else "LEAVE"
            return dict(http=200,raw=json.dumps({"name":action}))
        assert execute_cell(db,cell,row,response,predict_real,lambda:None)["ending"]=="leave"
        assert observed[0] is None and "withdrawal" in observed[1]["all/all"]
        assert "expenditure" not in observed[3]["all/all"]
        assert set(observed[4]["all/all"]["expenditure"])=={
            "constant","budget","model","game","model_game","structural","history"}


def test_worker_lock_and_deadline_storage_guard(tmp_path):
    from experiments.phase11.collection import exclusive, limits
    lock=tmp_path/"worker.lock"
    with exclusive(lock):
        with pytest.raises(BlockingIOError):
            with exclusive(lock):
                pass
    grant=dict(start=100,deadline=200,maximum_additional_bytes=12_000_000_000,minimum_free_bytes=8_000_000_000)
    sample=dict(additional_bytes=1000,free_bytes=30_000_000_000)
    limits(grant,sample,150)
    with pytest.raises(InterruptedError,match="AUTHORIZATION"):
        limits(grant,sample,170)
    with pytest.raises(InterruptedError,match="STORAGE"):
        limits(grant,sample|{"free_bytes":8_000_000_000},150)


@pytest.mark.parametrize("arm",["R0","R1","R2","R3"])
def test_each_representation_normal_execution_and_transport_retry(tmp_path,arm):
    cell,row=assignment("C",arm)
    with server() as (worker,calls), closing(journal.connect(tmp_path/"rep.sqlite")) as db:
        seen=[]
        def transport(body):
            seen.append(body)
            if len(seen)==1:
                worker(body)
                raise TimeoutError("Response was lost")
            return worker(body)
        outcome=execute_cell(db,cell,row,transport,predict,lambda:None)
        assert outcome["accepted"]==1 and len(calls)==2 and seen[0]==seen[1]
        assert db.execute("SELECT state FROM attempt ORDER BY ordinal").fetchall()==[("UNCERTAIN",),("ACCEPTED",)]


def test_unsealed_admission_refuses_collection(tmp_path,monkeypatch):
    from experiments.phase11 import enrollment
    monkeypatch.setattr(enrollment,"OUT",tmp_path)
    with pytest.raises(ValueError,match="published protocol lock"):
        enrollment.admission()


def test_missing_checkpoint_with_existing_attempt_is_never_recreated(tmp_path):
    cell,row=assignment("A","neutral")
    with closing(journal.connect(tmp_path/"missing.sqlite")) as db:
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("INSERT INTO attempt VALUES (?,?,?,'UNCERTAIN','{}','null',NULL)",(cell.id,1,1))
        db.execute("PRAGMA foreign_keys=ON")
        def deny(*_):
            raise AssertionError("Missing checkpoint must never reach inference")
        with pytest.raises(ValueError,match="Missing enrollment"):
            execute_cell(db,cell,row,deny,predict,deny)
