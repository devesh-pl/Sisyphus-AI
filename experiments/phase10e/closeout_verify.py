"""Offline replay of the closed behavioral enrollment. Never dispatches inference."""
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import time
import uuid

from experiments.phase10e.design import OUT, ROOT, digest, verify_manifest
from experiments.phase10e.manage import LOCK, RUN
from experiments.phase10e.store import read_evidence
from experiments.phase10e.worker import validate

CLOSE = OUT / "closeout"
VERIFY = CLOSE / "verification"


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    """Install a complete artifact atomically, including on process interruption."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    with tmp.open("x") as stream:
        json.dump(value, stream, separators=(",", ":"), allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(path)


def verdict(expected, verified, errors, unexpected):
    if len(set(expected)) != len(expected):
        raise ValueError("Duplicate frozen identifier")
    return "FULL_ENROLLMENT_VERIFIED" if set(expected) == set(verified) and not errors and not unexpected else "PARTIAL"


def verify(deadline=None, resume=False):
    """Use an optional offline computation deadline, independent of collection."""
    m = verify_manifest(LOCK)
    expected = [s["session_id"] for s in m["cells"]]
    layouts = {r["layout_id"]:r for r in read(OUT / "manifests/layouts.json")}
    run = VERIFY / "attempts" / str(time.time_ns())
    run.mkdir(parents=True)
    key = dict(manifest=digest(LOCK), verifier=digest(Path(__file__)),
               engine=digest(ROOT / "experiments/phase10e/worker.py"))
    write(run / "start.json", dict(expected=expected, **key))
    db_path = RUN / "execution.sqlite"
    # immutable is safe for a completed database only when no WAL holds newer pages.
    wal = Path(str(db_path) + "-wal")
    if wal.exists() and wal.stat().st_size:
        raise RuntimeError("Closed evidence database still has a live WAL")
    with closing(sqlite3.connect(db_path.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        db.row_factory = sqlite3.Row
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
        rows = {r["id"]:r for r in db.execute("SELECT * FROM cells")}
        events = dict(db.execute("SELECT kind,count(*) FROM events GROUP BY kind"))
    unexpected = sorted(set(rows)-set(expected))
    expected_names = {i+".json.gz" for i in expected}
    unexpected += sorted(p.name for p in (OUT/"evidence").iterdir() if p.name not in expected_names and p.name != ".DS_Store")
    earlier = {}
    if resume:
        for old in sorted(run.parent.iterdir()):
            if old == run or not (old/"proofs.jsonl").is_file():
                continue
            meta=read(old/"start.json")
            if all(meta.get(k)==v for k,v in key.items()):
                for line in (old/"proofs.jsonl").read_text().splitlines():
                    try:
                        proof=json.loads(line)
                    except ValueError:
                        continue
                    earlier[proof["id"]]=proof
    proofs, errors, seen = {}, {}, set()
    with (run/"proofs.jsonl").open("x", buffering=1) as log:
        for s in m["cells"]:
            if deadline is not None and time.time()>=deadline:
                break
            i=s["session_id"]
            try:
                r=rows[i]
                path=OUT/"evidence"/(i+".json.gz")
                if path.is_symlink() or path.resolve()!=(OUT/r["result"]).resolve() or path.stat().st_ino in seen:
                    raise ValueError("Unexpected or duplicate artifact")
                seen.add(path.stat().st_ino)
                sha=digest(path)
                if sha!=r["sha256"] or s!=json.loads(r["specification"]) or r["state"]!="VALIDATED":
                    raise ValueError("Digest, cell state or specification mismatch")
                prev=earlier.get(i)
                if prev and prev["sha256"]==sha and prev["actions"]==r["actions"]:
                    proof=prev
                else:
                    v=read_evidence(path)
                    layout=layouts[s["layout_id"]]
                    validate(s,layout,v)
                    if v["initial_certificate"]!=layout["certificate"] or s["model_checksum"]!=m["protocol"]["models"][s["model_id"]]["sha256"]:
                        raise ValueError("Initial certificate or model identity mismatch")
                    if r["actions"]!=len(v["actions"]):
                        raise ValueError("Accepted action count mismatch")
                    retries=[]
                    for j,c in enumerate(v["calls"]):
                        if c["action"] is None:
                            nxt=v["calls"][j+1]
                            if nxt["step"]!=c["step"] or nxt["payload"]!=c["payload"] or nxt["state_before"]!=c["state_before"] or c["state_after"]!=c["state_before"]:
                                raise ValueError("Unreconciled retry")
                            retries.append(dict(call=j+1,decision=c["step"],transport=c["transport"],raw=c["raw"]))
                    proof=dict(id=i,sha256=sha,actions=len(v["actions"]),calls=len(v["calls"]),retries=retries,
                               ending=v["ending"],family=s["layout_family_id"],cohort=s["cohort"])
                proofs[i]=proof
                log.write(json.dumps(proof)+"\n")
            except (OSError,ValueError,KeyError,TypeError,IndexError,EOFError) as exc:
                errors[i]=str(exc)
    calls=sum(p["calls"] for p in proofs.values())
    if len(proofs)==len(expected) and any(events.get(k)!=calls for k in ("REQUEST_RESOLVED","REQUEST_DISPATCHED")):
        errors["request_journal"]="Dispatch and resolution counts differ from raw traces"
    result=dict(attempt=run.name,verdict=verdict(expected,proofs,errors,unexpected),validated=len(proofs),planned=len(expected),
                pending=sorted(set(expected)-set(proofs)-set(errors)),invalid=errors,unexpected=unexpected,events=events,
                protocol=m["protocol_hash"],calls=calls,actions=sum(p["actions"] for p in proofs.values()),
                cohorts=Counter(p["cohort"] for p in proofs.values()),families={c:len({p["family"] for p in proofs.values() if p["cohort"]==c}) for c in ("primary","incentive")},
                retries={i:p["retries"] for i,p in proofs.items() if p["retries"]},outcomes=Counter(p["ending"] for p in proofs.values()),
                proofs_sha256=digest(run/"proofs.jsonl"))
    write(run/"result.json",result)
    if result["verdict"]=="FULL_ENROLLMENT_VERIFIED":
        write(VERIFY/"enrollment-verification-final.json",result)
    return result


if __name__=="__main__":
    import sys
    print(json.dumps(verify(resume="--resume" in sys.argv)))
