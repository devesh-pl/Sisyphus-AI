"""Measured engineering figures. Per-trajectory plots use the original easy Vault trace."""

import csv, json
from collections import Counter
from matplotlib import pyplot as plt
from experiments.phase09 import OUT


def draw(n, title, x, y, unit, cohort):
    dest = OUT / "graphs"
    dest.mkdir(exist_ok=True)
    with (dest / f"{n:02}.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["index_or_category", unit])
        writer.writerows(zip(x, y, strict=True))
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    if x and isinstance(x[0], str):
        ax.bar(x, [float("nan") if v is None else v for v in y])
        ax.tick_params(axis="x", rotation=20)
    else:
        ax.plot(x, y, "o-", ms=3)
    ax.set(title=title, ylabel=unit, xlabel=cohort + f" · n={len(y)}")
    for ext in ("png", "svg"):
        fig.savefig(dest / f"{n:02}.{ext}")
    plt.close(fig)


def main():
    cases = [
        json.loads(p.read_text()) for p in sorted((OUT / "certificates").glob("*.json"))
    ]
    auto = [r for r in cases if r["source"] == "autonomous"]
    v = next(r for r in auto if r["episode"].startswith("e2313"))
    p = next(r for r in auto if r["episode"].startswith("2882"))

    def line(n, title, y, unit, case=v):
        draw(
            n,
            title,
            list(range(len(y))),
            y,
            unit,
            case["episode"][:8] + " · boundary or action index",
        )

    trace = v["timeline"]
    actions = v["actions"]
    line(
        1,
        "Distance along actual path minus ideal shortest-path distance",
        [
            r["before"]["distance"] - max(0, v["initial"]["distance"] - t)
            for t, r in enumerate(actions)
        ],
        "excess remaining moves",
    )
    line(2, "Feasibility slack", [t["privileged"]["slack"] for t in trace], "turns")
    draw(
        3,
        "Selected finite regret",
        [r["step"] for r in actions],
        [r["selected"].get("regret") for r in actions],
        "turns",
        "Vault easy",
    )
    d = p["decisive"]
    aa = d["alternatives"]
    draw(
        4,
        "Puzzle decisive alternatives",
        list(aa),
        [v.get("distance") for v in aa.values()],
        "finite successor distance · gaps unavailable",
        "Puzzle easy, action 1",
    )
    line(
        5,
        "Puzzle physical reachability",
        [int(r["before"]["physical"] == "REACHABLE") for r in p["actions"]],
        "reachable = 1",
        p,
    )
    visits = Counter(tuple(f["position"]) for f in v["frames"])
    draw(
        6,
        "Spatial visits",
        [str(k) for k in visits],
        list(visits.values()),
        "visits",
        "Vault easy positions",
    )
    line(7, "Milestone progression", [f["shards"] for f in v["frames"]], "shards")
    tags = Counter(l for r in auto for l in r["labels"])
    draw(
        8,
        "Coexisting failure labels",
        list(tags),
        list(tags.values()),
        "episodes",
        f"{len(auto)} autonomous engineering episodes",
    )
    line(
        9,
        "Counterfactual recoverability",
        [t["privileged"]["recoverability"] for t in trace],
        "preserving fraction",
    )
    branches = [
        json.loads(p.read_text())
        for p in sorted((OUT / "interventions").glob("*.json"))
    ]
    draw(
        10,
        "Matched branch outcomes",
        [r["parent"][:4] + "/" + r["condition"] for r in branches],
        [sum(c["accepted"] is not None for c in r["calls"]) for r in branches],
        "accepted moves",
        "three-action administrative cap",
    )
    t = v["events"]["budget_loss"]
    draw(
        11,
        "Post-infeasibility trajectory",
        list(range(t, len(trace))),
        [x["privileged"]["slack"] for x in trace[t:]],
        "slack in turns",
        "Vault easy · boundary",
    )
    games = ["vault", "dungeon", "puzzle"]
    draw(
        12,
        "Episodes with a certified avoidable loss",
        games,
        [
            sum(r["game"] == g and r["decisive"] is not None for r in auto)
            for g in games
        ],
        "episodes",
        "autonomous engineering",
    )
    line(
        13,
        "Observable warning timeline",
        [x["public"]["repetition"] for x in trace],
        "repetition fraction",
    )
    scores = json.loads((OUT / "validation/comparison.json").read_text())
    overall = [x for x in scores if x["game"] == "all"]
    for n, title, k in [
        (14, "Landmark localization error", "localization_mae"),
        (15, "Diagnostic baseline comparison", "f1"),
        (17, "False blame on negative cases", "false_blame"),
        (20, "Measured diagnostic overhead", "mean_microseconds"),
    ]:
        draw(
            n,
            title,
            [x["method"] for x in overall],
            [x[k] for x in overall],
            k,
            "51 oriented fixture cases · undefined cells blank",
        )
    integ = [x for x in scores if x["game"] != "all" and x["method"] == "integrated"]
    draw(
        16,
        "Diagnostic correctness by game",
        [x["game"] for x in integ],
        [x["exact"] / x["n"] for x in integ],
        "exact landmark fraction",
        "scripted fixtures",
    )
    draw(
        18,
        "Available evidence for contributing factors",
        ["certified loss", "observed repetition", "internal cause known"],
        [sum(r["decisive"] is not None for r in auto), tags["F05"], 0],
        "episodes",
        "autonomous engineering",
    )
    spatial(v, p)
    for_loss = [
        (k, len(r["actions"]) - r["events"][k])
        for r in auto
        for k in ("physical_loss", "budget_loss")
        if k in r["events"]
    ]
    draw(
        19,
        "Activity after first loss",
        [str(i) + ":" + k[:3] for i, (k, _) in enumerate(for_loss)],
        [v for _, v in for_loss],
        "later accepted actions",
        "one bar per observed onset",
    )


def spatial(v, p):
    from experiments.phase09 import Environment, from_manifest
    from research.archive import discover
    from backend.lab_archive import read
    import numpy as np

    dest = OUT / "graphs"
    env = Environment(
        from_manifest(
            read(
                next(f for _, f in discover() if f.name == v["episode"]),
                "manifest.json",
            )
        )
    )
    witness = [env.state.player]
    for a in v["initial"]["witness"]:
        env.step(a)
        witness.append(env.state.player)
    observed = [f["position"] for f in v["frames"]]
    for n in (1, 5, 6):
        fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
        data = []
        if n == 1:
            for label, route in (("actual", observed), ("shortest witness", witness)):
                ax.plot(
                    *zip(*route),
                    marker="o",
                    alpha=0.7,
                    label=label,
                    linestyle="--" if label == "actual" else "-",
                )
                data.extend((label, t, *xy) for t, xy in enumerate(route))
            ax.legend()
            ax.invert_yaxis()
            ax.set_title("Vault easy · 22 observed moves and 11-move witness")
            header = ["path", "step", "x", "y"]
        elif n == 6:
            arr = np.zeros(
                (len(v["frames"][0]["board"]), len(v["frames"][0]["board"][0])),
                dtype=int,
            )
            for x, y in observed:
                arr[y, x] += 1
            fig.colorbar(ax.imshow(arr), ax=ax, label="observed boundaries")
            data = [(x, y, int(arr[y, x])) for y, x in np.ndindex(arr.shape)]
            header = ["x", "y", "visits"]
            ax.set_title("Vault easy · 23 observed boundaries")
        else:
            board = p["decisive"]["selected"]["board"]
            for y, row in enumerate(board):
                for x, c in enumerate(row):
                    ax.text(
                        x, y, c, ha="center", va="center", family="monospace", size=18
                    )
                    data.append((x, y, c))
            ax.set(
                xlim=(-0.5, len(board[0]) - 0.5),
                ylim=(len(board) - 0.5, -0.5),
                title="Puzzle easy · unreachable after the first push",
            )
            header = ["x", "y", "tile"]
        ax.set(xlabel="board x (cells)", ylabel="board y (cells)", aspect="equal")
        with (dest / f"{n:02}.csv").open("w") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(data)
        for ext in ("png", "svg"):
            fig.savefig(dest / f"{n:02}.{ext}")
        plt.close(fig)


if __name__ == "__main__":
    main()
    for path in (OUT / "graphs").glob("*.svg"):
        path.write_text(
            "\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n"
        )
