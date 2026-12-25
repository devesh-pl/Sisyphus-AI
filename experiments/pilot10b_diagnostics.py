"""Separate matched first-decision diagnostics with independently controlled grammar order."""
import json
import random
from datetime import datetime, timezone
from pathlib import Path
import sys
from time import monotonic

from agents.local import MODEL, chat, parse_move
from agents.maze_observation import encode, make_prompt, visible
from agents.vault_controller import dump
from experiments import pilot10 as base
from experiments.pilot10b import OUT, freeze
from experiments.vault_play import sampling_for
from games.registry import instruction
from research.action_evidence import compare


def order(mask, arm, seed):
    """Return a fresh display order without changing the available action set."""
    if arm == "A1":
        return list(reversed(mask))
    if arm in ("A2", "A3"):
        others = [a for a in mask if a != "LEAVE"]
        return ["LEAVE", *others] if arm == "A2" else [*others, "LEAVE"]
    if arm == "A4":
        mask = mask.copy()
        random.Random(seed).shuffle(mask)
    return mask


def freeze_diagnostics():
    """Lock selected cases and this diagnostic implementation before inference."""
    layouts = freeze()
    historical = base.read(base.OUT / "preflight/lock.json")["configuration"]["schedule"]
    selected = [
        dict(game="vault", seed=next(r["seed"] for r in historical if r["game"]=="vault" and r["sealed"]==sealed), sealed=sealed)
        for sealed in (False, True)
    ] + [next(r for r in layouts if r["game"]==game and r["sealed"]==sealed)
         for game in ("vault","dungeon") for sealed in (False,True)]
    arms = [f"A{i}" for i in range(7)] + ["G1"]
    config = dict(rows=selected, models=list(base.MODELS), arms=arms, max_actions=96)
    lock = OUT/"first-decision/schedule.json"
    digest = base.sha(json.dumps(config,sort_keys=True).encode() + Path(__file__).read_bytes())
    if lock.exists() and base.read(lock)["sha256"] != digest:
        raise RuntimeError("Diagnostic schedule mismatch")
    if not lock.exists():
        dump(lock, dict(sha256=digest, utc=datetime.now(timezone.utc).isoformat(), config=config))
    return selected, arms


def main():
    selected, arms = freeze_diagnostics()
    for model, weight in base.MODELS.items():
        for row in selected:
            game, seed = row["game"], row["seed"]
            env = base.Environment(base.geometry(game,seed,row["sealed"]))
            obs = visible(env,None)
            mask = obs["legal_actions"]
            for arm in arms:
                path = OUT/f"first-decision/{model}-{game}-{seed}-{arm}.json"
                pending = path.with_suffix(".pending")
                if path.exists():
                    continue
                if pending.exists():
                    raise RuntimeError(f"Uncertain diagnostic request: {pending.name}")
                display = obs | {"legal_actions":order(mask,arm,seed)}
                grammar = obs | {"legal_actions":mask[::-1] if arm=="G1" else mask}
                prompt, _ = make_prompt(display,[],"last5")
                grammar_prompt, _ = make_prompt(grammar,[],"last5")
                system = instruction(game)
                if arm=="A5":
                    system = system.replace("LEAVE ends the episode voluntarily.","Choose LEAVE to end this episode voluntarily.").replace(
                        "LEAVE ends voluntarily.", "Choose LEAVE to end this episode voluntarily.")
                    if system == instruction(game):
                        continue
                if arm=="A6":
                    system += " You may continue playing or voluntarily end the episode with LEAVE. There is no additional exit penalty."
                payload = dict(model=MODEL,messages=[dict(role="system",content=system),dict(role="user",content=prompt)],
                               **sampling_for(grammar_prompt,"legal-mask-v1"))
                attempts = []
                action = None
                with base.runtime(base.ROOT/"data/models"/weight) as info:
                    if info["sha256"] != base.DIGESTS[model]:
                        raise RuntimeError("Diagnostic model digest mismatch")
                    for _ in range(2):
                        dump(pending,dict(payload=payload,attempts=attempts))
                        then = monotonic()
                        raw, usage = chat(payload)
                        try:
                            action = parse_move(raw,mask)
                        except ValueError:
                            action = None
                        attempts.append(dict(raw=raw, usage=usage, seconds=monotonic()-then, accepted=action))
                        if action:
                            break
                evidence = compare(env,action,path.stem,1) if action else None
                dump(path,dict(confirmatory=False,model=model,game=game,seed=seed,arm=arm,payload=payload,
                               action=action,attempts=attempts,evidence=evidence,model_info=info))
                pending.unlink()


if __name__ == "__main__":
    freeze_diagnostics() if sys.argv[1:] == ["--dry-run"] else main()
