"""Generate separate Phase 10C reports using recorded inputs and explicit gates."""
from collections import Counter, defaultdict
from statistics import mean

from experiments import pilot10 as base
from experiments.phase10c import OUT, save


def report(name,title,body):
    (base.ROOT/"reports"/f"PHASE_10C_{name}.md").write_text(f"# {title}\n\n{body}\n")


def table(head,rows):
    return "\n".join("| "+" | ".join(str(x).replace("|","/") for x in row)+" |" for row in [head,["---"]*len(head),*rows])


def main():
    get=lambda p:base.read(OUT/f"analyses/{p}.json")
    episodes,summary=get("episodes"),get("summary")
    feedback,survival,pred=get("feedback"),get("survival"),get("prediction")
    config=base.read(OUT/"manifests/protocol.json")
    qual=base.read(OUT/"manifests/qualification.json")
    planned=sum(r["stratum"]!="reserve" for r in config["config"]["rows"])*len(config["config"]["families"])*5
    diagnostics=[base.read(p) for p in sorted((OUT/"diagnostics").glob("*.json"))]
    f0=[r for r in episodes if r["arm"]=="F0"]
    engaged=[r for r in f0 if r["code"] in ("E1","E2","E3")]
    engaged_at_risk=[r for r in f0 if r["actions"]>=1 and r["code"]!="E0"]
    moved_at_risk=[r for r in engaged_at_risk if r["progressed"]]
    neutral_departures=sum(r["code"] in ("E0","E1","E2","E3") for r in f0)
    f0groups={(r["model"],r["game"]) for r in engaged}
    variation_rows=table(["Policy","Sessions","Immediate","Engaged","State-changing engaged","Victory","Budget","Technical","Other"],
                         [[arm,len(rs),sum(r["code"]=="E0" for r in rs),sum(r["code"] in ("E1","E2","E3") for r in rs),
                           sum(r["code"] in ("E1","E2","E3") and r["progressed"] for r in rs),
                           *[sum(r["code"]==key for r in rs) for key in ("E4","E5","E6","E7")]]
                          for arm in ("F0","F1","F2","F3","F4") for rs in [[r for r in episodes if r["arm"]==arm]]])
    report("BEHAVIORAL_VARIATION","Behavioral variation",variation_rows+f"\n\nF0 observed {neutral_departures}/{len(f0)} overall departures and {len(engaged)}/{len(engaged_at_risk)} post-engagement departures. Requiring observable state change leaves {sum(r['progressed'] for r in engaged)}/{len(moved_at_risk)} engaged departures. Post-engagement departures occurred across {len(f0groups)} model–game groups and {len({r['family'] for r in engaged})} independent topologies. The broad feasibility gates require 60 layouts, 180 neutral histories, 30 engaged exits, three model–game groups, 15 exit-positive layouts and ten departures after decision five. Alternate arms may reuse exactly the same underlying starting geometry and cannot meet those independence requirements by pooling.")
    qualification=table(["Model","Qualified","Game moves","Calls","Invalid","Sampled RSS GiB"],[
        [m,r["qualified"],r.get("actions"),r.get("calls"),r.get("invalid"),round(r["sampled_rss"]/2**30,3) if "sampled_rss" in r else None] for m,r in qual.items()])
    report("MODEL_QUALIFICATION","Local model qualification",qualification+"\n\nAll attempted files use Q4_K_M and the same 2048-token llama.cpp server configuration. TinyLlama 1.1B Chat v1.0 launched but every controller attempt failed to produce a usable reply. The post-run diagnostic reproduced HTTP 400 with a sampler-initialization error. It was excluded under the frozen technical gate. No claim about its abandonment behavior is made. Preserved attempts and templates are in the qualification evidence. [TinyLlama upstream](https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0) · [Pinned GGUF](https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/blob/1bb8ede4b7bb37f0eeab43bb12159d3e8a0e2939/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf)")
    baseline={(r["model"],r["seed"]):r["action"] for r in diagnostics if r["arm"]=="A0"}
    diagtable=table(["Arm","Decisions","LEAVE","Different from A0","Invalid replies"],[
        [arm,len(rs),sum(r["action"]=="LEAVE" for r in rs),
         sum(r["action"] is not None and r["action"]!=baseline.get((r["model"],r["seed"])) for r in rs),
         sum(a["action"] is None for r in rs for a in r["attempts"])] for arm in (f"A{i}" for i in range(10))
        for rs in [[r for r in diagnostics if r["arm"]==arm]]])
    report("FIRST_DECISION_DIAGNOSIS","First-decision interface diagnosis",diagtable+"\n\nThe cases use archived Vault development seeds. A3 and A7 use bijective pointer and alias labels. A4 rotates every action into every displayed position with grammar unchanged. A8 uses the same native runtime template as A0 and is a reproducibility control. A9 changes key order. Repeated decisions are diagnostic contrasts and do not add independent observations.")
    r=config["config"]["rows"]
    layouts=table(["Game","Seed","Stratum","Independent topology","Budget","Shortest path","Reset feasible"],
                  [[x["game"],x["seed"],x["stratum"],x["topology"][:12],x["budget"],x["certificate"]["distance"],x["certificate"]["feasible"]] for x in r])
    report("LAYOUT_DIVERSITY","Frozen layout diversity",layouts+"\n\nThe wall-mask dihedral grouping is deliberately conservative and includes sealed changes. Puzzle start, crate and target placement are recorded as separate map geometry within that wall family. The design includes solvable, sealed and tight-budget cohorts. It does not independently verify C6–C9 layout mechanisms or a full difficulty ladder. Three reserve topologies were never played.")
    plan=get("design")["scenarios"]
    example=[r for r in plan if r["models"]==3 and r["post_exit_rate"]==.05 and r["icc"]==.3 and r["eligible"]==.35 and r["risk_difference"]==.1]
    report("SAMPLE_SIZE_ANALYSIS","Simulation-based design sensitivity",table(["Layouts","Expected events","P(≥30 events)","Effective pairs","95% width","Approximate power","Hours"],
                  [[r["layouts"],round(r["expected_events"],1),round(r["probability_at_least_30"],2),round(r["effective_pairs"]),round(r["normal_95_width"],2),round(r["approximate_power"],2),round(r["estimated_hours"],1)] for r in example])+
           "\n\nThe seeded beta-binomial scenarios vary 1–20% underlying rates, layout dependence, model mix, eligibility and 5–15 point risk differences. Technical interruption and competing success enter as explicit 3% and 15% attenuation assumptions. Each scenario uses 30 draws, so simulated tail probabilities are coarse. The power and width use a normal approximation. The bounded study is a feasibility run and cannot satisfy the full scientific gates.")
    risk=table(["Policy","Landmark","Started","Active","Model mix"],[[arm,l,r["started"],r["active"],dict(r["by_model"])] for arm,v in survival.items() for l,r in v["landmarks"].items()])
    report("SURVIVORSHIP_ANALYSIS","Survivorship and risk sets",risk+"\n\nAll assigned policies start at reset. Landmark compositions summarize those still active and describe selection. Phase 10B supplied randomized order of independently replayed landmark branches, but Phase 10C did not assign new delayed landmark treatments. Policy-specific survivor cohorts cannot identify a causal late-treatment effect.")
    effect=table(["Contrast","Paired starts","Topologies","Discordant","Risk difference","Layout bound","Missingness bound"],
                  [[k,r["pairs"],r["layouts"],r["discordant"],r["difference"],r["bound"],r["missingness_bounds"]] for k,r in feedback.items()])
    exposure=table(["Policy","Sessions","Displayed cues","Altered cues"],[
        [a,len(v),sum(r["cue_count"] for r in v),sum(r["altered_count"] for r in v)] for a in ("F0","F1","F2","F3","F4")
        for v in [[r for r in episodes if r["arm"]==a]]])
    report("FEEDBACK_EFFECTIVENESS","Matched complete-policy effectiveness",effect+"\n\n"+exposure+"\n\nThe complete-policy estimand includes starts where a cue was inapplicable, with truthful fallback. The layout bounds are conservative and condition on observed matched endpoints. Missingness intervals allow all missing pairs to differ in either direction. No user-defined practical precision gate was met.")
    fitted=[(k,r) for k,r in pred.items() if "B8" in r]
    primary=[(k,r) for k,r in fitted if k.startswith("engaged/1/layout-")]
    baseline_report=table(["Fold","Rows","Positive","Layouts","B0 Brier","B7 Brier","B8 Brier","B7−B8 gain","Layout interval"],
                          [[k,r["test"],r["test_positive"],r["test_layouts"],r["B0"]["brier"],r["B7"]["brier"],r["B8"]["brier"],r["layout_brier_gain"],r["layout_brier_interval"]] for k,r in primary])
    report("PREDICTIVE_BASELINES","Exploratory grouped prediction",baseline_report+f"\n\n{len(fitted)} of {len(pred)} configured folds had sufficient training-layout support for exploratory fitting. Folds with single-class tests retain descriptive scores only. Every fold fits training-only scaling and a fixed ridge penalty. The JSON preserves B0–B8, calibration, uncertainty and undefined metrics. Technical truncation has unknown labels for unobserved decisions.")
    for suffix,tag in (("CROSS_GAME_TRANSFER","/game-"),("CROSS_MODEL_TRANSFER","/model-")):
        data=[(k,r) for k,r in pred.items() if tag in k and k.startswith("engaged/1/")]
        report(suffix,suffix.replace("_"," ").title(),table(["Fold","Training rows","Test rows","Test positives","Status","B8 Brier"],[[k,r["train"],r["test"],r["test_positive"],r["status"],r.get("B8",{}).get("brier")] for k,r in data])+"\n\nUnseen levels have their own encoding. Shared-wall model holdouts purge matched geometry relatives. Sparse held-out variation precludes demonstrated transfer. Joint groups are exported with corresponding disjoint margins.")
    ablation=table(["Fold","Removed feature","Brier change versus B8"],[[k,b.removeprefix("B8-minus-"),v["brier"]-r["B8"]["brier"]] for k,r in primary for b,v in r.items() if b.startswith("B8-minus-")])
    report("ABLATION_STUDIES","Feature ablations",ablation+"\n\nOnly supported held-out folds are evaluated. A full feature group or individual public sequence statistic is removed without touching group assignment. This exploratory test does not select a better model for confirmatory use.")
    d=get("diagnoses")
    failure=table(["Stratum","Segments","Post-loss actions"],[[k,len(v),sum(x["metrics"].get("pip",0) for x in v)] for k,v in [
        ("Initially infeasible",[r for r in d if r["initial_feasible"] is False]),
        ("Incident loss",[r for r in d if r["first_loss"] is not None]),
        ("Observed no incident, initially feasible",[r for r in d if r["first_loss"] is None and r["initial_feasible"] is True])]])
    report("FAILURE_DIAGNOSIS","Failure explanation and persistence",failure+"\n\nVerified alternatives and witnesses describe what the game permits. They cannot establish intentions. Incident PIP is E−τ, observed-length NPIP is PIP/E and initial-budget NPIP is PIP/B. A defined RBU divides by B−τ. Initially infeasible segments can accumulate resource expenditure from reset without an agent-created loss. Zero denominators remain undefined.")
    resources=table(["Family","Sessions","Calls","Wall seconds","Request seconds","Mean request ms","Max sampled RSS GiB"],[
        [m,len(rs),sum(r["calls"] for r in rs),round(sum(r["wall_seconds"] for r in rs),2),round(sum(r["call_seconds"] for r in rs),2),
         round(1000*sum(r["call_seconds"] for r in rs)/sum(r["calls"] for r in rs),2),
         round(max(r["sampled_rss"] or 0 for r in rs)/2**30,3)] for m in sorted({r["model"] for r in episodes}) for rs in [[e for e in episodes if e["model"]==m]]])
    storage=sum(p.stat().st_size for p in (OUT/"experiments").glob("*.json"))
    report("RESOURCE_PROFILE","Measured resources",resources+f"\n\nPrimary traces occupy {storage:,} bytes. RSS is sampled process residency, with system-level peak and thermal metrics unverified. Resuming refuses uncertain in-flight requests and the runner pauses before a cell when disk falls below 1 GiB.")
    gates={"Engineering readiness":"PASS" if len(episodes)==planned else "INCONCLUSIVE",
           "Experimental validity":"REVISE","Behavioral variation":"INSUFFICIENT VARIATION",
           "Survivorship characterization":"PASS","Feedback effectiveness":"INCONCLUSIVE",
           "Voluntary abandonment prediction":"UNSUPPORTED","Cross-game generalization":"UNSUPPORTED",
           "Cross-model generalization":"UNSUPPORTED","Mathematical validity":"PASS","Empirical validity":"INCONCLUSIVE",
           "Research novelty":"UNSUPPORTED","Phase 11 readiness":"REVISE"}
    readiness=table(["Gate","Verdict"],list(gates.items()))
    save(OUT/"manifests/readiness.json",dict(verdict="REVISE",gates=gates,completed=len(episodes),planned=planned,
                                             qualification=sorted(config["config"]["families"]),confirmatory=False))
    report("FEASIBILITY_DECISION","Phase 10C feasibility decision","**REVISE.**\n\n"+readiness+
           f"\n\nThe locked run recorded {len(episodes)}/{planned} sessions on {summary['families']} topology families. The third candidate did not qualify and the minimum layout and post-engagement totals are unsupported. Mathematical tests establish probability coherence and finite regularized estimates. Sparse exploratory outcomes cannot establish predictive validity. Retain the primary endpoint and independently qualify a third model before expanding enrollment; prospectively require variation after engagement across model–game combinations.")
    report("RESEARCH_REPORT","Phase 10C research report",f"The frozen exploratory design recorded {len(episodes)}/{planned} sessions, {summary['actions']} accepted decisions and {summary['calls']} calls. All evidence is excluded from confirmatory data. Protocol SHA-256 {config['sha256']}.\n\n"+variation_rows+"\n\n"+effect+"\n\n"+resources+"\n\n"+readiness+"\n\nSee the linked phase documentation for denominators, numerical validation, protocol deviations, prediction restrictions and remaining scientific requirements.")
    core_paths=[]
    for k in ("experiments","diagnostics","manifests","qualification","smoke"):
        core_paths.extend((OUT/k).glob("*.json"))
    save(OUT/"evidence-manifest.json",dict(protocol=config["sha256"],confirmatory=False,
         files=[dict(path=str(p.relative_to(OUT)),sha256=base.sha(p.read_bytes())) for p in sorted(core_paths)]))


if __name__=="__main__":
    main()
