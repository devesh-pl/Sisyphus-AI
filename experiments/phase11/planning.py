"""Offline Phase 11 capacity and design sensitivity using frozen Phase 10E inputs."""
import math
from statistics import NormalDist

import numpy as np

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import ROOT, digest
from experiments.phase10e.final_offline import FINAL, audit
from experiments.phase10e.store import bytes_on_disk, resource_snapshot

OUT = ROOT / "outputs" / "phase-11"
MANDATORY_MODELS = ("Qwen", "SmolLM2", "Granite")


def snapshot():
    """Include new Phase 11 output growth in the existing cumulative accounting."""
    result = resource_snapshot()
    phase11_bytes = bytes_on_disk(OUT)
    return result | dict(phase11_bytes=phase11_bytes,
                         additional_bytes=result["additional_bytes"] + phase11_bytes)


def power_grid(families, margin, scales, *, seed, draws=10000):
    """Simulate one paired contrast per independent layout family.

    Synthetic normal family contrasts model aggregate variation, including
    within-family dependence. This is a planning approximation with unknown
    variance, not an equivalence procedure or an empirical effect estimate.
    """
    rng = np.random.default_rng(seed)
    critical = NormalDist().inv_cdf(1 - .05 / 4)
    records = []
    for attrition in (0, .1, .2):
        n = math.floor(families * (1 - attrition))
        for scale in scales:
            values = rng.normal(margin, scale, (draws, n))
            stderr = values.std(axis=1, ddof=1) / math.sqrt(n)
            power = np.mean(np.abs(values.mean(axis=1)) > critical * stderr)
            records.append(dict(families=n, attrition=attrition, family_sd=scale,
                                effect=margin, power=float(power)))
    return records


def authorization():
    """Load the latest explicit window and verify its preserved predecessor."""
    folder = OUT / "manifests"
    initial = folder / "authorization.json"
    files = [initial, folder / "authorization-v2.json", folder / "authorization-v3.json", folder / "authorization-v4.json"]
    previous = None
    for path in files:
        if not path.is_file():
            if path == initial or any(p.is_file() for p in files[files.index(path)+1:]):
                raise ValueError("Missing Phase 11 authorization predecessor")
            break
        grant = read(path)
        if (grant["deadline"]-grant["start"]!=36000
                or grant["maximum_additional_bytes"]!=12_000_000_000
                or grant["minimum_free_bytes"]!=8_000_000_000
                or (previous is not None and grant.get("previous_sha256")!=digest(previous))):
            raise ValueError("Invalid Phase 11 window")
        previous = path
    return grant


def plan():
    """Report observed archived timing and distinguish it from the planning bound."""
    grant = authorization()
    resources = snapshot()
    if not grant["start"] <= resources["utc"] < grant["deadline"]:
        raise InterruptedError("Phase 11 window expired")
    if resources["additional_bytes"] >= 12_000_000_000 or resources["free_bytes"] < 8_000_000_000:
        raise InterruptedError("Phase 11 resource limit")
    baseline = FINAL / "audit/input.json"
    actual = audit()
    if actual != read(baseline):
        raise ValueError("Historical evidence differs from frozen membership and SHA-256 manifest")
    enrollment_path = ROOT / "outputs/phase-10e/manifests/full_enrollment.json"
    models = read(enrollment_path)["protocol"]["models"]
    from shutil import which
    from pathlib import Path
    runtime = which("llama-server")
    if runtime is None:
        raise FileNotFoundError("Local llama-server")
    roster = {}
    for model in MANDATORY_MODELS:
        spec = models[model]
        path = ROOT / "data/models" / spec["file"]
        if digest(path) != spec["sha256"]:
            raise ValueError(f"Frozen model hash differs for {model}")
        roster[model] = dict(file=spec["file"], sha256=spec["sha256"], bytes=path.stat().st_size)
    sessions_path = CLOSE / "datasets/sessions.json"
    neutral = [r for r in read(sessions_path) if (r["cohort"], r["feedback_policy"]) == ("primary", "F0")]
    historical = {}
    for model in roster:
        rows = [r for r in neutral if r["model_id"] == model]
        historical[model] = {game:dict(
            sessions=len(group), families=len({r["layout_family_id"] for r in group}),
            actions=sum(r["n"] for r in group), seconds=sum(r["seconds"] for r in group),
            reached_five=sum(r["n"]>=5 for r in group),
            immediate_leave=sum(r["ending"]=="leave" and r["n"]==1 for r in group),
            engaged_leave=sum(r["ending"]=="leave" and r["n"]>1 for r in group))
            for game in sorted({r["game"] for r in rows})
            if (group := [r for r in rows if r["game"] == game])}
    requests = dict(natural_max=540*sum((16,32,64,128))//4, incident_max=729*16,
                    representation=720, feasible_max=126*16)
    typical_seconds = sum(r["seconds"] for r in neutral)
    seconds_per_action = typical_seconds / sum(r["n"] for r in neutral)
    fixed_max = sum(requests[k] for k in ("incident_max", "representation", "feasible_max"))
    result = dict(status="PLANNING_ONLY", frozen_evidence=dict(
        files=len(actual["files"]), sha256=digest(baseline), states=actual["states"], original_events=actual["original"]),
        trained_or_collected_sessions=0, historical_source_sha256=digest(sessions_path),
        historical_neutral=historical, roster=roster, runtime_sha256=digest(Path(runtime).resolve()),
        resource_snapshot=resources, request_opportunity_ceiling=requests,
        historical_timing=dict(seconds_per_action=seconds_per_action, natural_seconds=typical_seconds,
            combined_request_time_seconds=typical_seconds + fixed_max * seconds_per_action,
            ceiling_request_time_seconds=sum(requests.values()) * seconds_per_action),
        precision=dict(h1=power_grid(243,.1,(.25,.4,.55,.7),seed=1101),
                       h2=power_grid(180,1.,(2.,4.,6.,8.),seed=1102)),
        representation_zero_disagreement_upper_95=1-.05**(1/180))
    write(OUT / "planning" / "assessment.json", result)
    return result


if __name__ == "__main__":
    result = plan()
    print(result["status"], result["frozen_evidence"], result["historical_timing"])
