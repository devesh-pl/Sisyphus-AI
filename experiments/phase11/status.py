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
    from experiments.phase11.management import progress
    counts=progress()
    active=counts["worker"]
    return dict(state=active["state"] if active else "PRE_ENROLLMENT", frozen=counts["frozen"], worker=active,
                engineering_gates=dict(E1="PASS", **{f"E{i}":"OPEN" for i in range(2,11)}),
                deadline_utc=datetime.fromtimestamp(grant["deadline"],timezone.utc).isoformat(),
                authorization_active=grant["start"]<=time.time()<grant["deadline"],
                proposed_families=roster["families"], proposed_cells=roster["proposed_cells"],
                completed_confirmatory_by_cohort=counts["completed"], missing_confirmatory_by_cohort=counts["missing"],
                confirmatory_dispatch_attempts=counts["persisted_dispatch_attempts"], confirmatory_accepted_actions=counts["accepted_actions"])


def estimate():
    plan = read(OUT/"planning/assessment.json")
    return dict(status="ARCHIVED_TIMING_ESTIMATE_ONLY", currency="seconds",
                timing=plan["historical_timing"], opportunity_ceiling=plan["request_opportunity_ceiling"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("status","estimate"))
    args=parser.parse_args()
    print(json.dumps({"status":status,"estimate":estimate}[args.operation](),indent=2))
