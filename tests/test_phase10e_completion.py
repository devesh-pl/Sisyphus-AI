"""Open gates must reject missing, corrupt, stale and contradictory artifacts."""
import json

import pytest

from experiments.phase10e.completion_gates import CHECKS, validate


@pytest.mark.parametrize("gate", list(CHECKS))
@pytest.mark.parametrize("fixture", ("missing","corrupt","incomplete","contradictory","stale"))
def test_gate_rejects_invalid_evidence(tmp_path,gate,fixture):
    path=tmp_path/CHECKS[gate][0]
    path.parent.mkdir(parents=True)
    if fixture=="corrupt":path.write_text("{invalid")
    if fixture=="incomplete":path.write_text("{}")
    if fixture=="contradictory":
        path.write_text(json.dumps({"n":0,"sessions":1080,"blocks":179,"references":[],"phases":[],"cases":{"1":{"actual":0,"expected":1}}}))
    if fixture=="stale":
        path.write_text("{}")
        path.with_name("seal.json").write_text('{"sha256":"old","version":"old"}')
    result=validate(gate,tmp_path)
    assert result["passed"] is False and result["failed_checks"]


def test_clean_reproduction_rejects_changed_result_or_missing_execution(tmp_path, monkeypatch):
    from experiments.phase10e import final_gates
    from experiments.phase10e.closeout_verify import write
    from experiments.phase10e.design import digest

    output = tmp_path/"completion"
    audit = tmp_path/"audit/input.json"
    write(audit, {"frozen": True})
    lineage = digest(audit)
    sources = {"analysis": "fingerprint"}
    monkeypatch.setattr(final_gates, "FINAL", tmp_path)
    monkeypatch.setattr(final_gates, "stage_sources", lambda _: sources)
    monkeypatch.setattr("experiments.phase10e.completion.stage_sources", lambda _: sources)
    write(output/"authorization-v2.json", {"start":10,"deadline":36010})
    details = {}
    for stage in final_gates.STAGES:
        checks = {}
        for side, dest, start in (("working",output,20),("clean",output/"clean",30)):
            path=dest/stage/"result.json"
            write(path, {"stage": stage, "value": 3})
            entry=dict(stage=stage, namespace=side, started=start, finished=start+1)
            write(path.with_name("execution.json"), entry)
            write(path.with_name("seal.json"), dict(version=sources, lineage=lineage, sha256=digest(path)))
            checks[side]=digest(path)
            checks[f"{side}_execution"]=entry
        details[stage]=checks|dict(sources=sources,equal=True)
    write(output/"reproduction-detail.json", dict(lineage=lineage,tolerance=0,stages=details))
    assert final_gates.reproduction_verified(output)
    write(output/"clean/math/result.json", {"stage":"math","value":4})
    assert not final_gates.reproduction_verified(output)
    write(output/"clean/math/result.json", {"stage":"math","value":3})
    (output/"clean/math/execution.json").unlink()
    assert not final_gates.reproduction_verified(output)
