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
