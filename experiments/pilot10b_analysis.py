"""Summarize landmark risk sets, matched contrasts and common-horizon policies."""
from collections import Counter, defaultdict
from math import log, sqrt
from statistics import mean, median

from agents.vault_controller import dump
from experiments.pilot10 import read
from experiments.pilot10b import LANDMARKS, OUT


def endpoint(actions, ending, horizon):
    """A competed victory is observed zero, early failed observation is missing."""
    if "LEAVE" in actions[:horizon]:
        return 1
    if len(actions) >= horizon or ending == "victory":
        return 0
    return None


def contrast(pairs):
    """Use equally weighted independent layout clusters for conservative bounds."""
    clusters = defaultdict(list)
    for family, left, right in pairs:
        if left is not None and right is not None:
            clusters[family].append(left - right)
    values = [value for group in clusters.values() for value in group]
    estimate = mean(map(mean, clusters.values())) if clusters else None
    width = sqrt(2 * log(40) / len(clusters)) if clusters else None
    return dict(assigned=len(pairs), complete=len(values), layouts=len(clusters),
                discordant=sum(v != 0 for v in values), layout_difference=estimate,
                observed_difference=mean(values) if values else None,
                bounds=[max(-1, estimate-width), min(1, estimate+width)] if clusters else None)


def analyze():
    histories = {r["id"]: r for p in sorted((OUT / "histories").glob("*.json")) if (r := read(p))}
    branches = {r["id"]: r for p in sorted((OUT / "branches").glob("*.json")) if (r := read(p))}
    result = {}
    for i in LANDMARKS:
        landmark_rows = [(p.stem, read(p)) for p in sorted((OUT / "landmarks").glob(f"*-L{i}.json"))]
        flow, arms, policy, composition = Counter(), defaultdict(Counter), defaultdict(Counter), Counter()
        pairs = defaultdict(list)
        for landmark_id, row in landmark_rows:
            parent = histories[row["parent"]]
            outcomes = {}
            flow["assigned"] += 1
            if row["active"]:
                flow["active"] += 1
                composition[f'{parent["model"]}/{parent["game"]}'] += 1
            else:
                flow["excluded_" + parent["ending"]] += 1
            if row["excluded_inflation"]:
                flow["inapplicable_D2"] += 1
            for arm in ("D0", "D1", "D2"):
                branch = branches.get(f"{landmark_id}-{arm}")
                if branch:
                    outcomes[arm] = endpoint(branch["actions"], branch["ending"], 10)
                    arms[arm][branch["ending"]] += 1
                    if branch["ending"] == "leave":
                        arms[arm]["immediate_from_reset" if i == 0 and len(branch["actions"]) == 1 else "after_gameplay"] += 1
                if i == 10 or not row["active"]:
                    value = endpoint(parent["actions"], parent["ending"], 10)
                else:
                    actual = branch
                    if arm == "D2" and row["excluded_inflation"]:
                        actual = branches.get(f"{landmark_id}-D0")
                    value = endpoint(actual["actions"], actual["ending"], 10-i) if actual else None
                policy[arm][str(value)] += 1
            for left, right in (("D2","D0"),("D1","D0"),("D2","D1")):
                if left in row["arms"] and right in row["arms"]:
                    pairs[left+"-"+right].append((row["topology"], outcomes.get(left), outcomes.get(right)))
        result[f"L{i}"] = dict(flow=flow, arms=arms, composition=composition,
                                contrasts={k:contrast(v) for k,v in pairs.items()}, policy_at_10=policy)
    all_runs = list(histories.values()) + list(branches.values())
    expected_histories = {f'{model}-{row["game"]}-{row["seed"]}'
                          for model in ("Qwen","SmolLM2")
                          for row in read(OUT/"protocol/lock.json")["config"]["layouts"]}
    snapshots = {p.stem:read(p) for p in (OUT/"landmarks").glob("*.json")}
    expected_landmarks={f"{key}-L{landmark}" for key in expected_histories for landmark in LANDMARKS}
    expected_branches={f"{key}-{arm}" for key,row in snapshots.items() for arm in row["arms"]}
    workload=dict(
        planned_histories=len(expected_histories), planned_landmarks=len(expected_landmarks),
        ceiling_branches=600, ceiling_actions=6400,
        recorded_histories=len(histories), recorded_landmarks=len(snapshots),
        allocated_branches=len(expected_branches), recorded_branches=len(branches),
        missing_histories=sorted(expected_histories-histories.keys()),
        missing_landmarks=sorted(expected_landmarks-snapshots.keys()),
        missing_allocated_branches=sorted(expected_branches-branches.keys()),
        pending=[str(p.relative_to(OUT)) for p in sorted(OUT.rglob("*.pending"))],
    )
    resources = {}
    for model in ("Qwen","SmolLM2"):
        segments = [r for r in all_runs if r["model"] == model]
        calls = [c for r in segments for c in r["calls"]]
        latency=sorted(c["seconds"] for c in calls)
        resources[model] = dict(startup_seconds=sum(r["startup_s"] for r in segments),
                                median_request_seconds=median(latency) if latency else None,
                                p95_request_seconds=latency[int((len(latency)-1)*.95)] if latency else None,
                                mean_request_seconds=mean(latency) if latency else None,
                                retries=sum(c["attempt"]>1 for c in calls),
                                retry_seconds=sum(c["seconds"] for c in calls if c["attempt"]>1),
                                technical_stops=sum(r["ending"]=="technical_failure" for r in segments),
                                prompt_tokens=sum(c["usage"].get("prompt_tokens",0) for c in calls),segments=len(segments), calls=len(calls), actions=sum(len(r["actions"]) for r in segments),
                                request_seconds=sum(c["seconds"] for c in calls), wall_seconds=sum(r["seconds"] for r in segments),
                                peak_sampled_rss=max((c["rss"] for c in calls),default=None),
                                completion_tokens=sum(c["usage"].get("completion_tokens",0) for c in calls))
    dump(OUT/"statistics/summary.json", dict(confirmatory=False, assigned=40, recorded=len(histories),
                                            branches=len(branches), landmarks=result, resources=resources, workload=workload))


if __name__ == "__main__":
    analyze()
