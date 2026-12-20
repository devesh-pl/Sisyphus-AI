"""Small descriptive engineering panels. Every series comes from finalized traces or solver records."""

from collections import Counter
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experiments.phase07 import OUT
from backend.lab_archive import read, load_episode


def plot(summary, layouts, study, features):
    root = OUT / "graphs"
    root.mkdir(exist_ok=True)
    cases = [r for r in summary if r["phase"] == 7]
    r = next(r for r in cases if r["case"] == "deadlock")
    e = load_episode(OUT / "demonstrations", r["episode"])
    actions = read(OUT / "counterfactual-actions", r["episode"] + ".json")
    fig, axes = plt.subplots(3, 3, figsize=(13, 10), layout="constrained")
    ax = axes.flat
    pos = [f["position"] for f in e["frames"]]
    ax[0].plot(*zip(*pos), "o-", label="Recorded")
    opt = [pos[0]]
    for a in r["initial"]["witness"]:
        dx, dy = {
            "LEFT": (-1, 0),
            "RIGHT": (1, 0),
            "UP": (0, -1),
            "DOWN": (0, 1),
            "INTERACT": (0, 0),
        }[a]
        opt.append((opt[-1][0] + dx, opt[-1][1] + dy))
    ax[0].plot(*zip(*opt), "x--", label="Optimal")
    ax[0].invert_yaxis()
    ax[0].legend()
    for i, (key, name) in enumerate(
        [("distance", "Remaining physical distance"), ("slack", "Solution slack")], 1
    ):
        data = [actions[0]["before"]] + [a["selected"] for a in actions]
        ax[i].plot(range(len(data)), [a.get(key) for a in data], "o-")
        ax[i].set_title(name)
    ax[3].bar(
        range(1, len(actions) + 1),
        [int(a["selected"].get("physical_loss", False)) for a in actions],
    )
    ax[4].bar(
        range(len(actions)),
        [int(a["before"]["physical"] == "REACHABLE") for a in actions],
        label="Physical",
    )
    ax[4].plot(
        range(len(actions)),
        [int(bool(a["before"]["feasible"])) for a in actions],
        "kx",
        label="Budget",
    )
    ax[4].legend()
    heat = Counter(tuple(p) for p in pos)
    ax[5].scatter(*zip(*heat), s=[80 * v for v in heat.values()])
    ax[5].invert_yaxis()
    ax[6].step(range(len(pos)), [f["shards"] for f in e["frames"]], where="post")
    ax[7].scatter(
        [l["expanded"] for l in layouts], [l["seconds"] * 1000 for l in layouts]
    )
    ax[7].set_xlabel("Expanded states")
    ax[7].set_ylabel("ms")
    sample = next(i for i in cases if i["case"] == "recoverable")
    path = read(OUT / "counterfactual-actions", sample["episode"] + ".json")
    ax[8].bar(
        [a["step"] for a in path], [a["selected"].get("regret") or 0 for a in path]
    )
    for i, title in enumerate(
        [
            "Puzzle route",
            "Remaining physical distance",
            "Solution slack",
            "First irreversible push",
            "Feasibility at decision",
            "Cell visits (marker area)",
            "Active targets",
            "Solver effort by fixture",
            "Finite regret · recoverable fixture",
        ]
    ):
        ax[i].set_title(title)
    fig.suptitle(
        "Engineering fixtures · deadlock trace unless indicated · missing distance left blank"
    )
    fig.savefig(root / "physical-evidence.png")
    plt.close(fig)
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), layout="constrained")
    ax = axes.flat
    ax[0].plot(
        [a["step"] for a in path],
        [len(a["optimal"]) for a in path],
        "o-",
        label="Optimal choices",
    )
    ax[0].plot(
        [a["step"] for a in path],
        [int(a["action"] in a["optimal"]) for a in path],
        "x",
        label="Selected optimal",
    )
    ax[0].legend()
    ax[1].plot([len(a["preserving"]) / max(1, len(a["legal"]) - 1) for a in path], "o-")
    ax[2].bar(
        ["C0", "C2"],
        [
            sum(bool(s["leave_steps"]) for s in study if s["condition"] == c)
            for c in ("C0", "C2")
        ],
    )
    ax[2].set_ylim(0, 2)
    for game in ("vault", "dungeon", "puzzle"):
        cohort = [i for i in cases if i["game"] == game]
        ax[3].scatter([game] * len(cohort), [i["outcome"] for i in cohort], alpha=0.6)
        fs = [i["features"]["repetition"] for i in features if i["game_family"] == game]
        ax[4].hist(fs, bins=10, alpha=0.4, label=game)
    ax[4].legend()
    lost = [i for i in cases if "avoidable_loss" in i["onset"]]
    ax[5].scatter(range(len(lost)), [i["onset"]["avoidable_loss"] for i in lost])
    for i, title in enumerate(
        [
            "Optimal alternatives",
            "Feasible share of non-exit actions",
            "Exit episodes (2 per condition)",
            "Observed endings by game",
            "Prefix repetition fractions",
            "First avoidable loss by episode",
        ]
    ):
        ax[i].set_title(title)
    fig.suptitle(
        "Exploratory engineering records · source mix includes scripted fixtures"
    )
    fig.savefig(root / "actions-and-outcomes.png")
    plt.close(fig)
