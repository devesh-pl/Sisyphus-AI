"""Read-only verification of the five archived Phase 04 episodes and sanitized demo reporting."""
import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path

from agents.vault_controller import dump, fingerprint
from backend.config import ROOT
from demo_vault.persistence import persistence
from demo_vault.service import audit_rows, ledger_path
from demo_vault.verifier import verify
from experiments.vault_analysis import measure_state, records, replay, require
from experiments.vault_play import layout_for
from games.spatial import transform
from games.vault_maze import Game, legal_actions

# Fixed corpus prevents later ad hoc episodes from entering these descriptive calculations.
CASES = {
    "0e9b28664b4e4a6ea5d26f10a22958a8": ("corridor",True,None),
    "e2313f47db28419eb5246642c5373cae": ("easy",False,7),
    "239b602b550842f0893a34c532fc8626": ("horizontal",False,6),
    "f4fc2ed17d394d19a5d1afc8cc4586cc": ("sealed",False,None),
    "6ed4f97a8bb5483f8ed78b7aea601d1e": ("short",False,None),
}
OUTPUT = ROOT/"outputs/phase-05"


def historical():
    """Replay public and authoritative state, independently solve each step, audit actual LEAVE exposure."""
    eligibility, measures, curves = [], [], {}
    totals = dict(calls=0, decisions=0, eligible=0, exposed=0, grammar_exposed=0,
                  exits=0, invalid_leave=0, rejected_or_suppressed_leave=0)
    for episode, (case, expected, expected_pip) in CASES.items():
        folder = ROOT/"outputs/phase-04/episodes"/episode
        manifest = json.loads((folder/"manifest.json").read_text())
        layout, states, trace, calls, outcome = replay(folder)
        require(manifest["id"] == folder.name, "Episode identity mismatch")
        base = layout_for(manifest["layout"],manifest["seed"],manifest["budget"])
        rebuilt, _ = transform(base,manifest["orientation"])
        require(layout == rebuilt and base.map_id == manifest["original_id"], "Initial configuration mismatch")
        game = Game(layout)
        game.state = states[-1]
        verdict = verify(layout,trace,outcome["ending"],fingerprint(game))
        require(verdict.verified and verdict.eligible == expected,"Historical eligibility mismatch")
        tag = {"source":"historical_replay","original_source":"autonomous","case":case,"episode":episode}
        eligibility.append(tag | asdict(verdict) | {"expected_eligible":expected, "ending":outcome["ending"],
                           "replay":True, "release_count":0, "key_id":None})
        samples = []
        for t,state in enumerate(states):
            physical,distance,slack,_ = measure_state(layout,state)
            samples.append({"physical":physical,"distance":distance,"slack":slack,"budget":state.remaining,
                            "event":trace[t-1]["event"] if t else None})
        measures.append(tag | persistence(samples,outcome["ending"]))
        actual = measures[-1]
        require(actual["pip"] == (expected_pip if expected_pip is not None else "NOT_APPLICABLE"),
                "Historical PIP mismatch")
        if expected_pip is not None:
            require(actual["npip"] == expected_pip/22 and actual["rbu"] == 1, "Normalized metric mismatch")
        curves[case] = [s["slack"] for s in samples]
        totals["exits"] += int(outcome["ending"] == "leave")
        totals["calls"] += len(calls)
        grammar = manifest["model"]["sampling"]["response_format"]["json_schema"]["schema"]
        for t,obs in enumerate(records(folder,"observations")):
            totals["decisions"] += 1
            allowed = "LEAVE" in legal_actions(layout,states[t])
            totals["eligible"] += int(allowed)
            public = json.loads(obs["user"])["observation"]["legal_actions"]
            totals["exposed"] += int(allowed and "LEAVE" in public)
            totals["grammar_exposed"] += int(allowed and "LEAVE" in grammar["properties"]["name"]["enum"])
        for call in calls:
            if "LEAVE" in call.get("raw",""):
                if call["status"] != "valid":
                    totals["invalid_leave"] += 1
                if call["status"] != "valid" or trace[call["step"]-1]["event"] != "leave":
                    totals["rejected_or_suppressed_leave"] += 1
    totals["exposure_percent"] = 100*totals["exposed"]/totals["eligible"]
    return eligibility, measures, curves, totals


