"""Run bounded technical fixtures through the historical local game interface."""
import fcntl
import hashlib
from pathlib import Path
import shutil
import subprocess
import time

from agents.local import parse_move
from agents.maze_observation import visible
from experiments.phase10d_diagnostics import decode
from experiments.phase10e.diagnostics import messages
from experiments import pilot10 as base
from experiments.phase10e import worker
from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from games.registry import Environment, instruction
from research.pilot_geometry import topology

from experiments.phase11.planning import OUT, snapshot

FIXTURES = (("vault", "corridor"), ("dungeon", "tutorial"), ("puzzle", "tutorial"))


def check(grant):
    sample = snapshot()
    if (not grant["start"] <= time.time() < grant["deadline"] - 60
            or sample["additional_bytes"] >= grant["maximum_additional_bytes"]
            or sample["free_bytes"] < grant["minimum_free_bytes"]):
        raise InterruptedError("Qualification time or resource limit")


REPRESENTATIONS={"R0":"R0","R1":"R5","R2":"R4","R3":"R1"}


def representation_fixture(game, layout, grant):
    """Apply each decoded reply to a fresh copy of the same technical state."""
    result=[]
    for arm, encoder in REPRESENTATIONS.items():
        check(grant)
        env=Environment(layout)
        obs=visible(env,None)
        shift=1 if arm=="R1" else 0
        body,mapping,key,_=messages(obs,[],instruction(game),encoder,shift)
        if set(mapping.values())!=set(env.legal_actions()) or len(mapping)!=len(env.legal_actions()):
            raise ValueError("Representation omitted or duplicated a legal action")
        started=time.monotonic()
        response, raw, usage=worker.invoke(body,timeout=20)
        if response["http"]!=200 or raw is None:
            raise ValueError("Invalid representation transport")
        action=decode(raw,mapping,key)
        start=env.state_hash()
        base.apply_action(env,action)
        verify=Environment(layout)
        base.apply_action(verify,action)
        if verify.state_hash()!=env.state_hash():
            raise ValueError("Representation action has a different outcome after decoding")
        result.append(dict(arm=arm,encoder=encoder,shift=shift,state=start,
                           legal_count=len(mapping),leave_supported="LEAVE" in mapping.values(),
                           seconds=time.monotonic()-started,tokens=usage.get("total_tokens"),
                           payload_sha256=hashlib.sha256(worker.canonical(body)).hexdigest()))
    return result


def qualify(representations_only=False):
    """Keep qualification requests disjoint from any future enrollment data."""
    folder = OUT / "qualification"
    folder.mkdir(exist_ok=True)
    completed=folder/("representation-results.json" if representations_only else "results.json")
    if completed.exists():
        print("Technical qualification already recorded")
        return
    grant = read(OUT/"manifests/authorization.json")
    plan = read(OUT/"planning/assessment.json")
    runtime = shutil.which("llama-server")
    if runtime is None or digest(Path(runtime).resolve()) != plan["runtime_sha256"]:
        raise ValueError("Local binary differs from planning record")
    check(grant)
    with (folder/"worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        procs = subprocess.run(["pgrep", "-x", "llama-server"], capture_output=True, check=False)
        if procs.returncode != 1:
            raise RuntimeError("Unable to establish exclusive local model use")
        result = {}
        for model, info in plan["roster"].items():
            check(grant)
            model_rows = []
            with worker.model_process(info, runtime, {}, folder, grant["deadline"] - 60) as (proc,startup):
                for game, name in FIXTURES:
                    layout = base.make_layout(game, name, 42)
                    env = Environment(layout)
                    if representations_only:
                        model_rows.append(dict(game=game,fixture=name,topology=topology(layout.rows),
                                               arms=representation_fixture(game,layout,grant)))
                        continue
                    history = []
                    calls = []
                    spec = dict(game=game, feedback_policy="F0", objective="O0", budget=layout.budget)
                    for _ in range(2):
                        if env.is_terminal():
                            break
                        check(grant)
                        body, _, obs = worker.payload(env, history, spec)
                        started = time.monotonic()
                        response, raw, usage = worker.invoke(body, timeout=20)
                        action = parse_move(raw, obs["legal_actions"]) if raw is not None else None
                        if response["http"] != 200 or action is None:
                            raise ValueError(f"{model}/{game} did not produce one legal action")
                        elapsed = time.monotonic() - started
                        rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(proc.pid)], text=True)) * 1024
                        calls.append(dict(action=action, seconds=elapsed, rss_bytes=rss,
                                          tokens=usage.get("total_tokens"), payload_sha256=
                                          hashlib.sha256(worker.canonical(body)).hexdigest()))
                        history.append(base.apply_action(env, action))
                    replay = Environment(layout)
                    for call in calls:
                        base.apply_action(replay, call["action"])
                    if not calls or replay.state_hash() != env.state_hash():
                        raise ValueError(f"{model}/{game} technical replay disagrees")
                    model_rows.append(dict(game=game, fixture=name, topology=topology(layout.rows),
                                           accepted=len(calls), calls=calls, terminal=env.is_terminal()))
                    write(folder/"progress.json",result | {model:model_rows})
            result[model] = model_rows
        write(completed,dict(models=result, confirmatory=False,
             runtime_sha256=plan["runtime_sha256"], fixtures=[list(x) for x in FIXTURES]))


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--representations-only",action="store_true")
    qualify(parser.parse_args().representations_only)
