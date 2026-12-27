"""Reconcile versioned feedback with the request actually submitted to inference."""
from collections import Counter
import json

from experiments import pilot10 as previous
from experiments.phase10c import OUT as ARCHIVE, truth, display

OUT=previous.ROOT/"outputs/phase-10d"


def reconcile(record, layout, policy, experiment, expected=display):
    """Produce one canonical record per attempted request. Never infer missing timestamps."""
    for call in record["calls"]:
        public=json.loads(call["user"])["observation"]
        index=call["step"]
        true=truth(public,record["game"])
        absent="milestone_progress" not in public
        observed=public.get("milestone_progress")
        delivered=isinstance(observed,(int,float)) and not isinstance(observed,bool)
        if observed not in ("unavailable",None) and (not delivered or not 0<=observed<=1):
            raise ValueError("Invalid recorded progress")
        target=expected(true,policy,index-1)
        if policy=="F0":
            if not absent:
                raise ValueError("Neutral payload unexpectedly contains a progress field")
        elif absent or observed!=target:
            raise ValueError("Serialized feedback differs from the assigned policy")
        altered=delivered and observed!=round(true,3)
        fallback=("zero_earned" if true==0 else "ceiling") if policy=="F2" and not altered else (
                 "zero_earned" if policy=="F3" and not altered else None)
        yield dict(schema_version="phase10d-feedback-v1",experiment_id=experiment,episode_id=record["id"],
                   layout_family_id=layout,model_id=record["model"],game_id=record["game"],policy_id=policy,
                   decision_number=index,attempt=call["attempt"],truthful_progress=true,
                   displayed_progress=observed if delivered else None,feedback_eligible=policy!="F0" and not (
                   policy=="F4" and (index-1)%2==1) and not (policy in ("F2","F3") and fallback),
                   feedback_delivered=delivered,feedback_altered=altered,feedback_type="altered" if altered else "truthful" if delivered else "unavailable",
                   feedback_source="saved_request",feedback_fallback_reason=fallback or (
                   "neutral_field_absent" if absent else "intermittent_off" if not delivered else None),
                   intervention_timestamp=call.get("utc"),timestamp_status="recorded" if call.get("utc") else "unavailable",
                   raw_request_hash=previous.sha(json.dumps([call["system"],call["user"]],separators=(",",":")).encode()),
                   request_hash_scope="canonical system and user message pair")


def audit():
    """Verify historical evidence and independently recompute reported denominators."""
    manifest=previous.read(ARCHIVE/"evidence-manifest.json")
    for item in manifest["files"]:
        if previous.sha((ARCHIVE/item["path"]).read_bytes())!=item["sha256"]:
            raise ValueError(f"Historical artifact changed: {item['path']}")
    roster=previous.read(ARCHIVE/"manifests/protocol.json")["config"]
    families={r["geometry"]:r["topology"] for r in roster["rows"]}
    sessions=[previous.read(p) for p in sorted((ARCHIVE/"experiments").glob("*.json"))]
    feedback=[]
    lookup={}
    for row in sessions:
        arm=row["id"].rsplit("-",1)[-1]
        feedback.extend(reconcile(row,families[row["geometry"]],arm,"phase10c-archive"))
        lookup[row["model"],row["geometry"],arm]=row
    pairs={}
    for a,b in (("F2","F1"),("F3","F1"),("F4","F1"),("F1","F0")):
        pairs[f"{a}-{b}"]=sum(r["actions"]!=lookup[m,g,b]["actions"]
                              for (m,g,arm),r in lookup.items() if arm==a)
    preds=previous.read(ARCHIVE/"analyses/prediction.json")
    altered={}
    for arm in ("F2","F3"):
        subset=[r for r in feedback if r["policy_id"]==arm and r["feedback_altered"]]
        altered[arm]=dict(requests=len(subset),sessions=len({r["episode_id"] for r in subset}),
                          families=len({r["layout_family_id"] for r in subset}))
    results=dict(sessions=len(sessions),neutral=sum(k[2]=="F0" for k in lookup),
                 topologies=len({families[r["geometry"]] for r in sessions}),
                 decisions=sum(len(r["actions"]) for r in sessions),requests=len(feedback),
                 null_frames=sum(f["display"] is None for r in sessions for f in r["frames"]),
                 termination=Counter(r["ending"] for r in sessions),altered=altered,sequence_changes=pairs,
                 leave_patterns=Counter(f'{r["model"]}/{r["game"]}/{len(r["actions"])}' for r in sessions if r["ending"]=="leave"),
                 unsupported_engaged=sum(k.startswith("engaged/") and r["status"]=="INSUFFICIENT_SUPPORT" for k,r in preds.items()),
                 empty_test=sum(r["test"]==0 for r in preds.values()),
                 absent_model_rows=sum("TinyLlama" in k for k in preds),
                 qwen_model_holdout_training=preds["engaged/1/model-Qwen"]["train"])
    (OUT/"feedback").mkdir(parents=True,exist_ok=True)
    previous.dump(OUT/"feedback/phase10c-reconciled.json",feedback)
    previous.dump(OUT/"audit/phase10c.json",results)
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    audit()
