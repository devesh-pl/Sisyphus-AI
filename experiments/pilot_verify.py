"""Regenerate prior graph data in a disposable directory, compare baselines and record preflight."""
import csv
import json
import platform
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch
from experiments.pilot10 import OUT,ROOT,read
from agents.vault_controller import dump
from diagnosis import figures,validation
def verify():
    old=ROOT/"outputs/phase-09"; results=[]
    with tempfile.TemporaryDirectory() as scratch:
        temp=Path(scratch)
        for name in ("certificates","interventions","validation"):
            (temp/name).symlink_to(old/name,target_is_directory=True)
        with patch.object(figures,"OUT",temp):figures.main()
        for i in range(1,21):
            name=f"{i:02}.csv"
            with (old/"graphs"/name).open() as a,(temp/"graphs"/name).open() as b:
                same=list(csv.reader(a))==list(csv.reader(b))
            results.append(dict(figure=i,status="VERIFIED" if same else "INCONSISTENT"))
    with tempfile.TemporaryDirectory() as scratch:
        with patch.object(validation,"OUT",Path(scratch)):validation.benchmark()
        baseline=read(old/"validation/comparison.json");repeat=read(Path(scratch)/"validation/comparison.json")
        def comparable(r):return {k:v for k,v in r.items() if k!="mean_microseconds"}
        assert list(map(comparable,baseline))==list(map(comparable,repeat))
    dump(OUT/"integrity/figures.json",results)
    dump(OUT/"preflight/checks.json",dict(commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
           python=platform.python_version(),node=subprocess.check_output(["node","--version"],text=True).strip(),
           memory_bytes=int(subprocess.check_output(["sysctl","-n","hw.memsize"])),baseline_cases=len(read(old/"validation/fixtures.json")),
           figures=len(results),certificates=len(list((old/"certificates").glob("*.json"))),branches=len(list((old/"interventions").glob("*.json"))),
           underlying_cases=len(validation.CASES),matched_prefixes=len({read(p)["prefix_hash"] for p in (old/"interventions").glob("*.json")})))
if __name__=="__main__":verify()
