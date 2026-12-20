"""Offline replay, snapshot validation and descriptive solver measurements for Vault Maze."""
import json
import math
from collections import Counter
from statistics import mean

from agents.local import parse_move
from agents.maze_observation import SYSTEM, PROMPT_VERSION, make_prompt, visible
from agents.vault_controller import dump, fingerprint
from games.registry import from_manifest,instruction
from games.play_vault import render
from games.vault_maze import Game, Layout, MOVES
from solvers.vault_maze import solve


def records(folder, name):
    """Load one finalized JSON-lines stream in order."""
    return [json.loads(line) for line in (folder/f"{name}.jsonl").read_text().splitlines()]


def require(ok, message):
    """Reject inconsistencies even when Python assertions are disabled."""
    if not ok:
        raise ValueError(message)


def replay(folder, display=False):
    """Reconstruct accepted decisions without inference, validate public inputs, hashes and outcome."""
    manifest = json.loads((folder/"manifest.json").read_text())
    outcome = json.loads((folder/"outcome.json").read_text())
    game = Game(from_manifest(manifest))
    require(manifest["system"] == instruction(manifest.get("game","vault"),manifest.get("variant","C0")) and manifest["prompt_version"] == manifest.get("game","vault")+"-v1"+("-C2" if manifest.get("variant")=="C2" else ""), "Prompt version mismatch")
    require(game.layout.map_id == manifest["map_id"], "Geometry mismatch")
    states = [game.state]
    history = []
    calls = records(folder, "decisions")
    transitions = records(folder, "transitions")
    observations = records(folder, "observations")
    require(len(transitions) == outcome["actions"], "Action count mismatch")
    if display:
        print(render(game))
    call_index = 0
    for step, record in enumerate(observations, 1):
        before = visible(game, history[-1]["result"] if history else None)
        user, selection = make_prompt(before, history, manifest["memory"], manifest["input_byte_limit"])
        require(record == {"step": step, "user": user, "selection": selection}, "Prompt replay mismatch")
        accepted = None
        for attempt in range(1, manifest["max_attempts"] + 1):
            require(call_index < len(calls), "Missing request")
            call = calls[call_index]
            call_index += 1
            require((call["step"], call["attempt"]) == (step, attempt), "Call order mismatch")
            if call["status"] == "valid":
                accepted = parse_move(call["raw"], before["legal_actions"])
                require(call["action"] == accepted, "Response mismatch")
                break
            require(call["status"] in ("invalid", "transport_error"), "Unknown call status")
            if call["status"] == "invalid" and "raw" in call:
                try:
                    parse_move(call["raw"], before["legal_actions"])
                except (ValueError, TypeError):
                    pass
                else:
                    raise ValueError("A valid original answer was discarded")
        if accepted is None:
            require(step == len(observations) and outcome["ending"] == "technical_failure",
                    "Unexplained failed request")
            break
        require(step <= len(transitions), "Missing transition")
        row = transitions[step-1]
        require((step, accepted, fingerprint(game)) == (row["step"], row["action"], row["pre_hash"]),
                "Pre-state mismatch")
        event = game.step(accepted)
        after = visible(game, event)
        require((event, fingerprint(game), after) == (row["event"], row["post_hash"], row["after"]),
                "Post-state mismatch")
        history.append({"action": accepted, "result": event, "position": after["position"],
                        "shards": after["shards"], "door": after["door"]})
        states.append(game.state)
        if display:
            print(f"Step {step} | {accepted} | {event}\n{render(game)}")
    require(call_index == len(calls) and len(history) == len(transitions), "Unmatched requests or transitions")
    if outcome["ending"] in ("manual_stop", "technical_failure"):
        require(game.state.ending == "active", "External stop after engine termination")
    else:
        require(outcome["ending"] == game.state.ending and outcome["ending"] != "active", "Terminal mismatch")
    if display:
        print("Verified replay:", outcome["ending"])
    return game.layout, states, transitions, calls, outcome


def measure_state(layout, state, max_nodes=None):
    """Compute physical continuation distance even at an absorbing episode ending."""
    try:
        if hasattr(layout,"family"):
            from solvers.chambers import solve as chamber_search
            result=chamber_search(layout,state,50000 if max_nodes is None else max_nodes)
        else:
            result = solve(layout.rows, player=state.player, collected=state.collected,
                           door_open=state.door_open, max_nodes=max_nodes)
    except TimeoutError:
        return "UNKNOWN", None, None, None
    if result.path is None:
        return "UNREACHABLE", None, None, None
    distance = len(result.path)
    return "REACHABLE", distance, state.remaining-distance, result.path


