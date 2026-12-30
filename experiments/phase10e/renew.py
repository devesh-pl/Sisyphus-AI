"""Activate the explicitly authorized second window on the existing user job."""
import plistlib
import shutil
import subprocess
import time

from experiments.pilot10 import read
from experiments.phase10e.design import OUT, digest, save, verify_manifest
from experiments.phase10e.manage import DOMAIN, LOCK, RUN, launchctl, plist_path
from experiments.phase10e.store import resource_reason, resource_snapshot


def main():
    m = verify_manifest(LOCK)
    proof = read(OUT / "validation/window-2-preflight.json")
    job = launchctl("print").stdout
    if ("state = not running" not in job or "last exit code = 0" not in job
            or read(RUN / "paused.json")["reason"] != "TIME_LIMIT_REACHED"
            or proof["protocol"] != m["protocol_hash"] or len(proof["verified_evidence"]) != 712
            or (RUN / "window-2.json").exists() or resource_reason(resource_snapshot())):
        raise RuntimeError("Continuation prerequisites failed")
    archive = RUN / "window-1"
    archive.mkdir(exist_ok=False)
    for name in ("paused.json", "status.json", "watchdog.json", "analysis-complete.json"):
        if (RUN / name).exists():
            shutil.copy2(RUN / name, archive / name)
    if (OUT / "analyses").is_dir():
        shutil.copytree(OUT / "analyses", archive / "analyses")
    path = plist_path()
    original = path.read_bytes()
    config = plistlib.loads(original)
    args = config["ProgramArguments"]
    args[args.index("experiments.phase10e.supervisor")] = "experiments.phase10e.window_supervisor"
    launchctl("bootout")
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(plistlib.dumps(config))
    subprocess.run(["/usr/bin/plutil", "-lint", str(tmp)], check=True)
    tmp.replace(path)
    start = time.time()
    window = dict(number=2, authorized_start=start, deadline=start + 36000,
                  collection_cutoff=start + 35100, protocol_hash=m["protocol_hash"],
                  manifest_sha256=digest(LOCK), resumed_from=712, checkpoint=proof["checkpoint"])
    save(RUN / "window-2.json", window)
    save(OUT / "validation/window-2-authorization.json", window)
    (RUN / "paused.json").unlink()
    launchctl("bootstrap")
    print(window)


if __name__ == "__main__":
    main()
