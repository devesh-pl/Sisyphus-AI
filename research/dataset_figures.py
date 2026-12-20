"""Fourteen descriptive distributions with source-specific counts and denominators."""

from collections import Counter, defaultdict
import csv
from research.archive import OUT
from research.dataset import rows, tabulate

NAMES = [
    "Episodes by game",
    "Episode endings",
    "Accepted actions and model calls",
    "Invalid replies per episode",
    "Repeated-state fraction at ending",
    "First finite budget loss",
    "First physical loss",
    "Selected action regret",
    "Feasibility-preserving action ratio",
    "Optimal action selection",
    "Positive target prevalence",
    "Metadata availability",
    "Available game and model cells",
    "Technical termination",
]


def band(value):
    if value is None:
        return "Unavailable"
    if value == 0 or value == 1:
        return str(int(value))
    return "(0, 0.5]" if value <= 0.5 else "(0.5, 1)"


def generate(db):
    """Write one PNG and its exact plotted table per question. Rates show numerator/denominator."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    episodes, balance = tabulate(db)
    episodes = {e["id"]: e for e in episodes}
    data = [defaultdict(lambda: [0, 0]) for _ in NAMES]

    def add(index, source, category, value=1, denominator=1):
        cell = data[index - 1][(source, str(category))]
        cell[0] += value
        cell[1] += denominator

    for e in episodes.values():
        src = e["source"]
        add(1, src, e["game"])
        add(2, src, e["outcome"])
        add(3, src, "Actions", e["actions"])
        add(3, src, "Calls", e["calls"])
        add(4, src, e["invalid"])
        add(13, src, e["game"] + " / " + (e["model_family"] or "keyboard"))
        add(14, src, e["game"], int(e["outcome"] == "technical_failure"))
        for k in (
            "model_digest",
            "software_commit",
            "prompt_version",
            "runtime",
            "condition",
            "parent",
            "prefix",
        ):
            add(12, src, k, int(e[k] is None))
        add(12, src, "confirmatory excluded", 1)
    for r in rows(db, "observable_features"):
        e = episodes[r["episode"]]
        if r["boundary"] == e["actions"]:
            add(5, e["source"], band(r["repetition"]))
    for r in rows(db, "solver_evaluations"):
        e = episodes[r["episode"]]
        src = e["source"]
        if r["boundary"] == 0:
            for idx, k in [(6, "first_budget_loss"), (7, "first_physical_loss")]:
                add(idx, src, r[k] if r[k] is not None else "No observed loss")
        if r["boundary"] < e["actions"]:
            add(8, src, r["regret"] if r["regret"] is not None else "Undefined")
            add(9, src, band(r["fpar"]))
            if r["optimal_selected"] is not None:
                add(10, src, e["game"], int(r["optimal_selected"]))
    for b in balance:
        add(
            11,
            b["source"],
            f"{b['target']} / {b['horizon']}",
            b["positive"],
            b["positive"] + b["negative"] + b["competing"],
        )
    dest = OUT / "graphs"
    dest.mkdir(exist_ok=True)
    for i, (name, values) in enumerate(zip(NAMES, data), 1):
        rate = i in (10, 11, 12, 14)
        totals = Counter()
        for (src, _), (numer, _) in values.items():
            totals[src] += numer
        fig, axes = plt.subplots(
            1, 3, figsize=(14, 8.8 if i == 11 else 4.8), layout="constrained"
        )
        with (dest / f"{i:02}.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(
                ["source", "category", "numerator", "denominator", "plotted_value"]
            )
            for ax, src, color in zip(
                axes,
                sorted({e["source"] for e in episodes.values()}),
                ["#257675", "#5759a6", "#b86134"],
            ):
                entries = sorted(
                    (k, n, d) for (s, k), (n, d) in values.items() if s == src
                )
                if i == 11:
                    entries.sort(key=lambda cell: tuple(int(s.strip().lstrip("T")) for s in cell[0].split("/")))
                for j, (k, n, d) in enumerate(entries):
                    den = d if rate or i == 3 else totals[src]
                    value = n / d if rate and d else None if rate else n
                    writer.writerow([src, k, n, den, value])
                    ax.barh(j, value or 0, color=color)
                    ax.text(
                        value or 0,
                        j,
                        "  " + (f"{n}/{den}" if den else "n/a"),
                        va="center",
                        fontsize=7,
                    )
                ax.set_yticks(
                    range(len(entries)), [k for k, _, _ in entries], fontsize=8
                )
                ax.invert_yaxis()
                ax.set_title(src.replace("_", " "), fontsize=11)
                ax.set_xlabel("Fraction" if rate else "Count")
                ax.margins(x=0.28)
                if rate:
                    ax.set_xlim(0, 1.3)
                ax.spines[["top", "right"]].set_visible(False)
        fig.suptitle(name + " · engineering archive")
        fig.savefig(dest / f"{i:02}.png", dpi=125)
        plt.close(fig)
