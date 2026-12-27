"""Independently validate historical evidence bytes and denominators."""
from collections import Counter

from experiments.pilot10 import ROOT, read, sha
from experiments.phase10c import OUT, save


def main():
    prior=ROOT/"outputs/phase-10b"
    manifest=read(prior/"reports/manifest.json")
    for item in manifest["files"]:
        if sha((prior/item["path"]).read_bytes())!=item["sha256"]:
            raise ValueError(f"Archived evidence mismatch: {item['path']}")
    histories=[read(p) for p in (prior/"histories").glob("*.json")]
    branches=[read(p) for p in (prior/"branches").glob("*.json")]
    exits=Counter((r["model"],r["game"],len(r["actions"])) for r in histories if r["ending"]=="leave")
    assert len(histories)==40 and len(branches)==357 and sum(exits.values())==10
    assert exits=={("SmolLM2","vault",1):8,("SmolLM2","vault",4):1,("SmolLM2","vault",5):1}
    assert sum(len(r["actions"]) for r in histories+branches)==3641
    counts=dict(phase10b_history_count=len(histories),families=len({r["geometry"] for r in histories}),
                branches=len(branches),landmarks=len(list((prior/"landmarks").glob("*.json"))),
                artifacts=len(manifest["files"]),calls=sum(len(r["calls"]) for r in histories+branches))
    save(OUT/"manifests/archive-audit.json",counts)


if __name__=="__main__":
    main()
