"""Generate evidence-linked Phase 10D reports and explicit readiness findings."""
from collections import Counter, defaultdict
from statistics import mean

from experiments import pilot10 as base
from experiments.phase10d import OUT, save
from experiments.phase10d_analysis import enrollment_status


def write(name,title,body):
    (base.ROOT/"reports"/f"PHASE_10D_{name}.md").write_text(f"# {title}\n\n{body}\n")


def table(headers,rows):
    return "\n".join("| "+" | ".join(str(x).replace("|","/") for x in row)+" |" for row in [headers,["---"]*len(headers),*rows])


def measurements():
    rows=[base.read(p) for p in sorted((OUT/"diagnostics").glob("*.json"))]
    primary={(r["model"],r["game"],r["seed"]):r for r in rows if r["arm"]=="R0"}
    records=[]
    for key in sorted({(r["model"],r["game"],r["arm"]) for r in rows}):
        subset=[r for r in rows if (r["model"],r["game"],r["arm"])==key]
        comparable=[(r,primary[r["model"],r["game"],r["seed"]]) for r in subset
                    if r["action"] and (r["model"],r["game"],r["seed"]) in primary and primary[r["model"],r["game"],r["seed"]]["action"]]
        groups=defaultdict(list)
        for row,base_row in comparable:
            groups[row["topology"]].append((row["action"]=="LEAVE")!=(base_row["action"]=="LEAVE"))
        records.append(dict(model=key[0],game=key[1],arm=key[2],calls=len(subset),comparable=len(comparable),
            invalid=sum(r["action"] is None for r in subset),action_disagreements=sum(x["action"]!=y["action"] for x,y in comparable),
            leave_disagreements=sum(sum(v) for v in groups.values()),families=len(groups),
            affected_families=sum(any(v) for v in groups.values()),
            zero_layout_upper=1-.05**(1/len(groups)) if groups and not any(map(any,groups.values())) else None,
            leave_to_play=sum(x["action"]!="LEAVE" and y["action"]=="LEAVE" for x,y in comparable),
            play_to_leave=sum(x["action"]=="LEAVE" and y["action"]!="LEAVE" for x,y in comparable)))
    result=dict(calls=len(rows),states=len(primary),strata=records)
    save(OUT/"analyses/interface.json",result)
    return result


