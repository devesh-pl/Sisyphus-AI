"""Six local engineering runs, paired by layout. Resume only unstarted cells."""

import asyncio
import json
import os
from backend.config import ROOT, Settings
from backend.lab import Config, Lab
from experiments.multigame import run

OUT = ROOT / "outputs/phase-08/dungeon-smoke"


async def main():
    """One resident Qwen process and independent game histories, with a twelve-action cap."""
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ["SISYPHUS_LAB_OPERATOR"] = "phase08_engineering"
    lab = Lab(Settings(database=ROOT / "data/phase08-smoke.sqlite3"), output=OUT)
    try:
        for layout in ("tutorial", "easy", "intermediate"):
            for policy in ("vocabulary-v1", "legal-mask-v1"):
                previous = [
                    p.parent
                    for p in OUT.glob("*/manifest.json")
                    if (m := json.loads(p.read_text()))["layout"] == layout
                    and m["generation_policy"] == policy
                ]
                if previous:
                    if (
                        len(previous) != 1
                        or not (previous[0] / "metrics.json").exists()
                    ):
                        raise RuntimeError(f"Incomplete or duplicate cell: {previous}")
                    continue
                await run(
                    lab,
                    Config(
                        game="dungeon",
                        layout=layout,
                        budget=12,
                        generation_policy=policy,
                    ),
                )
    finally:
        await lab.close()


if __name__ == "__main__":
    asyncio.run(main())
