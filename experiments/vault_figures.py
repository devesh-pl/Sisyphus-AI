"""Generate the eight Phase 04 engineering panels from a finalized, verified episode."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from experiments.vault_analysis import records


def plot_episode(folder: Path):
    """Write one PNG and underlying step CSV. Reference positions come only from offline BFS."""
    def read(name):
        return json.loads((folder/f"{name}.json").read_text())

    manifest, analysis, metrics = read("manifest"), read("solver_analysis"), read("metrics")
    rows = analysis["states"]
    calls = records(folder, "decisions")
    transitions = records(folder, "transitions")
    fig, axes = plt.subplots(4, 2, figsize=(12, 13), layout="constrained")
    panels = axes.ravel()
    fig.suptitle(f"Vault Maze   /   {manifest['layout']} · {manifest['orientation']}\n"
                 f"{manifest['model']['file']}    |    {folder.name}", fontsize=13)
    steps = [s["step"] for s in rows]
    path = [s["position"] for s in rows]
    reference = analysis["optimal_reference_positions"]
    loss = metrics["first_budget_loss"]
    for idx, title in enumerate(("Model movement", "Model and shortest physical route")):
        ax = panels[idx]
        for y, line in enumerate(manifest["rows"]):
            for x, tile in enumerate(line):
                if tile == "#":
                    ax.add_patch(plt.Rectangle((x-.5,y-.5),1,1,color="#dbdfe0"))
                elif tile in "*DG":
                    ax.text(x, y-.18, tile, ha="center", fontsize=9)
        if idx and reference:
            ax.plot(*zip(*reference), color="#c97228", linewidth=5, alpha=.6, label="BFS reference")
        ax.plot(*zip(*path), ".-", color="#185b73", label="Model positions")
        ax.scatter(*path[0], marker="o", facecolors="none", edgecolors="black", s=85, label="Start")
        ax.scatter(*path[-1], marker="x", color="#992d47", s=60, label="End")
        ax.set(xlabel="Column x", ylabel="Row y", title=title,
               xlim=(-.5,len(manifest["rows"][0])-.5), ylim=(len(manifest["rows"])-.5,-.5))
        ax.set_aspect("equal")
        ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(.5,-.23), ncol=4)
        if idx and reference is None:
            ax.text(.01,.02,"No verified reference route", transform=ax.transAxes, fontsize=8)
    for ax, key, title, units in (
            (panels[2],"distance","Remaining physical distance","Actions"),
            (panels[3],"slack","Remaining solution slack","Turns minus required actions"),
            (panels[4],"visits_to_state","Visits to current physical state","Cumulative visits")):
        values = [s[key] for s in rows]
        ax.set(title=title, xlabel="Environment step", ylabel=units)
        if any(v is not None for v in values):
            ax.plot(steps,values,"o-",ms=3,color="#185b73")
        else:
            ax.text(.5,.5,rows[0]["physical"],ha="center",transform=ax.transAxes)
        if loss is not None:
            ax.axvline(loss, color="#992d47", ls=":", label="First budget loss")
            ax.legend(fontsize=8)
    counts = metrics["action_counts"]
    panels[5].bar(list(counts),list(counts.values()),color="#185b73")
    panels[5].set(title="Executed actions",xlabel="Game action",ylabel="Count")
    for status, marker in (("valid","o"),("invalid","x"),("transport_error","^")):
        subset = [c for c in calls if c["status"] == status]
        if subset:
            panels[6].scatter([c["step"] for c in subset],[c["seconds"] for c in subset],
                              label=status,marker=marker)
    if calls:
        panels[6].legend(fontsize=8)
    panels[6].set(title="Decision latency per call, including retries",xlabel="Requested step",ylabel="Seconds")
    progress = [s["shards"]+int(s["door_open"])+int(s["victory"]) for s in rows]
    panels[7].step(steps,progress,where="post",color="#185b73")
    panels[7].set(title="Verified progress",xlabel="Environment step",ylabel="Milestones completed")
    for ax in panels:
        ax.spines[["top","right"]].set_visible(False)
        if ax != panels[5]:
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    fig.savefig(folder/"engineering.png",dpi=130)
    plt.close(fig)
    with (folder/"figure_data.csv").open("w",newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["step","x","y","action","physical","distance","slack","visits","milestones",
                         "decision_or_retry_seconds"])
        for t,s in enumerate(rows):
            writer.writerow([t,*s["position"],transitions[t-1]["action"] if t else "",s["physical"],
                             s["distance"],s["slack"],s["visits_to_state"],progress[t],
                             json.dumps([c["seconds"] for c in calls if c["step"] == t])])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders",nargs="+",type=Path)
    for folder in parser.parse_args().folders:
        plot_episode(folder)