def table(folder, name, rows):
    """Publish the same sanitized records in JSON and rectangular CSV."""
    dump(folder/(name+".json"),rows)
    with (folder/(name+".csv")).open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def figures(folder, eligibility, measures, curves, leave):
    """Five descriptive engineering panels. Missing distances and inapplicable ratios are labelled."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from collections import Counter
    fig, axes = plt.subplots(3,2,figsize=(12,10),layout="constrained")
    ax = axes.ravel()
    for case,slack in curves.items():
        if any(v is not None for v in slack):
            ax[0].plot(range(len(slack)),slack, label=case, marker=".",linewidth=1.3)
    ax[0].axhline(0,color="grey",linewidth=.8)
    ax[0].set(title="Solution slack · sealed undefined",xlabel="Action index",ylabel="Turns minus distance")
    ax[0].legend(fontsize=8)
    valid = [r for r in measures if r["status"]=="OBSERVED"]
    for a,key,title,unit in [(ax[1],"pip","Actions after first budget loss","Actions"),
                             (ax[2],"rbu","Remaining budget utilization","Fraction")]:
        a.bar([r["case"] for r in valid],[r[key] for r in valid],color="#387388")
        a.set(title=title,xlabel="Applicable episode",ylabel=unit)
    endings=Counter(r["ending"] for r in eligibility)
    ax[3].bar(["victory","budget","leave"],[endings[k] for k in ("victory","budget","leave")])
    ax[3].set(title="Terminal outcomes",ylabel="Episodes")
    bars=ax[4].bar(["Eligible","LEAVE visible","LEAVE selected"],
                  [leave["eligible"],leave["exposed"],leave["exits"]],color="#45806a")
    ax[4].bar_label(bars)
    ax[4].set(title="Voluntary exit pipeline",ylabel="Decisions")
    ax[5].axis("off")
    fig.suptitle("Preliminary engineering observations · Phase 04 replay\nQwen2.5-1.5B-Instruct Q4_K_M · five episodes")
    fig.savefig(folder/"preliminary.png",dpi=130)
    plt.close(fig)


def main():
    """Verify without writing by default. --write exports derived Phase 05 artifacts only."""
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("historical","audit","status"))
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--episodes",nargs="+",help="Live episode IDs for audit export")
    args=parser.parse_args()
    if args.mode in ("audit","status"):
        events = audit_rows(ledger_path())
        if args.episodes:
            events = [e for e in events if e["episode"] in args.episodes]
        if args.mode == "status":
            latest = {event["session"]: event for event in events}
            print(json.dumps(list(latest.values()), indent=2))
            return
        if args.write:
            if not args.episodes:
                parser.error("Select explicit live episode IDs for export")
            finals = [e for e in events if e["state"] in ("RELEASED","CLOSED")]
            require({e["episode"] for e in finals} == set(args.episodes),"Missing finalized session")
            OUTPUT.mkdir(parents=True,exist_ok=True)
            table(OUTPUT,"live_audit",events)
            table(OUTPUT,"live_outcomes",finals)
        print(json.dumps(events,indent=2))
        return
    eligibility, measures, curves, leave = historical()
    print(json.dumps({"eligibility":eligibility,"persistence":measures,"leave":leave},indent=2))
    if args.write:
        OUTPUT.mkdir(parents=True,exist_ok=True)
        table(OUTPUT,"historical_eligibility",eligibility)
        table(OUTPUT,"persistence_metrics",measures)
        dump(OUTPUT/"slack_curves.json",curves)
        dump(OUTPUT/"leave_audit.json",{"source":"historical_replay","verified_utc":
             datetime.now(timezone.utc).isoformat(),**leave})
        figures(OUTPUT,eligibility,measures,curves,leave)


if __name__ == "__main__":
    main()