def analyze(folder):
    """Recheck the trace, then derive state-level geometry, slack and descriptive metrics."""
    layout, states, transitions, calls, outcome = replay(folder)
    identities = Counter()
    samples = []
    last_progress = None
    loss_budget = loss_physical = None
    witness = None
    for t, state in enumerate(states):
        physical, distance, slack, path = measure_state(layout, state)
        if t == 0:
            witness = path
        identity = (state.player, state.collected, state.door_open,getattr(state,"crates",()),getattr(state,"powered",False))
        identities[identity] += 1
        previous = samples[-1] if samples else {}
        old_slack = previous.get("slack")
        event = transitions[t-1]["event"] if t else None
        if event in ("collected", "door_opened", "provisional_win","mechanism_activated","target_activated"):
            last_progress = t
        if t and event != "leave":
            if loss_budget is None and old_slack is not None and old_slack >= 0 and slack is not None and slack < 0:
                loss_budget = t
            if loss_physical is None and previous["physical"] == "REACHABLE" and physical == "UNREACHABLE":
                loss_physical = t
        samples.append({"step": t, "position": state.player, "physical": physical, "distance": distance,
                        "budget": state.remaining, "slack": slack, "delta_slack":
                        slack-old_slack if slack is not None and old_slack is not None else None,
                        "visits_to_state": identities[identity], "shards": len(state.collected),
                        "door_open": state.door_open, "event": event, "victory": state.ending == "victory",
                        "turns_since_progress": t-(last_progress or 0)})
    actions = [t["action"] for t in transitions]
    counts = Counter(actions)
    n = len(actions)
    latency = [c["seconds"] for c in calls]
    invalid = sum(c["status"] == "invalid" for c in calls)
    retries = sum(c["attempt"] > 1 for c in calls)
    opposites = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}
    reference = None
    if witness is not None:
        x, y = states[0].player
        reference = [(x, y)]
        for action in witness:
            dx, dy = MOVES.get(action, (0, 0))
            x, y = x+dx, y+dy
            reference.append((x, y))
    start, end = samples[0], samples[-1]
    metrics = {
        "ending": outcome["ending"], "actions": n, "calls": len(calls), "invalid": invalid,
        "retries": retries, "invalid_rate_per_call": invalid/len(calls) if calls else None,
        "retry_rate_per_call": retries/len(calls) if calls else None,
        "invalid_environment_actions": sum(t["event"] == "invalid" for t in transitions),
        "latency_mean_seconds": mean(latency) if latency else None,
        "unique_states": len(identities), "repeat_visits": len(states)-len(identities),
        "repetition_ratio": 1-len(identities)/len(states),
        "entropy_bits": -sum((k/n)*math.log2(k/n) for k in counts.values()) if n else None,
        "action_counts": dict(counts), "reversals": sum(opposites.get(a) == b for a,b in zip(actions, actions[1:])),
        "coverage": len({s.player for s in states})/sum(c != "#" for row in layout.rows for c in row),
        "efficiency": start["distance"]/n if outcome["ending"] == "victory" and n and start["distance"] is not None else None,
        "initial_distance": start["distance"], "final_distance": end["distance"],
        "initial_slack": start["slack"], "final_slack": end["slack"],
        "initial_feasibility": ("over_budget" if start["slack"] is not None and start["slack"] < 0 else start["physical"]),
        "first_budget_loss": loss_budget, "first_physical_loss": loss_physical,
        "last_progress_step": last_progress, "trailing_no_progress": end["turns_since_progress"],
        "longest_no_progress": max(s["turns_since_progress"] for s in samples),
        "voluntary_exit": outcome["ending"] == "leave"}
    dump(folder/"solver_analysis.json", {"states": samples, "optimal_reference_positions": reference,
                                         "initial_reference_actions": witness})
    dump(folder/"metrics.json", metrics)
    dump(folder/"replay.json", {"validated": True, "transitions": n, "requests": len(calls),
                                "ending": outcome["ending"], "replay_source": "manifest + ordered transition log"})
    return metrics
