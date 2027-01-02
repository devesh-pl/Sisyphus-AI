"""Read-only Phase 11 preparation status and planning estimates."""
import argparse
from datetime import datetime, timezone
import json
import time

from experiments.phase10e.closeout_verify import read
from experiments.phase11.planning import OUT, authorization


def status():
    grant = authorization()
    roster = read(OUT/"planning/draft-validation.json")
    return dict(state="PRE_ENROLLMENT", frozen=False, worker="NO_CONFIRMATORY_RUNNER_INSTALLED",
                engineering_gates=dict(E1="PASS", **{f"E{i}":"OPEN" for i in range(2,11)}),
                deadline_utc=datetime.fromtimestamp(grant["deadline"],timezone.utc).isoformat(),
                authorization_active=grant["start"]<=time.time()<grant["deadline"],
                proposed_families=roster["families"], proposed_cells=roster["proposed_cells"],
                completed_confirmatory_by_cohort={c:0 for c in roster["proposed_cells"]},
                confirmatory_requests=0, confirmatory_accepted_actions=0)


def estimate():
    plan = read(OUT/"planning/assessment.json")
    return dict(status="ARCHIVED_TIMING_ESTIMATE_ONLY", currency="seconds",
                timing=plan["historical_timing"], opportunity_ceiling=plan["request_opportunity_ceiling"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("status","estimate"))
    args=parser.parse_args()
    print(json.dumps({"status":status,"estimate":estimate}[args.operation](),indent=2))
