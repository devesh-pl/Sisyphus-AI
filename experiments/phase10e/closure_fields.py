"""Additional clause-specific predicates over the independently recorded evidence."""
from urllib.parse import urlparse

from experiments.phase10e.closeout_verify import read
from experiments.phase10e.completion import ROOT
from experiments.phase10e.completion_claims import select
from experiments.phase10e.design import ROOT as REPO, digest


def review(row, attach):
    section = row["source_section"]
    item = int(row["id"].split("-")[1])
    def accept(path, fields, predicate, procedure, impl):
        file = ROOT/path
        if not file.exists():
            return
        data = read(file)
        values = [select(data, field) for field in fields]
        if predicate(*values):
            attach(row,file,fields,{f: len(v) if isinstance(v,(dict,list)) else v for f,v in zip(fields,values)},impl,procedure,row["original_requirement"])
    inventory="convergence/inventory.json"
    inspector="experiments/phase10e/closure_inventory.py"
    if section==1 or section==24 and item in (2,3,4):
        key = {2:"branch",3:"head",4:"remote",5:"remote_head",6:"porcelain",7:"porcelain",8:"archive_files",
               9:"checkpoints",10:"inference_processes",11:"jobs",12:"resources/free_bytes",13:"resources/additional_bytes",
               14:"hashes/dependencies",20:"hashes/phase_reports",24:"hashes/final_modules",25:"hashes/closeout_modules",
               27:"hashes/frontend_api",28:"hashes/tests"}.get(item) if section==1 else {2:"branch",3:"remote",4:"identity"}[item]
        if key is not None:
            def valid(v):
                if key=="branch":return v=="main"
                if key in ("head","remote_head"):return v==read(ROOT/"authorization-v3.json")["starting_commit"]
                if key=="remote":return v=="https://github.com/devesh-pl/Sisyphus-AI.git"
                if key=="identity":return v=="devesh-pl"
                if key=="porcelain":return isinstance(v,list)
                if key=="inference_processes":return v==[]
                if key=="jobs":return len(v)==2 and all("state = not running" in a for a in v.values())
                if key=="archive_files":return v==len(read(ROOT.parent/"audit/input.json")["files"])
                if key=="checkpoints":return v==len(read(ROOT/"sensitivity/result.json")["scenarios"])
                if key.startswith("hashes/"):return bool(v) and all(len(h)==64 for h in v.values())
                if key.endswith("free_bytes"):return v>=8000000000
                return 0<v<12000000000
            accept(inventory,[key],valid,"Inspect repository, processes, file inventory and storage",inspector)
    if section==3 and item in (2,3,4,5,6):
        keys={2:"resources/ceiling_bytes",3:"resources/additional_bytes",4:"resources/free_bytes",5:"baseline_sha256",6:"resources/additional_bytes"}
        tests={2:lambda v:v==12000000000,3:lambda v:0<v<10000000000,4:lambda v:v>=8000000000,
               5:lambda v:v==digest(REPO/"outputs/phase-10e/manifests/resource-baseline.json"),
               6:lambda v:v>=read(ROOT/"validation/resources-v2.json")["sample"]["additional_bytes"]}
        accept(inventory,[keys[item]],tests[item],"Read cumulative project and disk accounting",inspector)
    if section==7 and item in (20,65,67,68,70,71):
        import numpy as np
        file="math/result.json"
        if item==20:
            accept(file,["cases/6/actual","cases/6/expected"],lambda a,b:a==b==[1,1],
                   "Evaluate unit survival when all event hazards are zero","experiments/phase10e/completion_math.py")
        else:
            def check(cases, tolerance):
                return set(cases)=={str(i) for i in range(1,51)} and all(np.allclose(c["expected"],c["actual"],
                    rtol=tolerance["relative"],atol=tolerance["absolute"]) for c in cases.values())
            accept(file,["cases","tolerance"],check,"Compare every identified fixture to its numerical reference","experiments/phase10e/completion_math.py")
    if section==8 and item in (23,31,33,34,35,36):
        paths={5:"features",23:"mutations/solver",31:"mutations/heldout_label_changes_target_only",
            33:"fit_rules/frozen_tuning",34:"mutations/future_suffix_cannot_change_public_prefix",
            35:"subgroup_provenance/3",36:"mutations/intervention_result"}
        predicates={5:lambda v:all(f["available"] for f in v),33:lambda v:"reported in full" in v,
            35:lambda v:v["availability"]=="retrospective" and "every event-positive deletion" in v["fitting"]}
        accept("leakage/result.json",[paths[item]],predicates.get(item,lambda v:v is True),
            "Inspect frozen split, predictor timing and mutation record","experiments/phase10e/completion_leakage.py")
    if section==10 and item in (24,25,27,40,41):
        fields={24:["loss/metrics/npip_obs","loss/metrics/npip_budget"],25:["loss/metrics/npip_obs","loss/metrics/npip_budget"],
                27:["loss/totals/post_calls","loss/totals/post_accepted"],40:["loss/duration_quantiles"],
                41:["loss/duration_quantiles","loss/metrics/post_gameplay/decision"]}
        if item==27:test=lambda a,b:a>=b>0
        elif item in (24,25):test=lambda a,b:a["n"]==b["n"] and a["decision"]!=b["decision"]
        else:test=lambda a,*rest:len(a)==5 and sorted(a)==a and all(x>=0 for x in rest)
        accept("persistence/result.json",fields[item],test,"Check replayed suffix counts, means and quantiles",
               "experiments/phase10e/completion_analysis.py")
    if section==12 and item in (16,17,18,24,44):
        cause={16:"leave",17:"victory",18:"budget"}.get(item)
        if cause:
            accept("feedback/result.json",["risk_sets"],lambda d:any(r["retired"].get(cause,0)>0 for r in d.values()),
                   "Count earlier terminal outcomes by landmark","experiments/phase10e/completion_analysis.py")
        elif item==24:
            accept("feedback/result.json",["paired"],lambda d:all(r["remaining"]>=r["followup"] for r in d),
                   "Check available budget against observed follow-up in each matched pair","experiments/phase10e/completion_analysis.py")
        else:
            accept("feedback/result.json",["post_treatment_sensitivity"],lambda d:all({"engaged_both","exposed_left"}<=v.keys() for v in d.values()),
                   "Inspect selected subgroup contrasts across all reset comparisons","experiments/phase10e/completion_analysis.py")
    if section==15 and item in (2,3,4,5,28,42,59):
        file="literature/bibliographic-verification.json"
        def criterion(records):
            if item in (4,5):
                host="arxiv.org" if item==4 else "aclanthology.org"
                return any(urlparse(r["full_text_url"]).hostname==host for r in records)
            if item in (2,28,42):return all(r["official_url"].startswith("https://") and r["venue"] and r["authors"] and r["accessed"] for r in records)
            if item==3:return all(r["full_text_url"].startswith("https://") for r in records)
            return all(r["relationships"] for r in records)
        accept(file,["records"],criterion,"Check primary-source metadata, source locations and recorded comparisons",
               "experiments/phase10e/completion_paper.py")
    structural="convergence/structural.json"
    structure_impl="experiments/phase10e/closure_structural.py"
    if section==6 and 11<=item<=24:
        from experiments.phase10e.closure_structural import FIELDS
        field=FIELDS[item-11]
        accept(structural,["fields/"+field],lambda v:v["rows"]==v["original_ids"]==1261,
               "Check field presence on every original identifier, with explicit nullable dispositions",structure_impl)
    if section==4 and item in (10,11,12) or section==6 and item==10:
        accept(structural,["coverage","unique_ids","original_sha256"],lambda a,b,c:a==b==1261 and c==digest(ROOT/"v1-archive/clauses.json"),
               "Compare ordered source identities, original text and parent gate against the frozen ledger",structure_impl)
    if section==1 and (15<=item<=19 or 21<=item<=23 or item in (26,29)):
        path=REPO/row["original_requirement"]
        accept(structural,["files/"+row["id"]],lambda v:v["sha256"]==digest(path) and v["bytes"]==path.stat().st_size,
               "Inspect the requested source or report and match its digest",structure_impl)
    if section==16:
        historical={35:0,36:1,37:2,42:4,43:8,46:5,48:6,49:10,50:13,51:14,52:15}
        if item in historical:
            def supported(v):
                return v["sha256"]==digest(REPO/v["source"]) and bool(v["correction"])
            accept(structural,["corrections/"+str(historical[item])],supported,
                   "Reconcile the specific historical claim with its source and recorded correction",structure_impl)
    if section==0 and item not in (35,36):
        gate=row["parent_gate"]
        path=ROOT/"convergence/independent-gates.json"
        if path.is_file():
            def independent(g):
                source=ROOT.parent/g["artifact"]
                if not source.is_file():
                    source=REPO/g["artifact"]
                return (g["passed"] is True and g["validator_sha256"]==digest(REPO/"experiments/phase10e/final_gates.py")
                    and g["artifact_sha256"]==digest(source) and not g.get("validation",{}).get("failed_checks"))
            accept("convergence/independent-gates.json",["gates/"+gate],independent,
                   "Reconcile independent gate output with its executed validator and current evidence bytes",structure_impl)

    if row["id"]=="S18-002":
        file=ROOT/"requirements/authorship-decision.json"
        source=ROOT/"paper-v3/paper-source/article.md"
        headings=source.read_text().splitlines()[:2]
        if file.is_file():
            decision=read(file)
            if (decision["id"]==row["id"] and decision["title"]==headings
                    and decision["authorship_verified"] is False and decision["article_sha256"]==digest(source)
                    and decision["decision"]=="Retain the manuscript unsigned during Phase 10E. Defer the author byline until publication preparation."):
                attach(row,file,["title","decision","authorship_verified","article_sha256"],decision["decision"],
                       "experiments/phase10e/closure_fields.py","Compare the unsigned editable article with the authorized title and decision",
                       "Verify title and preserve the explicit Phase 10E byline deferral","Verified authorship remains a publication requirement.")
                row.update(status="AUTHORIZED_DEFERRAL")
    if section==25:
        measurements={
            16:("verify/result.json","validated",3780),17:("integrity.json","new_dispatches",0),
            20:("integrity.json","new_dispatches",0),22:("convergence/inventory.json","inference_processes",[]),
            39:("paper-v3/publication.json","documents/article/pages",20),
            42:("literature/bibliographic-verification.json","checked",30),
            45:("paper-v3/publication.json","documents/appendix/pages",11),
            49:("validation/test-executions.json","browser/views",32),
            54:("validation/test-executions.json","python/tests",332),
            55:("validation/test-executions.json","browser/exit_status",0),
            56:("math/result.json","cases/#count",50),
            57:("leakage/result.json","mutations/#count",26),
            58:("convergence/validation.json","scenarios",121),
            65:("convergence/inventory.json","resources/additional_bytes",None),
            66:("convergence/inventory.json","resources/free_bytes",None),
            70:("convergence/inventory.json","head",read(ROOT/"authorization-v3.json")["starting_commit"])}
        if item in measurements:
            file,key,reference=measurements[item]
            accept(file,[key],lambda v:v==reference if reference is not None else
                   (0<v<12000000000 if item==65 else v>=8000000000),
                   "Read the measured handoff value from its canonical verified artifact","experiments/phase10e/closure_fields.py")
    if section==14 and item in (79,80,103):
        key={79:"metric-sort",80:"metric-pagination",103:None}[item]
        if key:
            accept("dashboard/browser-results.json",["tested_controls","failures"],lambda controls,fail:key in controls and not fail,
                   "Execute Chrome table controls","frontend/tests/phase10e_completion.mjs")
    if section==7 and item==13:
        accept("math/result.json",["tolerance/relative","tolerance/absolute"],lambda rel,atol:rel==1e-7 and atol==1e-9,
               "Read both tolerances used by the boundary suite","experiments/phase10e/completion_math.py")
    if section==15:
        comparison={11:("liu","eight environments"),12:("bogdanov","20-step"),13:("gupta","explicit stopping"),
            14:("tales","text games"),15:("gupta","payoff"),16:("shi","trajectory prediction"),
            17:("zheng","matched rotation"),18:("wei","token sensitivity"),19:("hou","unbounded"),
            20:("cantelli","expenditure"),21:("chen","blocker evidence"),22:("monti","infeasibility"),
            23:("bogdanov","hazards"),25:("zhang","misleading"),26:("cantelli","simulated continuation"),
            61:("gupta","explicit stopping"),63:("zheng","game actions"),64:("monti","infeasibility"),
            65:("monti","recorded continuation"),66:("cantelli","expenditure"),67:("shi","prediction"),
            72:("cantelli","production exchange-rate")}
        if item in comparison:
            key,phrase=comparison[item]
            file="literature/bibliographic-verification.json"
            records=read(ROOT/file)["records"]
            index=next(i for i,r in enumerate(records) if r["key"]==key)
            accept(file,[f"records/{index}"],lambda r:phrase in r["relationships"] and r["review_section"] and r["official_url"],
                   "Inspect the specific prior study, its reviewed section and its methodological relationship to Phase 10E",
                   "experiments/phase10e/closure_fields.py")
    if section==18 and item==84:
        from experiments.phase10e.final_gates import document_verified
        article=(ROOT/"paper-v3/paper-source/article.md").read_text()
        if document_verified(ROOT) and "Removing SmolLM2 Dungeon leaves an interval spanning zero" in article:
            fields=["scenarios/exclude_SmolLM2_dungeon/paired/brier/decision_ci",
                    "scenarios/original/paired/brier/decision_ci"]
            accept("convergence/scenario-results.json",fields,lambda excluded,overall:excluded[0]<=0<=excluded[1] and overall[0]>0,
                   "Compare the two corrected layout-bootstrap intervals to the publication's interpretation",
                   "experiments/phase10e/convergence_validation.py")
    if section==18 and item in (7,40,41,85):
        from experiments.phase10e.final_gates import document_verified
        article=ROOT/"paper-v3/paper-source/article.md"
        phrases={7:"Do repeated actions after an objective becomes unreachable",
                 40:"Training-only estimation precedes all held-out calibration diagnostics.",
                 41:"positive-family deletions",85:"the equal-layout interval spans zero"}
        lines=article.read_text().splitlines()
        match=next((line for line in lines if phrases[item] in line),None)
        if match and document_verified(ROOT):
            if item==40:
                path="convergence/prediction/principal.json"
                fields=["scores/B8/calibration_deciles","events"]
                test=lambda deciles,events:len(deciles)==10 and sum(d["events"] for d in deciles)==events
            elif item==41:
                path="convergence/validation.json"
                fields=["scenarios","sensitivity_fits"]
                test=lambda scenarios,fits:scenarios==121 and fits==960
            elif item==85:
                path="convergence/scenario-results.json"
                fields=["scenarios/after_5/paired/brier/family_ci","scenarios/after_10/paired/brier/decision_ci"]
                test=lambda a,b:a[0]<=0<=a[1] and b[0]<=0<=b[1]
            else:
                path="paper-v3/publication.json"
                fields=["documents/article/source_sha256"]
                test=lambda sha:sha==digest(article)
            accept(path,fields,test,"Review this manuscript passage against its current evidence: "+phrases[item],
                   "experiments/phase10e/closure_fields.py")
    if section in (24,25,26):
        from experiments.phase10e.closure_structural import published_obligations
        mapping=published_obligations()
        path=mapping.get(row["id"])
        if path:
            accept("requirements/shared-evidence.json",["artifacts/"+row["id"]],
                   lambda record:record["path"]==path and (REPO/path).is_file() and record["bytes"]>0,
                   "Verify the artifact bytes at the independently confirmed baseline revision",
                   "experiments/phase10e/closure_structural.py")
    if section==26:
        gate={5:"G01",6:"G10",7:"G12",8:"G22",9:"G20",10:"G29",11:"G33",12:"G32",13:"G32",
              14:"G26",17:"G03",18:"G38"}.get(item)
        if gate:
            def check_gate(record):
                source=ROOT.parent/record["artifact"]
                if not source.is_file():
                    source=REPO/record["artifact"]
                return (record["passed"] is True and record["artifact_sha256"]==digest(source)
                        and record["validator_sha256"]==digest(REPO/"experiments/phase10e/final_gates.py")
                        and not record.get("validation",{}).get("failed_checks"))
            accept("convergence/independent-gates.json",["gates/"+gate],check_gate,
                   "Reconcile the acceptance summary to the specific independently evaluated engineering gate",
                   "experiments/phase10e/closure_structural.py")
