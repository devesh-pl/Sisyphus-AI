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


def test_requirement_export_and_validator_reject_tampering(tmp_path, monkeypatch):
    from experiments.phase10e import clause_evidence
    from experiments.phase10e.closeout_verify import read, write
    from experiments.phase10e.design import digest

    monkeypatch.setattr(clause_evidence, "REPO", tmp_path)
    evidence=tmp_path/"feedback/result.json"
    write(evidence, {"altered": 3})
    source=tmp_path/"fixture.py"
    source.write_text("value = 3\n")
    row={"id":"S12-002","source_section":12,"source_document":"fixture","parent_gate":"G19",
         "original_requirement":"Three altered requests","source_line":5,"status":"VERIFIED",
         "required_artifact":"feedback/result.json","evidence_fields":["altered"],
         "implementation_reference":"fixture.py","implementation_sha256":digest(source),
         "test_reference":"synthetic fixture","validation_result":3,
         "evidence_hash":digest(evidence),
         "selected_evidence_sha256":clause_evidence.source_field_digest(evidence,["altered"])}
    baseline=tmp_path/"v1-archive/clauses.json"
    write(baseline,[row])
    write(tmp_path/"requirements/source-crosswalk.json",
          {"source_sha256":"fixture","index":{row["id"]:{"source_line":5}}})
    metadata={"source_sha256":"fixture","original_sha256":digest(baseline),
              "statuses":{"VERIFIED":1},"clauses":1}
    expected={row["id"]:row}
    clause_evidence.publish(tmp_path,[row],metadata)
    assert clause_evidence.register_errors(tmp_path,[row],expected)==[]
    for mutations, check in (({"status":"MADE_UP"},"status"),({"evidence_fields":["invented"]},"invalid proof"),
                             ({"implementation_sha256":"stale"},"invalid proof"),({"evidence_hash":"incorrect"},"invalid proof"),
                             ({"status":"CONTEXT","classification_rationale":"invented"},"adjudication"),
                             ({"status":"DUPLICATE","crosswalk":row["id"]},"circular duplicate")):
        changed=row|mutations
        clause_evidence.publish(tmp_path,[changed],metadata)
        assert any(check in e for e in clause_evidence.register_errors(tmp_path,[changed],expected))
    clause_evidence.publish(tmp_path,[row,row],metadata)
    assert any("duplicate" in e for e in clause_evidence.register_errors(tmp_path,[row,row],expected))
    clause_evidence.publish(tmp_path,[row],metadata)
    csv=tmp_path/"requirements/clauses.csv"
    csv.write_text("tampered\n")
    assert "CSV does not match JSON register" in clause_evidence.register_errors(tmp_path,[row],expected)
    clause_evidence.publish(tmp_path,[row],metadata)
    assert clause_evidence.register_errors(tmp_path,[row],expected)==[]
    from pathlib import Path
    saved_replace=Path.replace
    calls=[]
    def fail_csv_after_json(src, dst):
        if dst.name=="clauses.csv" and not calls:
            calls.append(dst)
            raise OSError("synthetic replacement error")
        return saved_replace(src,dst)
    monkeypatch.setattr(Path,"replace",fail_csv_after_json)
    with pytest.raises(OSError,match="synthetic replacement error"):
        clause_evidence.publish(tmp_path,[row|{"validation_result":9}],metadata)
    assert clause_evidence.register_errors(tmp_path,[row],expected)==[]
    assert read(evidence)=={"altered":3}
    monkeypatch.setattr(Path,"replace",saved_replace)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        updates=[pool.submit(clause_evidence.publish,tmp_path,[row],metadata) for _ in range(2)]
        for update in updates:
            update.result()
    assert clause_evidence.register_errors(tmp_path,[row],expected)==[]
    assert read(evidence)=={"altered":3}


def test_status_rejects_historical_or_stale_gate_records(tmp_path):
    from experiments.phase10e import final_gates
    from experiments.phase10e.closeout_verify import write
    from experiments.phase10e.design import digest
    from pathlib import Path

    grant=tmp_path/"authorization-v2.json"
    write(grant,{"scope":"offline"})
    file=tmp_path/"final-gates.json"
    gates={f"G{i:02d}":{"validator_sha256":digest(Path(final_gates.__file__))} for i in range(1,39)}
    case=dict(namespace="completion-v2",authorization_sha256=digest(grant),gates=gates)
    write(file,case)
    assert final_gates.current_gate_record(tmp_path)==case
    for replacement in (case|{"namespace":"final-legacy"},case|{"authorization_sha256":"stale"},case|{"gates":{}}):
        write(file,replacement)
        with pytest.raises(ValueError,match="validation is pending"):
            final_gates.current_gate_record(tmp_path)
