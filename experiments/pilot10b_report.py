"""Render measured Phase 10B summaries, retaining incomplete-study status."""
from collections import Counter
from statistics import mean

from experiments.pilot10 import ROOT, read, sha
from agents.vault_controller import dump
from experiments.pilot10b import OUT


def report(name,title,body):
    (ROOT/"reports"/f"{name}.md").write_text(f"# {title}\n\n{body}\n")


def table(headers,rows):
    return "\n".join("| "+" | ".join(str(x).replace("|","/") for x in row)+" |"
                     for row in [headers,["---"]*len(headers),*rows])


def main():
    result=read(OUT/"statistics/summary.json")
    verification=read(OUT/"metrics/verified.json")
    targets=read(OUT/"metrics/target-readiness.json")
    manifest=read(OUT/"protocol/lock.json")
    data=result["landmarks"]
    diagnostics=[r for p in sorted((OUT/"first-decision").glob("*.json")) if "arm" in (r:=read(p))]
    paired={}
    for row in diagnostics:
        paired.setdefault((row["model"],row["game"],row["seed"]),{})[row["arm"]]=row
    observed_ends=Counter(r["metrics"]["ending"] for r in verification if r["directory"]=="histories")
    status="COMPLETE" if result["recorded"]==40 and sum(r["flow"]["assigned"] for r in data.values())==200 and all(
        sum(sum(v for k,v in counts.items() if k not in ("immediate_from_reset","after_gameplay"))
            for counts in r["arms"].values()) == 3*r["flow"].get("active",0)-r["flow"].get("inapplicable_D2",0)
        for r in data.values()) else "PARTIAL"
    gate=data["L3"]["contrasts"].get("D2-D0",{})
    verdict="INCONCLUSIVE" if status=="PARTIAL" else "REVISE" if gate.get("discordant",0)<2 else "INCONCLUSIVE"
    flow=table(["Landmark","Recorded","Active","D2 applicable","Pre-cue exit","Other exclusions"],[
        [k,r["flow"].get("assigned",0),r["flow"].get("active",0),r["flow"].get("active",0)-r["flow"].get("inapplicable_D2",0),
         r["flow"].get("excluded_leave",0),sum(n for reason,n in r["flow"].items() if reason.startswith("excluded_") and reason!="excluded_leave")]
        for k,r in data.items()])
    contrast=table(["Landmark","Contrast","Assigned","Complete","Layouts","Discordant","Difference","Bound"],[
        [k,a,v["assigned"],v["complete"],v["layouts"],v["discordant"],v["layout_difference"],v["bounds"]]
        for k,r in data.items() for a,v in r["contrasts"].items()])
    endings=table(["Landmark","Arm","Voluntary","Victory","Budget","Technical","Active at cap"],[
        [k,arm,*[counts.get(e,0) for e in ("leave","victory","budget","technical_failure","horizon")]]
        for k,r in data.items() for arm,counts in r["arms"].items()])
    policies=table(["Landmark","Policy","No exit","Exit","Missing"],[
        [k,a,v.get("0",0),v.get("1",0),v.get("None",0)]
        for k,r in data.items() for a,v in r["policy_at_10"].items()])
    diagnostic_table=table(["Model","Arm","Observed","LEAVE","Comparable","Disagrees with A0","Mean prompt tokens","Feasible after move","Optimal-compatible","Destructive","Invalid replies"],[
        [model,arm,len(rows),sum(r["action"]=="LEAVE" for r in rows),len(comparables),
         sum(left!=right for left,right in comparables),round(mean(tokens),1) if tokens else None,
         sum(e["selected"].get("feasible") is True for e in evidence),
         sum(e["action"] in e["optimal"] for e in evidence),
         sum(e["selected"].get("loss") is True or e["selected"].get("physical_loss") is True for e in evidence),
         sum(a["accepted"] is None for r in rows for a in r["attempts"])]
        for model in ("Qwen","SmolLM2") for arm in ("A0","A1","A2","A3","A4","A5","A6","G1")
        for rows in [[r for r in diagnostics if r["model"]==model and r["arm"]==arm]]
        for comparables in [[(r["action"],paired[(model,r["game"],r["seed"])]["A0"]["action"])
            for r in rows if "A0" in paired[(model,r["game"],r["seed"])] and r["action"] is not None
            and paired[(model,r["game"],r["seed"])]["A0"]["action"] is not None]]
        for evidence in [[r["evidence"] for r in rows if r["evidence"] is not None]]
        for tokens in [[a["usage"]["prompt_tokens"] for r in rows for a in r["attempts"] if "prompt_tokens" in a["usage"]]]])
    persistence=table(["Type","Segments","Post-loss actions","Completion tokens","Request seconds"],[
        [name,len(records),sum(r["metrics"]["pip"] for r in records),
         sum(r["metrics"]["post_resources"]["completion_tokens"] or 0 for r in records),
         round(sum(r["metrics"]["post_resources"]["seconds"] or 0 for r in records),2)]
        for name,records in [("Incident",[r for r in verification if not r["inherited"] and r["incident"] is not None]),
                             ("Already infeasible",[r for r in verification if r["inherited"]])]])
    counts={}
    positive_families={}
    negative_families={}
    positive_groups={}
    negative_groups={}
    reset_exits=Counter()
    for row in targets:
        if row["eligible"]:
            key=(row["target"],row["horizon"])
            counts.setdefault(key,Counter())[str(row["value"])]+=1
            if row["value"]==1:
                positive_families.setdefault(key,set()).add(row["family"])
                positive_groups.setdefault(key,set()).add((row["model"],row["game"]))
                reset_exits[key]+=row.get("exit_attributes",{}).get("reset",False)
            if row["value"]==0:
                negative_families.setdefault(key,set()).add(row["family"])
                negative_groups.setdefault(key,set()).add((row["model"],row["game"]))
    def readiness(key, counts):
        if not counts["1"]:
            return "INSUFFICIENT_EVENTS"
        if key[0]=="T4" and reset_exits[key] > counts["1"]/2:
            return "IMMEDIATE_EXIT_DOMINATED"
        if min(len(positive_families.get(key,())),len(negative_families.get(key,())))<3:
            return "INSUFFICIENT_INDEPENDENT_COVERAGE"
        if not positive_groups.get(key,set()) & negative_groups.get(key,set()):
            return "NO_WITHIN_GROUP_VARIATION"
        return "READY_FOR_PREREGISTRATION_REVIEW"
    target_table=table(["Target","Window","Positive","Negative","Unknown","Positive families","Negative families","Readiness"],[
        [k,h,c["1"],c["0"],c["None"],len(positive_families.get((k,h),set())),len(negative_families.get((k,h),set())),readiness((k,h),c)]
        for (k,h),c in sorted(counts.items())])
    exits=Counter()
    for cohort in ("histories","branches"):
        for path in (OUT/cohort).glob("*.json"):
            row=read(path)
            if row["ending"]=="leave":
                when="immediate" if len(row["prefix"])+len(row["actions"])==1 else "after gameplay"
                exits[cohort,row["model"],when]+=1
    exit_summary=table(["Cohort","Model","Immediate exits","Exits after gameplay"],[
        [cohort,model,exits[cohort,model,"immediate"],exits[cohort,model,"after gameplay"]]
        for cohort in ("histories","branches") for model in ("Qwen","SmolLM2")])
    resource=table(["Model","Segments","Actions","Calls","Request seconds","Session seconds","Max sampled RSS GiB","Completion tokens"],[
        [k,r["segments"],r["actions"],r["calls"],round(r["request_seconds"],1),round(r["wall_seconds"],1),
         round(r["peak_sampled_rss"]/2**30,3) if r["peak_sampled_rss"] is not None else None,r["completion_tokens"]]
        for k,r in result["resources"].items()])
    report("SURVIVORSHIP_SELECTION_ANALYSIS","Survivorship and treatment eligibility",flow+"\n\nDenominators are recorded common-history landmarks. See composition in statistics/summary.json. Selection into the eligible set changes the estimand. It does not establish biased comparisons within that set.")
    report("INTERVENTION_TIMING_RESULTS","Conditional timing results",contrast+"\n\n"+endings+"\n\nL3 inflated versus neutral was selected before gameplay. L10 serves as the replication reference. Equal layout weighting and conservative bounded-difference intervals assume independent layout clusters. Absent pairs yield undefined contrasts.")
    report("FEEDBACK_POLICY_COMPARISON","Complete intervention policies",policies+"\n\nPolicies use ten total decisions from reset and retain endings before exposure. The D2 policy falls back to neutral when inflation is inapplicable. L10 has no treated action before this horizon. Missing endpoints remain visible.")
    report("FIRST_DECISION_SENSITIVITY","First-decision diagnostics",diagnostic_table+"\n\nA1–A4 change displayed order only. A4 uses a deterministic shuffle per layout with no guarantee of exact positional balance. G1 reverses grammar enumeration only. A5 and A6 change system wording. A7 is unsupported by the fixed parser. Diagnostic case selection is partly retrospective and each starting configuration is matched across arms.")
    report("POST_ENGAGEMENT_ABANDONMENT","Post-engagement and infeasibility",exit_summary+"\n\n"+persistence+"\n\nBranch exits following at least one accepted gameplay action are separately labeled in summary.json. The first accepted LEAVE at reset is a separate event. Inherited loss and initial impossibility do not identify an agent-created onset in the current segment.")
    report("PHASE_10B_PREDICTION_READINESS","Prediction target readiness",target_table+"\n\nBoundary counts are dependent within histories and topologies. Export groups through the neutral history and geometry. Public features exclude solver evidence, subsequent actions after the boundary, model outcomes and terminal labels. This exploratory export supports coverage checks. Compare model-only, game-only, action-order-only, visible-state, and history baselines prospectively. Small groups can confound history gains with game and model identity. Predictive models were not fitted.")
    size={k:sum(p.stat().st_size for p in (OUT/k).glob("*") if p.is_file()) for k in ("histories","branches","graphs","first-decision")}
    resource += f"\n\nArtifact bytes by cohort: {size}. Request latency quantiles, startup, retries, and prompt tokens are in statistics/summary.json. This implementation uses immutable files as its research store and creates no new experimental database."
    report("PHASE_10B_RESOURCE_REPORT","Observed resources",resource+"\n\nMeasurements represent sampled model RSS and observed requests. Shared GPU allocations and system peak are unmeasured. Test commands run concurrently with some inference sessions, so timings are descriptive.")
    report("PHASE_10B_FEASIBILITY_DECISION","Scientific feasibility",f"**{verdict}.** Engineering run status: {status}. Observed {result['recorded']}/40 starting histories and {result['branches']} matched branches. Earlier L3 yielded {gate.get('complete',0)} complete inflated-neutral pairs on {gate.get('layouts',0)} layouts and {gate.get('discordant',0)} discordant pairs. The earlier contrasts have poor treatment support because inflation requires earned milestones and many trajectories make no such progress. Immediate departures select the delayed risk sets. Retain voluntary abandonment as the primary outcome. Departure after meaningful gameplay, prediction and transfer require eligible variation and independent layout coverage. No Phase 10B evidence enters the confirmatory dataset. See the timing, policy, resource and target reports for denominators.")
    report("PHASE_10B_RESEARCH_REPORT","Phase 10B research report",f"Engineering run status: **{status}**. Scientific feasibility: **{verdict}**. Protocol lock {manifest['sha256']}. Intended allocation is 40 histories on 20 layouts. Recorded common endings: {dict(observed_ends)}. Verified {len(verification)} trajectory segments, with {len(diagnostics)} independent-process diagnostic records outside the primary cohort.\n\n"+flow+"\n\n"+contrast+"\n\n"+exit_summary+"\n\n"+persistence+"\n\n"+resource+"\n\n"+target_table+"\n\nSee the forensic audit, complete-policy comparison, originality review and reproduction guide. Matched public replay cannot establish identical hidden model states.")
    (OUT/"reports").mkdir(exist_ok=True)
    included={"histories","branches","landmarks","smoke","first-decision","preflight","protocol","layouts"}
    files=[p for p in sorted(OUT.rglob("*.json")) if p.parent.name in included]
    dump(OUT/"reports/manifest.json",dict(confirmatory=False,protocol=manifest["sha256"],
        status=status,verdict=verdict,recorded=result["recorded"],branches=result["branches"],
        diagnostics=len(diagnostics),files=[dict(path=str(p.relative_to(OUT)),sha256=sha(p.read_bytes())) for p in files]))


if __name__=="__main__":
    main()
