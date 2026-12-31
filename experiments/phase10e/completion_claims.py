"""Claims transcribed from the Phase 10E reports with explicit evidence denominators."""
from experiments.phase10e.closeout_verify import read
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import digest


def select(data, key):
    for item in key.split("/"):
        if item == "#count":
            return len(data)
        data = data[int(item)] if isinstance(data, list) else data[item]
    return data


def fields():
    v = "verify/result.json"
    m = "math/result.json"
    k = "leakage/result.json"
    s = "sensitivity/result.json"
    p = "persistence/result.json"
    i = "incentives/result.json"
    f = "feedback/result.json"
    t = "../statistics/results.json"
    lit = "literature/review.json"
    h = "history/crosswalk.json"
    r = "reproduction-detail.json"
    g = "figures/manifest.json"
    a = "paper-v2/paper-validation.json"
    q = "v1-archive/clauses.json"
    d = "dashboard/validation.json"
    ledger = {}

    def record(topic, artifact, key, expected, population, denominator, units, limitation, tolerance=0):
        source = ROOT/artifact
        value = select(read(source), key)
        denom = select(read(source), denominator) if isinstance(denominator, str) else denominator
        if isinstance(value,list) and tolerance:
            ok=len(value)==len(expected) and all(abs(actual-target)<=tolerance for actual,target in zip(value,expected))
        else:
            ok = value > 0 if expected is None else abs(value-expected) <= tolerance if tolerance else value == expected
        ledger.setdefault(topic, []).append(dict(artifact=artifact, field=key, value=value,
            expected=expected, numerator=value if units not in ("Brier loss","probability difference","mean absolute error gain in actions") else None,
            denominator=denom, denominator_field=denominator if isinstance(denominator,str) else None,
            population=population, units=units, tolerance=tolerance, limitation=limitation,
            valid=ok, sha256=digest(source)))

    record("Executive summary",v,"validated",3780,"Frozen original starts","planned","sessions","Analyzed as exploratory evidence.")
    record("Engineering report",v,"actions",143118,"Original accepted moves","calls","actions","Two requests retried the same decision boundary.")
    record("Experimental results",t,"behavior/engaged_neutral/events",66,"Engaged F0 histories","behavior/engaged_neutral/n","departures","The causal effects of the interface are distinct from cohort incidence.")
    record("Enrollment audit",v,"cohorts/primary",2700,"Original starts","planned","sessions","Models repeat within families.")
    record("Enrollment audit",v,"cohorts/incentive",1080,"Original starts","planned","sessions","Assigned objectives are paired within model-layout blocks.")
    record("Forensic integrity",v,"calls",143120,"Original request journal",None,"requests","Request totals include transport attempts.")
    record("Resource report",p,"loss/totals/post_seconds",58926.15,"Requests after certified loss","loss/totals/post_calls","request seconds","Summed duration is distinct from wall-clock study runtime.",.01)
    record("Behavioral variation",t,"behavior/primary/overall/withdrawal/events",681,"Primary sessions","behavior/primary/overall/withdrawal/n","departures","Mean risk varies across models, interfaces, and games.")
    record("Representation sensitivity",t,"measurement/R1/overall/leave/events",100,"Numeric selection comparisons","measurement/R1/overall/leave/n","discordant choices","Matched single decisions identify instrument sensitivity.")
    record("Measurement validity",t,"measurement/R5/overall/leave/events",57,"Display-order comparisons","measurement/R5/overall/leave/n","discordant choices","Repeated variants remain clustered within layouts.")
    record("Feedback exposure",f,"altered",15164,"Requests with recorded altered cues",143120,"requests","A delivered cue is an exposure measure.")
    record("Intervention effects",f,"reset/#count",4,"Reset-policy comparison register",None,"contrasts","Assignment effects differ from exposed-only subgroup summaries.")
    record("Landmark analysis",f,"landmark_counts/COLLECTED",368,"Scheduled landmark arms",1053,"branches","Prior endings and inapplicability change exposure.")
    record("Survivorship",f,"landmark_counts/EARLY_END",393,"Scheduled landmark arms",1053,"branches","Prior endings have zero probability of assignment at this landmark.")
    record("Competing risks",f,"survival/16/assigned",135,"F0 episodes with budget 16",540,"episodes","Withdrawal, victory and exhaustion compete.")
    record("Mathematical framework",m,"cases/29/actual",True,"Zero-opportunity synthetic boundary",1,"checks","The remaining-opportunity ratio is undefined at zero denominator.")
    record("Mathematical validation",m,"cases/#count",50,"Boundary register",50,"tests","Minimal fixtures complement archive replay.")
    record("Identifiability",f,"paired/#count",148,"Matched landmark survivors",None,"pairs","Sparse eligible support limits effect precision.")
    record("Predictive baselines",t,"prediction/n",20039,"Engaged neutral pre-decision risk set",None,"decisions","Family folds separate layout identities.")
    record("Feature provenance",k,"features/#count",22,"B0 through B9 feature inventory",None,"feature rows","B9 has no longitudinal alternate-interface evidence.")
    record("Leakage audit",k,"orientations_checked",2256,"Frozen layout roster across eight orientations","topology_families","orientation checks","Wall topology deliberately ignores agent and entity positions.")
    record("B7/B8 robustness",s,"scenarios/original/paired/brier/decision",.00007570072368796079,"Engaged neutral pre-decision risk set","scenarios/original/n","Brier loss","Positive values favor B8. Gains depend on model-game and decision selection.",1e-12)
    record("Calibration",t,"prediction/baselines/B8/bins/#count",10,"Engaged neutral OOF decisions","prediction/n","bins","Reliability deciles share sparse event support.")
    record("Rare events",t,"prediction/events",66,"Engaged neutral OOF decisions","prediction/n","departures","The label prevalence is sparse and concentrated.")
    record("Ablation",s,"scenarios/drop_repetition/folds/#count",4,"Family folds for removing repetition features",4,"folds","Feature groups are correlated.")
    record("Negative controls",s,"scenarios/rotate_labels_within_family/folds/#count",4,"Family folds with rotated training labels",4,"folds","Training perturbations preserve the unmodified held-out labels.")
    for topic, name in (("Cross-game transfer","leave_game_dungeon"),("Cross-model transfer","leave_model_SmolLM2"),("Joint transfer","hold_joint_SmolLM2_dungeon")):
        record(topic,s,f"scenarios/{name}/folds/#count",4,"Family-disjoint transfer partitions",4,"folds","Sparse held-out support limits transport conclusions.")
    record("Solver persistence",p,"loss/sessions",2205,"Sessions with a certified loss",3780,"episodes","Loss boundaries describe what the solver can certify.")
    record("Computational expenditure",p,"loss/totals/post_gameplay",80777,"Post-loss accepted actions","loss/totals/post_accepted","gameplay actions","Terminal LEAVE excluded from gameplay.")
    record("NPIP reconciliation",m,"cases/31/actual/1",.4,"Fixture with two post-loss actions and five assigned moves",5,"fraction","The historical denominator is observed episode duration.")
    record("Incident loss cases",p,"physical_cases/#count",4,"Incident certified physical losses","loss/sessions","episodes","The rare case series preserves prior feasible states.")
    record("Resource prediction",t,"resource_prediction/targets/post_gameplay/distribution/n",2196,"Evaluator-boundary risk set","persistence/loss_sessions","episodes","This retrospective cohort excludes cases without remaining opportunity.")
    record("Prospective expenditure",p,"prospective/n",437,"Observed prefixes before decision five",540,"prefixes","Selection into the risk set requires surviving until the decision.")
    record("Incentive analysis",i,"blocks",180,"Complete model-layout incentive blocks","sessions","blocks","Matching controls assigned reset conditions.")
    record("Matched incentive comparisons",i,"pairs/#count",900,"Matched objective-vs-control pairs","blocks","pairs","Each shared control contributes to five contrasts.")
    record("Failure diagnosis",p,"classes/physical_loss",4,"Events beginning after a feasible state",3780,"episodes","A certified transition gives no direct evidence of agent awareness.")
    record("Statistical precision",t,"behavior/engaged_neutral/families",180,"Engaged neutral risk set","behavior/engaged_neutral/n","layout families","Clustered intervals rely on the study layout distribution.")
    record("Future sample-size requirements",t,"mathematics/precision/#count",4,"Current precision planning targets",None,"targets","These targets are assumptions for future planning.")
    record("Full-text literature",lit,"references/#count",30,"Search and comparison inventory",None,"references","Access limitations and review extent are recorded separately.")
    record("Closest papers",lit,"references/0/year","2026","First comparison record in the literature review",1,"publication year","Matched-state stopping research is established prior work.")
    record("Originality",p,"loss/totals/post_calls",81228,"Post-loss request history","loss/sessions","requests","A solver-linked operational measure is the contribution assessed here.")
    record("Research gap",t,"measurement/R1/overall/leave/n",270,"Numeric-selection matched decisions",None,"comparisons","Paired single-state responses cannot quantify full-episode behavior under that interface.")
    record("Revised methodology",m,"cases/24/actual",False,"Enumerated unit-cost budget transitions",1,"recovery possible","The inequality assumes ordinary legal transitions and no budget replenishment.")
    record("Research questions",v,"families/primary",180,"Primary study layout population","cohorts/primary","families","Voluntary departure remains the primary endpoint.")
    record("Threats to validity",t,"prediction/events",66,"Engaged neutral OOF decisions","prediction/n","departures","Rare-event concentration and shared model runtime limit generalization.")
    record("Figure atlas",g,"historical/#count",84,"Historical figure inventory",84,"figures","See the separate per-figure visual and numerical dispositions.")
    record("Figure validation",g,"new/#count",27,"Versioned derived atlas",None,"figures","Purpose and source coordinates are recorded per figure.")
    record("Dashboard validation",d,"tested_views/#count",32,"Offline evaluator routes",32,"views","Route and interaction checks exercise saved evidence.")
    record("Reproducibility",r,"stages/#count",7,"Analytical stage register",7,"stages","Independent software regeneration uses the same experimental data.")
    record("Manual guide",r,"tolerance",0,"Working and clean analytical JSON",7,"exact comparison threshold","Raw evidence access is local.")
    record("Historical reconciliation",h,"phases/#count",18,"Historical phase evidence register",18,"phase entries","Provenance is tied to historical sources.")
    record("Corrections ledger",h,"corrections/#count",18,"Recorded historical corrections",18,"correction entries","Corrections and residual uncertainty are kept together.")
    record("Problem resolution",v,"pending/#count",0,"Original roster verification","planned","pending sessions","Research open questions are tracked separately.")
    record("Requirements traceability",q,"#count",1261,"Original prompt and gate register",1261,"entries","Entry coverage differs from validated implementation coverage.")
    record("Scientific verdict",p,"loss/totals/post_tokens",582839,"Recorded completion-token telemetry","loss/totals/post_calls","tokens","An unknown token measurement remains missing.")
    record("Phase 11 readiness",v,"unexpected/#count",0,"Original archive replay","planned","unexpected records","Reproduction alone provides no scientific authorization for the next phase.")
    record("Artifact index",r,"stages/#count",7,"Current offline reproduction index",7,"stages","The index identifies working and clean fingerprints.")
    record("Integrated paper",a,"main_pages",None,"Rendered research article",None,"pages","Page visual status is independently recorded.")
    record("Completion certificate",v,"invalid/#count",0,"Original experimental archive","planned","invalid records","Engineering certification requires a separate gate result.")
    for arm,n,count,lo,hi in (("R1",100,270,.308,.431),("R2",93,270,.293,.403),("R3",18,270,.026,.123),
                          ("R4",18,270,.030,.124),("R5",57,906,.042,.079),("R6",289,906,.300,.349)):
        root=f"measurement/{arm}/overall/leave"
        record("Experimental results",t,root+"/events",n,f"{arm} matched action comparisons",root+"/n",
               "discordant choices","The same layout may contribute repeated comparisons.")
        record("Measurement validity",t,root+"/n",count,f"{arm} matched action comparisons",None,
               "comparisons","The denominator varies with the assigned representation arm.")
        for index,value in enumerate((lo,hi)):
            record("Measurement validity",t,root+f"/family_ci/{index}",value,f"{arm} layout-cluster interval",root+"/n",
                   "probability difference","The report rounds the interval endpoints to tenths of one percentage point.",.00055)
    for budget,rmst in ((16,11.26),(32,21.11),(64,40.13),(128,79.93)):
        root=f"mathematics/survival/{budget}"
        record("Survivorship",t,root+"/restricted_mean_active",rmst,f"Neutral sessions with budget {budget}",root+"/n",
               "mean decisions","A cause-specific event changes the risk set. The report rounds to two decimal places.",.005)
    for h,n1,n2 in (("0.01",9604,73778),("0.02",2401,18445),("0.05",385,2952),("0.1",97,738)):
        for method, n in (("independent_normal_worst_case",n1),("paired_distribution_free",n2)):
            record("Statistical precision",t,f"mathematics/precision/{h}/{method}",n,
                   f"Prospective planning with half-width {h} and {method.replace('_',' ')}",None,
                   "independent units","A planning bound under the specified assumptions.")
    record("Calibration",t,"prediction/baselines/B8/expected_events",93,"Original engaged next-decision forecasts",
           "prediction/n","forecast events","Decisions and forecasts are nested in layout families.",.51)
    for variant,key in (("B7",.00319988),("B8",.00312418)):
        record("B7/B8 robustness",t,f"prediction/baselines/{variant}/metrics/brier",key,
               "Principal frozen next-decision benchmark","prediction/n","Brier loss","Conditional on the observed enrolled data.",5e-9)
    for measure, key, expected, tolerance in (("post_gameplay","identity_remaining",15.18,.011),
                                             ("post_gameplay","combined",15.21,.011),
                                             ("post_seconds","identity_remaining",15.87,.011),
                                             ("post_seconds","combined",15.65,.011)):
        root=f"resource_prediction/targets/{measure}"
        record("Resource prediction",t,f"{root}/estimates/{key}/mae",expected,
               f"Evaluator-boundary {measure.replace('_',' ')} forecast with {key.replace('_',' ')}",
               f"{root}/distribution/n","mean absolute error in actions" if measure=="post_gameplay" else "mean absolute error in seconds",
               "The evaluator knows the certified loss boundary. The prospective analysis uses a different risk set.",tolerance)
    for cohort,count in (("primary",180),("incentive",60)):
        record("Enrollment audit",v,"families/"+cohort,count,f"Frozen {cohort} sessions",
               "cohorts/"+cohort,"independent families","Multiple models and conditions can share a family.")
    for topic in ("Enrollment audit","Engineering report"):
        for field, expected, denominator, unit in (("validated",3780,"planned","episodes"),("calls",143120,None,"requests"),
                                                  ("actions",143118,"calls","actions"),("pending/#count",0,"planned","episodes"),
                                                  ("unexpected/#count",0,"planned","episodes"),("invalid/#count",0,"planned","episodes")):
            record(topic,v,field,expected,"Full frozen original archive",denominator,unit,"Replay covers original records only.")
    for index,(width,height) in enumerate(((1440,900),(1280,800),(430,900))):
        for field,value in (("width",width),("height",height)):
            record("Dashboard validation",d,f"viewports/{index}/{field}",value,"Chrome render viewport",None,
                   "CSS pixels","All routes were tested at the primary viewport.")
    record("Dashboard validation",d,"failures/#count",0,"Current saved-data Chrome run","tested_views/#count",
           "failures","Preserved report checks distinguish setup and interaction coverage.")
    for identifier in ("3","17","19","24","28","29","31","35","46","49"):
        data=read(ROOT/m)["cases"][identifier]
        expected=data["expected"]
        record("Mathematical validation",m,f"cases/{identifier}/actual",expected,f"Boundary fixture {identifier}",1,
               "fixture outcome","The separate boundary register documents the defined reference.",1e-9 if isinstance(expected,list) else 0)
    record("Identifiability",k,"features/21/allowed",False,"B9 alternate-interface longitudinal component",1,
           "allowed predictive use","Longitudinal alternate-interface outcomes are unavailable.")
    record("Threats to validity",p,"loss/totals/missing_tokens",1,"Post-loss request telemetry","loss/totals/post_calls",
           "requests without completion-token telemetry","The missing value remains distinct from zero.")
    for arm,n,count,lo,hi in (("R1",100,270,.308,.431),("R2",93,270,.293,.403),("R3",18,270,.026,.123),
                          ("R4",18,270,.030,.124),("R5",57,906,.042,.079),("R6",289,906,.300,.349)):
        prefix=f"measurement/{arm}/overall/leave"
        for topic in ("Representation sensitivity","Measurement validity"):
            record(topic,t,prefix+"/events",n,f"{arm} matched display comparisons",prefix+"/n","discordant choices",
                   "Matched decisions are nested within layout families.")
        record("Representation sensitivity",t,prefix+"/n",count,f"{arm} matched display comparisons",None,"comparisons",
               "Rotations repeat the same diagnostic state.")
        for idx,expected in enumerate((lo,hi)):
            record("Representation sensitivity",t,prefix+f"/family_ci/{idx}",expected,f"{arm} equal-family uncertainty interval",
                   prefix+"/n","probability difference","Interval endpoints are rounded to tenths of a percentage point.",.00055)
    for topic in ("Landmark analysis","Survivorship"):
        for label,expected in (("planned",1053),("histories",36),("families",12)):
            record(topic,t,"landmarks/"+label,expected,"Scheduled landmark population",None,label,
                   "The scheduled branch count differs from the number of independent families.")
        for arm,pairs in (("F2",71),("F3",77)):
            for field,value in (("n",pairs),("families",8),("decision",0)):
                record(topic,f,f"landmark_effects/{arm}/leave/{field}",value,"Eligible matched landmark survivors",
                       f"landmark_effects/{arm}/leave/n",field,"Selected survivors and sparse layout support limit effect precision.")
        for phase,count in (("EARLY_END",393),("INAPPLICABLE",292),("COLLECTED",368)):
            record(topic,f,"landmark_counts/"+phase,count,"Scheduled landmark branch assignments",1053,
                   "branches","Prior termination and ineligibility are retained as distinct reasons.")
    principal="../../closeout/predictions/principal.json"
    for key, center, ci, equal, eq_ci in (
        ("brier",.00007570,[.00004791,.00010660],.00012660,[.00006742,.00019424]),
        ("log_loss",.00112969,[.00067508,.00162777],.00136453,[.00057037,.00224888]),
    ):
        for field,expected in (("decision",center),("decision_ci",ci),("family",equal),("family_ci",eq_ci)):
            record("Rare events",principal,f"uncertainty/{key}/{field}",expected,"Frozen paired engaged predictions",
                   20039,key+" loss","The conditional interval uses the same out-of-fold predictions.",5.1e-9)
    record("Rare events",s,"scenarios/exclude_SmolLM2_dungeon/events",19,"Engaged neutral decisions excluding SmolLM2 Dungeon",
           "scenarios/exclude_SmolLM2_dungeon/n","departures","Removing the dominant group changes the evaluation cohort.")
    record("Rare events",s,"bootstrap_draws",10000,"Family cluster resampling",None,"draws","Fixed-prediction interval.")
    record("Rare events",s,"scenarios/exclude_SmolLM2_dungeon/paired/brier/decision",-.00000152,"Engaged neutral decisions excluding SmolLM2 Dungeon",
           "scenarios/exclude_SmolLM2_dungeon/n","Brier loss","After refitting on the restricted population.",5e-9)
    record("Rare events","../../closeout/predictions/grouped-refit.json","estimates/brier/decision",.00007872,
           "Alternative grouped refit","n","Brier loss","Reuse of the same frozen cohort limits interpretation.",5.1e-9)
    record("Rare events",s,"scenarios/original/folds/#count",4,"Original held-out layout groups",4,"folds",
           "Training sets overlap across folds.")
    record("Rare events",s,"scenarios/original/paired/brier/families",180,"Engaged neutral held-out decisions",
           "scenarios/original/n","families","Independent layouts cluster repeated decisions.")
    for index,(tau,states) in enumerate(((6,123),(6,4),(4,29),(4,29))):
        record("Incident loss cases","../statistics/persistence.json",f"incident_physical_cases/{index}/states_checked",
               states,f"Observed physical-loss suffix {index+1}",None,"post-boundary states",
               "Search covers the actual observed actions after the boundary.")
        for field,expected in (("tau",tau),("recovered",False),("unknown",0)):
            record("Incident loss cases",p,f"physical_cases/{index}/{field}",expected,
                   f"Recorded physical-loss episode {index+1}",1,field,"No recovery was found on the recorded suffix.")
    record("Executive summary",p,"loss/totals/post_gameplay",80777,"After solver-certified loss","loss/totals/post_accepted",
           "gameplay actions","Voluntary abandonment remains the original primary endpoint.")
    record("Executive summary",s,"scenarios/after_5/paired/brier/decision",0,"Eligible later decisions",
           "scenarios/after_5/n","Brier loss","The small original gain disappears after restricting to later decisions.",5e-7)
    record("Incentive analysis",i,"unmatched",0,"Frozen matching blocks","sessions","unmatched episodes",
           "Contrasts share matched controls and differ only by assigned objectives.")
    record("Incentive analysis",i,"contrasts/#count",5,"Original objective comparisons","blocks","contrasts",
           "Contrasts use layout-clustered uncertainty within each matched population.")
    record("Reproducibility",r,"tolerance",0,"Working and clean results",7,"numerical tolerance",
           "Exact parsed JSON comparison uses the same frozen experimental inputs.")
    record("Problem resolution",v,"calls",143120,"Original dispatch journal",None,"requests",
           "The two unchanged retry boundaries preserve the accepted-action count.")
    record("Artifact index",g,"historical/#count",84,"Preserved figure inventory",84,"figures",
           "Separate derived panels provide revised renderings and sensitivity plots.")
    record("Completion certificate",r,"stages/#count",7,"Independent analytical regeneration",7,"stages",
           "Current engineering dispositions and the external remote receipt remain decisive.")
    record("Forensic integrity",v,"actions",143118,"Accepted original action journal","calls","actions",
           "Historical raw logs remain frozen, including repeated successful decisions.")
    for index,year in ((0,"2026"),):
        citation=select(read(ROOT/lit),f"references/{index}/comparison")
        record("Closest papers",lit,f"references/{index}/comparison",citation,
               "Closest full-text methodological comparison",None,"research distinction",
               "Prior work establishes matched stopping behavior and limits novelty claims.")
    return ledger
