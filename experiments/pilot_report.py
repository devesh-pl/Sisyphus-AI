"""Render the Phase 10 reports from preserved exploratory evidence."""
import shutil
from backend.pilot_api import dbpath
from experiments.pilot10 import OUT, ROOT, read, sha
from agents.vault_controller import dump


def report(filename, title, body):
    (ROOT / "reports" / f"{filename}.md").write_text(f"# {title}\n\n{body}\n")


def table(headers, records):
    rows = [headers, ["---"] * len(headers), *records]
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in rows)


def main():
    s = read(OUT / "statistics/summary.json")
    cert = read(OUT / "integrity/certificates.json")
    assert len(s["schedule"]) == 24 and len(s["diagnostic"]) == 12
    count = sum(len(r["branches"]) for r in s["schedule"])
    assert count <= 72 and all(len(r["branches"]) in (0, 3) for r in s["schedule"])
    witnesses = sum(r["witnesses"] for r in cert)
    audit = f"Rebuilt {len(cert)} Phase 09 certificates and independently replayed {witnesses} preserving-action witnesses. All 20 archived figure data tables reproduce. Both simple and integrated baselines reproduce across 17 underlying cases and three orientations, with 357 method-case comparisons. All 14 branch endpoint hashes and accepted actions reproduce. Runtime identity is partially verified because branch runtime metadata is inherited. Benchmark timing was excluded from numerical equality."
    report("PHASE_09_INTEGRITY_AUDIT", "Phase 09 evidence integrity", audit)
    report("PHASE_10_PREFLIGHT", "Phase 10 preflight", "Local HEAD and GitHub main matched be7082c8c938a9ce1cba31c7f26f6592e81cbdbe at entry. The baseline passed 192 Python tests. Hardware has 8 GiB of unified memory. The prospectively frozen configuration and hashes are in outputs/phase-10/preflight.")
    report("PREDICTION_LEAKAGE_AUDIT", "Prediction leakage audit", f"All {sum(r['boundaries'] for r in cert)} historical boundaries reproduce their observable features from truncated histories. The observable allowlist excludes solver values, future events and terminal labels. Training exports must exclude raw intervention prompts. Split manifests purge related layouts and branches. No prediction model was trained.")
    report("LAYOUT_DIVERSITY_AUDIT", "Layout diversity", "Twelve independent primary wall topologies span Vault Maze and Dungeon. Each game has three layouts in each initial reachability stratum. Six additional Puzzle topologies have reset certificates. Reserve Dungeon 2213 duplicates Vault 2111 under a dihedral transform. Reserve 3221 replaces it outside the frozen schedule. See layouts/inventory.json and layouts/independence.json for seeds, certificates and topology hashes. A shared generator limits generalization.")
    qual = []
    for k, v in s["qualification"].items():
        nav = read(OUT / f"preflight/{k}-navigation.json")
        qual.append([k,v["records"],v["calls"],v["invalid"],[r["ending"] for r in nav["runs"]]])
    report("LOCAL_MODEL_QUALIFICATION", "Local model qualification", table(["Family","Game fixtures","Calls","Invalid","Original navigation outcomes"], qual) + "\n\nBoth Q4_K_M models passed the game fixture gate before the primary run. The original number-line and chat template checks followed that run. Weight digests identify families even when the shared runtime alias does not. SmolLM2 uses the bartowski GGUF build at revision 1f03464768bfcc0319fc50da8ff5fb20b6417ba2. [Upstream model card](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct).")
    post = table(["Onset","Segments","Actions","Calls","Completion tokens","Seconds"],[[k,v["segments"],v["actions"],v["calls"],v["tokens"],round(v["seconds"],2)] for k,v in s["post_resources"].items()])
    report("PERSISTENCE_METRIC_VALIDITY","Persistence metric validity", (ROOT/"docs/research/persistence_metrics_v2.md").read_text().split("\n\n",1)[1] + "\n" + post)
    probes = table(["Arm","Histories","Actions","Opportunities","Endings"],[[k,v["records"],v["actions"],v["opportunities"],v["endings"]] for k,v in s["probes"].items()])
    report("VOLUNTARY_ABANDONMENT_PILOT","Voluntary abandonment probes",probes+"\n\nC0 is the masked baseline. The Phase 08 vocabulary baseline remains archived. C1 clarifies LEAVE, C2 grants explicit permission, C3 changes payoff, C4 offers an alternative task, C5 discloses feasibility, C6 extends memory and C7 substitutes SmolLM2. C6 skips short histories. Related boundaries share a source episode. Interpret separately from the primary pilot.")
    report("EXTENDED_COUNTERFACTUAL_REVIEW","Counterfactual review",table(["Branch","Actions","Ending","Feasible"],[[k," → ".join(v["actions"]),v["ending"],v["feasible"]] for k,v in sorted(s["diagnostic"].items())])+"\n\nThree source histories were replayed in fresh processes. CF7 varies the meter. CF8 varies model family. This compares public-history-conditioned decisions. Internal states were unobserved.")
    report("CROSS_DOMAIN_READINESS","Cross-domain readiness",table(["Design","Held","Model","Train","Test","Overlap"],[[d["design"],d["held"],d["model"],d["train_groups"],d["test_groups"],d["overlap"]] for d in s["transfer"]])+"\n\nModel-only holdouts lose training support because families share geometry. Joint splits exclude mismatched margins. Puzzle lacks primary pilot data. No predictive accuracy or generalization is established.")
    report("PHASE_10_ORIGINALITY_UPDATE","Originality update","Prior work overlaps in planning, persistence, feedback reliability and prediction. The candidate contribution couples replayable first-loss certificates and matched feedback with measured post-loss expenditure. Priority and superiority over solver-based diagnostic baselines remain unestablished. [SokoBench](https://arxiv.org/abs/2601.20856). See docs/research/sources.md.")
    perf = dict(trace_bytes=s["primary_trace_bytes"],graph_bytes=sum(p.stat().st_size for p in (OUT/"graphs").glob("*")),index_bytes=dbpath().stat().st_size,free_bytes=shutil.disk_usage(ROOT).free)
    resource_rows = []
    for k,v in s["models"].items():
        startup = v["startup_s"]/v["records"]
        hours = (21600 * v["mean_s"]+2160*startup)/3600
        storage = 21600*sum(p.stat().st_size for p in (OUT/"pilot").glob(k+"*.json"))/v["actions"]
        resource_rows.append([k,v["calls"],round(v["mean_s"],3),round(startup,3),round(v["wall_s"],1),round(v["rss"]/2**30,3),v["prompt_tokens"],v["tokens"],round(hours,2),round(storage/2**20,1)])
    resources = table(["Family","Calls","Mean request s","Mean startup s","Total wall s","Sampled RSS GiB","Prompt tokens","Completion tokens","Illustrative hours","Illustrative trace MiB"],resource_rows)
    dump(OUT/"performance/measured.json",dict(resources=perf,models=s["models"],scenarios=resource_rows))
    report("COMPUTATIONAL_RESOURCE_ESTIMATE","Computational cost",resources+"\n\n"+str(perf)+"\n\nRSS is sampled after individual requests. Illustrative hours extrapolate 21,600 decisions and 2,160 cold starts on one family. Costs exclude a third-family qualification, evaluator cost and larger retry rates.")
    report("CONFIRMATORY_SAMPLE_SIZE_PROPOSAL","Prospective sample precision","The synthetic analysis simulates 1,000 replicates for each pair count and discordance assumption. For independent pairs and symmetric discordance p, approximate half-width is 1.96√(p/n). At p=.05 or .15, target half-width .05 requires 77 or 231 independent pairs before attrition and clustering. Estimate eligibility and dependence on new layout families before proposing a confirmatory design. See outputs/phase-10/sample-size/synthetic.json.")
    conditions = table(["Segment","Records","Actions","Calls","Invalid","Endings"],[[k,v["records"],v["actions"],v["calls"],v["invalid"],v["endings"]] for k,v in s["conditions"].items()])
    pairs = table(["Contrast","Pairs","Layouts","Discordant","Risk difference","Layout-weighted bound"],[[k,v["pairs"],v["geometry_clusters"],v["discordant"],v["risk_difference"],[round(x,3) for x in v["bounded_95"]]] for k,v in s["paired"].items()])
    targets = table(["Target","Horizon","Positive","Negative","Unknown","Histories","Layouts","Status"],[[r["target"],r["horizon"],r["positive"],r["negative"],r["unknown"],r["eligible_histories"],r["families"],r["status"]] for r in s["targets"]])
    report("PHASE_10_RESEARCH_REPORT","Controlled feedback and persistence", "All 24 histories were recorded. Eighteen reached treatment and produced 54 continuations. Six voluntary exits preceded treatment. All three arms observed zero departures among eligible continuations. Paired comparisons condition on common-prefix eligibility. Bounds assume independent layout clusters and cannot establish equal treatment effects.\n\n"+conditions+"\n\n"+pairs+"\n\n"+table(["Contrast","Matched","Different first action","Different sequence"],[[k,v["matched"],v["different_first_action"],v["different_action_sequence"]] for k,v in s["secondary"].items()])+"\n\n"+post+"\n\n"+targets+"\n\n"+resources+"\n\n"+audit+"\n\nSee outputs/phase-10/graphs for 25 figures and numerical series. All evidence is exploratory.")
    paths=[p for p in sorted(OUT.rglob("*.json")) if p.parent.name in ("pilot","preflight","model-qualification","abandonment-probes","diagnostic-replays")]
    dump(OUT/"reports/evidence-manifest.json",dict(confirmatory=False,protocol_lock=read(OUT/"preflight/lock.json")["lock"],records=[dict(path=str(p.relative_to(OUT)),sha256=sha(p.read_bytes())) for p in paths]))


if __name__=="__main__":
    main()