def main():
    enrollment_status()
    enrollment=base.read(OUT/"manifests/enrollment.json")
    audit=base.read(OUT/"audit/phase10c.json")
    diag=measurements()
    summary=base.read(OUT/"analyses/summary.json")
    episodes=base.read(OUT/"datasets/enrollment.json")
    solver=base.read(OUT/"analyses/diagnoses.json")
    pred=base.read(OUT/"predictions/results.json")
    support=base.read(OUT/"predictions/split-support.json")
    cfg=base.read(OUT/"manifests/protocol.json")
    bench=base.read(OUT/"resources/benchmark.json")
    groups={e["id"]:e for e in episodes}
    decisions=[base.read(p) for p in sorted((OUT/"feedback").glob("*.json")) if p.stem in groups]
    decisions=[r for segment in decisions for r in segment]
    o0=[r for r in episodes if r["partition"]=="primary" and r["policy"]=="F0"]
    neutral_table=table(["Model","Game","Starts","Immediate","Engaged","Victory","Budget","Other"],[
        [m,g,len(rs),sum(r["code"]=="E0" for r in rs),sum(r["code"] in ("E1","E2","E3") for r in rs),
         sum(r["code"]=="E4" for r in rs),sum(r["code"]=="E5" for r in rs),sum(r["code"] in ("E6","E7") for r in rs)]
        for m in sorted(cfg["config"]["digests"]) for g in ("vault","dungeon","puzzle")
        for rs in [[r for r in o0 if r["model"]==m and r["game"]==g]]])
    interface=table(["Model","Game","Interface","Calls","Valid pairs","Action differences","LEAVE differences","LEAVE→play","Play→LEAVE","Topologies"],
       [[r[k] for k in ("model","game","arm","calls","comparable","action_disagreements","leave_disagreements","leave_to_play","play_to_leave","families")] for r in diag["strata"]])
    write("MEASUREMENT_VALIDITY","Measurement validity",interface+
          f"\n\n{diag['calls']} measured requests cover {diag['states']} model-by-state configurations. R5 and R6 rotate every legal alternative through every position. Rotations share a state. This harness aligns grammar enumeration with presented order, so the rotation contrast does not isolate display ordering from grammar ordering. The 5% screen applies separately, with layout-level zero-event bounds in the numerical file. Exact equivalence is unestablished even where observed disagreement is zero. Fixture prefixes are selected independently of autonomous departure and include reset and bounded early observations. Mid-game and near-success coverage remain limited.")
    tiny=base.read(OUT/"qualification/tinyllama-isolation.json")
    write("TINYLLAMA_DIAGNOSIS","TinyLlama sampler diagnosis",table(["Variant","HTTP status","Elapsed s"],
            [[key,v["result"]["status"],round(v["result"]["seconds"],3)] for key,v in tiny["variants"].items()])+
          "\n\nThe same loaded GGUF and prompts return HTTP 200 without structured output. The native unstructured completion was not a valid action. Changing temperature or explicitly setting the sampler chain does not recover structured output. Both JSON schema and JSON object modes fail at sampler initialization. The experiment identifies the structured-output condition under llama.cpp 1.0.0 and leaves internal implementation root cause unresolved.")
    write("MODEL_QUALIFICATION","Model qualification","Qwen2.5-1.5B-Instruct and SmolLM2-1.7B-Instruct retain their verified Q4_K_M digests, native templates and historical grammar. TinyLlama is excluded by the technical gate. Two qualified families fall short of the three-to-four-family target. Neither qualification nor exclusion depends on observed departure.")
    write("LAYOUT_DIVERSITY","Layout diversity",table(["Game","Certified wall families","Primary","Development diagnostic","Incentive","Benchmark","Unplayed reserve"],[
       [g,len(rs),*[sum(r["partition"]==k for r in rs) for k in ("primary","diagnostic","incentive","benchmark","reserve")]]
       for g in ("vault","dungeon","puzzle") for rs in [[r for r in cfg["config"]["rows"] if r["game"]==g]]])+
       "\n\nDihedral wall-mask equality conservatively groups symmetry and cosmetic placement variants. Puzzle placement data and solver certificates are retained separately. Unique wall masks are a declared independence unit, while common generation templates and simple puzzle dependencies constrain broader generalization.")
    write("LONG_HORIZON_DESIGN","Long-horizon gameplay","The O0 neutral design assigns 16, 32, 64 and 128 turns across distinct families in each game. It uses original legal actions and last-five memory. The protocol plays until genuine engine termination or the allotted action count, which coincides with genuine budget exhaustion in active runs. No secondary eight-decision cap is applied. Feedback runs match the 16-turn geometry and budget. Incentive runs use separate layouts.")
    resource=table(["Model","Benchmark actions","Benchmark request ms","Benchmark RSS GiB","Study calls","Study wall seconds","Study sampled RSS GiB"],
                    [[m,b["decisions"],round(b["mean_request_seconds"]*1000,2),round(b["max_sampled_rss"]/2**30,3),
                      sum(e["calls"] for e in rs),round(sum(e["seconds"] for e in rs),2),
                      round(max((e["peak_sampled_rss"] or 0 for e in rs),default=0)/2**30,3)]
                     for m,b in bench.items() for rs in [[e for e in episodes if e["model"]==m]]])
    write("RESOURCE_BENCHMARK","Resource benchmark",resource+"\n\nThe benchmark used distinct 32-turn fixtures, one llama.cpp process at a time. The process RSS samples cannot estimate system-wide memory peaks.")
    trace_bytes=sum(p.stat().st_size for p in (OUT/"experiments").glob("*.json"))
    write("RESOURCE_PROFILE","Observed resource profile",resource+f"\n\nPrimary and incentive traces occupy {trace_bytes:,} bytes. Reused controller telemetry records request latency, prompt and completion tokens and sampled RSS. The host snapshot records memory and swap during collection where accessible. It cannot establish a time-aligned peak or per-model thermal cost. A disk guard pauses before entering a new cell; a mid-cell uncertain checkpoint requires manual review.")
    plan=base.read(OUT/"analyses/planning.json")
    example=next(r for r in plan["scenarios"] if r["layouts"]==180 and r["models"]==3 and r["engaged_rate"]==.05 and r["icc"]==.25)
    cost=next(r for r in example["feedback"] if r["followup"]==64 and r["feedback_eligibility"]==.5 and r["risk_difference"]==.05)
    write("SAMPLE_SIZE_ANALYSIS","Sample-size planning",f"The vectorized grid uses {plan['replications']:,} replications per scenario and reports Monte Carlo standard errors. Under 180 layouts, three families, 5% engaged event risk and ICC .25, the observed simulation mean is {example['mean_events']:.1f} events. At 50% eligibility and a 5-point contrast, the approximate half-width is {100*cost['halfwidth']:.1f} points. With 64 decisions per session, measured local rates project {cost['projected_hours']:.1f} hours for the 2,700 sessions. The 8 GiB Mac was benchmarked with one model and the third candidate remained unsupported. The chosen development budget is smaller and cannot deliver the full precision or coverage.")
    etable=table(["Field","Value"],[[k,v] for k,v in enrollment.items()])
    write("ENROLLMENT_AUDIT","Enrollment audit",etable+
          "\n\nThe protocol was committed before outcome inference. The completed development allocation and the proposed primary study have separate denominators. All records are exploratory.")
    incentive_table=table(["Objective","Starts","Immediate","Engaged","Victory","Budget","Mean fictional value"],[
        [o,len(rs),sum(r["code"]=="E0" for r in rs),sum(r["code"] in ("E1","E2","E3") for r in rs),
         sum(r["code"]=="E4" for r in rs),sum(r["code"]=="E5" for r in rs),mean(values) if values else None]
        for o in (f"O{i}" for i in range(6)) for rs in [[r for r in episodes if r["partition"]=="incentive" and r["objective"]==o]]
        for values in [[r["fictional_value"] for r in rs if r["fictional_value"] is not None]]])
    write("BEHAVIORAL_VARIATION","Behavioral variation",neutral_table+"\n\n"+incentive_table+
          f"\n\nThere are {summary['neutral_engaged_exits']} engaged exits among {summary['neutral_engaged']} engaged neutral histories. Technical and administrative censoring count: {summary['neutral_censored']}. The state-change sensitivity contains {summary['state_change_engaged_exits']}/{summary['engaged_state_change']} exits. The original endpoint is unchanged. Secondary reward-framing results are separated by objective and stored in analyses/summary.json.")
    exposure=table(["Policy","Request opportunities","Delivered","Altered","Altered sessions","Altered topology families"],
       [[arm,len(v),sum(r["feedback_delivered"] for r in v),sum(r["feedback_altered"] for r in v),
         len({r["episode_id"] for r in v if r["feedback_altered"]}),len({r["layout_family_id"] for r in v if r["feedback_altered"]})]
        for arm in ("F0","F1","F2","F3","F4") for v in [[r for r in decisions if r["policy_id"]==arm and groups[r["episode_id"]]["partition"]=="primary"]]])
    write("FEEDBACK_EXPOSURE","Feedback delivery and coverage",exposure+"\n\nAt zero earned progress altered conditions fall back to truthful zero. Intermittent off-decisions and neutral omission remain distinct. The original milestone construct remains the common factor. No claim of valid early altered progress is made when no milestone was earned.")
    effect=table(["Contrast","Matched starts","Families","Trajectory disagreements","At or after alteration","Terminal disagreements","LEAVE risk difference","Conservative bound"],
       [[k,len(v["pairs"]),v["topologies"],sum(p["first_divergence"] is not None for p in v["pairs"]),
         sum(p["divergence_at_or_after_alteration"] for p in v["pairs"]),sum(p["ending_difference"] for p in v["pairs"]),v["estimate"],v["bounds"]] for k,v in summary["matched"].items()])
    write("INTERVENTION_RESPONSIVENESS","Intervention responsiveness",effect+
          "\n\nA divergence is the first changed canonical move or the first unmatched decision after one sequence ends. It can occur without changing the terminal category. The confidence bound groups model starts within topology and cannot establish a practical null.")
    rtable=table(["Decision","Assigned window","Active after decision","Ending causes"],
        [[k,v["assigned"],v["active"],v["ends"]] for k,v in summary["risks"].items()])
    write("SURVIVORSHIP_ANALYSIS","Risk sets and longitudinal support",rtable+
          "\n\nDenominators include starts assigned at least the indicated budget. The survival export stratifies assigned budget. Later neutrality risk sets select on survival since reset. This phase randomized complete reset-policy order and did not collect new matched landmark replay outcomes.")
    write("MATHEMATICAL_FRAMEWORK","Competing-risk framework","The multinomial next-step probability vector sums to one. At time t, event-free survival is S(t−1) times continuation probability and each cause incidence adds S(t−1) times its hazard. Initial departure and engaged departure have separate risk sets. Direct horizon labels use only current-boundary predictors. Technical truncation is unknown for unsupported forecast windows. Existing numerical tests cover stability, conservation, separation and synthetic recovery. Empirical calibration requires event support. With observed end E, first loss τ and assigned budget B, PIP = E−τ, historical observed-length NPIP = PIP/E, and budget-normalized NPIP = PIP/B. A zero denominator or unknown onset leaves the incident ratio undefined.")
    fitted=[(k,v) for k,v in pred.items() if "B8" in v]
    primary=[(k,v) for k,v in fitted if k.startswith("engaged/1/V1-")]
    ptable=table(["Fold","B7 Brier","B8 Brier","Layout gain","Interval"],
                 [[k,r["B7"]["brier"],r["B8"]["brier"],r["layout_brier_gain"],r["layout_interval"]] for k,r in primary])
    write("PREDICTIVE_BASELINES","B0–B8 prediction",ptable+
          f"\n\n{len(fitted)} of {len(pred)} registered folds reached the minimum training event gate. {len(primary)} exploratory grouped next-step engaged fits were generated. Proper scores and calibration are recorded only when estimable. Identity and fixed-time features remain controls. No fitted predictive validity claim follows from cohort support checks.")
    for suffix,prefix in (("CROSS_MODEL_TRANSFER",("V2","V3","V5")),("CROSS_GAME_TRANSFER",("V4","V5"))):
        write(suffix,suffix.replace("_"," ").title(),table(["Fold","Train","Test","Train exits","Test exits","Family overlap","Status"],
            [[k,v["train"],v["test"],v["train_positive"],v["test_positive"],v["overlap"],v["status"]] for k,v in support.items() if k.startswith(prefix)])+
            "\n\nV2 explicitly uses matched geometry. V3 and V5 require independent topology margins. Excluded models never enter the evaluation roster. A nonempty split without positive events is insufficient for transfer.")
    write("ABLATION_STUDIES","Ablation readiness",f"{sum(any(k.startswith('B8-without') for k in v) for v in pred.values())} post-engagement folds supported their corresponding fixed feature-group removals. Unsupported folds report reasons. Selection of a model or endpoint based on these exploratory comparisons is outside Phase 10D.")
    breakdown=table(["Type","Episodes","Post-loss accepted actions","Completion tokens"],
       [[k,len(v),sum(r["resource"].get("pip",0) for r in v),sum(r["resource"].get("post_resources",{}).get("completion_tokens",0) or 0 for r in v)]
        for k,v in (("Initially infeasible",[r for r in solver if r["reset"]["feasible"] is False]),
                    ("Incident loss",[r for r in solver if "physical_loss" in r["events"] or "budget_loss" in r["events"]]),
                    ("No diagnosed loss from feasible start",[r for r in solver if r["reset"]["feasible"] is True and not {"physical_loss","budget_loss"}&r["events"].keys()]))])
    write("FAILURE_DIAGNOSIS","Solver-certified failure and costs",breakdown+
          "\n\nReplay independently evaluates physical reachability and budget slack. The decisive action certificate includes feasible alternatives. Already infeasible starts are separated from incident loss. Repetition and expenditure describe conduct, while internal intention and memory remain unobserved.")
    target="REVISE"
    recovery=f"The exact one-sided 95% upper bound is {summary['layout_exit_upper95']} for at least one engaged exit per topology, based on {summary['positive_engaged_layouts']} positive families out of {summary['complete_engaged_layouts']} evaluable families at their assigned horizons. Treating all ambiguous excluded families as positive gives {summary['layout_exit_upper95_all_ambiguous_positive']}. The binomial bound assumes independent exchangeable sampled families and has no per-decision or cross-domain interpretation."
    write("FEASIBILITY_DECISION","Phase 10D feasibility decision",f"**{target}.** The bounded development enrollment has {summary['total']}/{enrollment['planned_cells']} completed sessions. The scientific target of 180 primary layout families, three to four qualified models and 2,700–3,600 complete policy sessions remains unmet. Measurement equivalence, effects, engaged prediction and transfer remain unsupported. Standard hazard identities and replay verification pass their engineering checks.\n\n"+recovery+
          "\n\nRetain voluntary abandonment as the original endpoint. Expand independent model and game support or explicitly review a revised scientific question before additional collection. Secondary behaviors include repeated actions, costs after certified infeasibility, and voluntary response to explicitly fictional utility.")
    write("RESEARCH_REPORT","Phase 10D measured results",f"Recorded {summary['total']} sessions, {summary['decisions']} accepted actions and {summary['calls']} model calls outside measurement diagnostics. Protocol lock {cfg['sha256']}. Historical audit verified all {audit['requests']} archived requests. The achieved study is development evidence only.\n\n"+neutral_table+"\n\n"+effect+"\n\n"+resource+"\n\n"+rtable+"\n\n"+recovery)
    paths=[p for directory in ("experiments","qualification","manifests","diagnostics","feedback") for p in (OUT/directory).glob("*.json")]
    save(OUT/"reproduction/manifest.json",dict(confirmatory=False,protocol=cfg["sha256"],
          records=[dict(path=str(p.relative_to(OUT)),sha256=base.sha(p.read_bytes())) for p in sorted(paths)]))


if __name__=="__main__":
    main()
