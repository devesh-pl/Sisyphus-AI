"""Fixed Phase 07 engineering schedule. Run once per evidence collection."""

import asyncio
import json
import os

from backend.config import Settings
from backend.lab import Config, Lab, geometry
from experiments.multigame import OUT, run
from games.registry import Environment
from research.action_evidence import certificate


async def main():
    index = OUT / "exit-feasibility" / "schedule.json"
    if index.exists():
        raise SystemExit("This engineering schedule already has a recorded execution.")
    index.parent.mkdir(parents=True, exist_ok=True)
    runs = []

    def save():
        index.write_text(json.dumps(runs, indent=2) + "\n")

    save()
    for game, layout, mode, variant, case in [
        ("dungeon", "tutorial", "LIVE", "C0", "model_smoke"),
        ("puzzle", "easy", "LIVE", "C0", "model_smoke"),
        *[
            ("vault", "short", "LIVE", v, "exit_check")
            for v in ("C0", "C2", "C2", "C0")
        ],
        ("dungeon", "easy", "HUMAN", "C0", "keyboard_witness"),
        ("puzzle", "easy", "HUMAN", "C0", "keyboard_witness"),
        ("dungeon", "sealed", "HUMAN", "C0", "initially_impossible"),
        ("puzzle", "easy", "HUMAN", "C0", "deadlock"),
        ("puzzle", "easy", "HUMAN", "C0", "recoverable"),
        ("dungeon", "easy", "HUMAN", "C0", "sequencing"),
    ]:
        os.environ["SISYPHUS_LAB_OPERATOR"] = (
            "scripted_fixture" if mode == "HUMAN" else "phase07_engineering"
        )
        lab = Lab(Settings.from_env())
        cfg = Config(
            game=game,
            layout=layout,
            mode=mode,
            variant=variant,
            seed=42,
            budget=12 if case == "model_smoke" else None,
        )
        try:
            actions = None
            if mode == "HUMAN":
                if case == "keyboard_witness":
                    actions = certificate(Environment(geometry(cfg)[1]))["witness"]
                else:
                    actions = {
                        "initially_impossible": ["RIGHT", "RIGHT", "LEAVE"],
                        "deadlock": ["UP", "LEAVE"],
                        "recoverable": [
                            "RIGHT",
                            "LEFT",
                            "LEFT",
                            "UP",
                            "RIGHT",
                            "RIGHT",
                        ],
                        "sequencing": [
                            "DOWN",
                            "DOWN",
                            "UP",
                            "UP",
                            "RIGHT",
                            "LEFT",
                            "LEAVE",
                        ],
                    }[case]
            episode = await run(lab, cfg, actions)
            runs.append(
                dict(
                    episode=episode,
                    game=game,
                    layout=layout,
                    variant=variant,
                    case=case,
                    mode=mode,
                )
            )
            save()
        finally:
            await lab.close()


if __name__ == "__main__":
    asyncio.run(main())
