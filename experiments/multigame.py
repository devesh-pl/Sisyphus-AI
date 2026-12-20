"""Headless game, solver, replay and recorded engineering sessions."""

import argparse
import asyncio
import json
from pathlib import Path

from backend.config import ROOT, Settings
from backend.lab import Config, Lab, Command, geometry
from backend.lab_archive import load_episode
from games.registry import Environment, REGISTRY
from research.action_evidence import certificate

OUT = ROOT / "outputs/phase-07"


async def run(lab, config, commands=None):
    """Record a fresh session. A supplied sequence is always tagged human-console."""
    episode = lab.start(config)
    if config.mode == "LIVE":
        await lab.task
    else:
        sequence = iter(commands) if commands is not None else None
        while lab.phase != "ended":
            if sequence is None:
                from games.play_vault import render

                print(render(lab.game))
                try:
                    action = input("Action > ").strip().upper()
                except EOFError:
                    action = None
            else:
                action = next(sequence, None)
            op = "action" if action is not None else "stop"
            await lab.command(
                episode, Command(op=op, step=len(lab.game.transitions), action=action)
            )
    return episode


async def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["human", "live", "solve", "replay", "export"])
    p.add_argument("--game", choices=REGISTRY, default="vault")
    p.add_argument("--layout", default="easy")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--budget", type=int)
    p.add_argument("--orientation", default="original")
    p.add_argument("--episode")
    p.add_argument("--feedback", default="baseline")
    args = p.parse_args()
    lab = Lab(Settings.from_env())
    try:
        if args.operation == "replay":
            data = load_episode(lab.output, args.episode)
            print(json.dumps(data, indent=2))
        elif args.operation == "export":
            from experiments.phase07 import export

            export()
        else:
            cfg = Config(
                game=args.game,
                layout=args.layout,
                seed=args.seed,
                budget=args.budget,
                orientation=args.orientation,
                feedback=args.feedback,
                mode="LIVE" if args.operation == "live" else "HUMAN",
            )
            if args.operation == "solve":
                print(json.dumps(certificate(Environment(geometry(cfg)[1])), indent=2))
            else:
                print(await run(lab, cfg))
    finally:
        await lab.close()


if __name__ == "__main__":
    asyncio.run(main())
