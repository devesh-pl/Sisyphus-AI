"""Guard final review work independently of the sealed statistical runs."""
import time
from experiments.phase10e.closeout_verify import read
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import digest
from experiments.phase10e.store import resource_snapshot, resource_reason


def check():
    grant=read(ROOT/"authorization-v4.json")
    prior=ROOT/"authorization-v3.json"
    if (grant["scope"]!="offline-analysis-only" or grant["inference"] is not False
        or grant["previous"]!=digest(prior) or grant["start"]<read(prior)["deadline"]
        or grant["deadline"]-grant["start"]!=36000 or grant["storage_ceiling"]!=12000000000
        or grant["minimum_free"]!=8000000000):
        raise ValueError("Invalid closure authorization")
    if not grant["start"]<=time.time()<grant["deadline"] or resource_reason(resource_snapshot()) or (ROOT/"pause.json").exists():
        raise InterruptedError("Final review paused")
    return grant["deadline"]
