"""Bind a sealed Phase 11 preregistration to its independently checked GitHub bytes."""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.planning import OUT, ROOT, authorization

REMOTE="https://github.com/devesh-pl/Sisyphus-AI.git"


def command(*args):
    return subprocess.check_output(args,cwd=ROOT,text=True).strip()


def record():
    """Write the external launch receipt only after a pinned blob comparison."""
    lock=OUT/"manifests/protocol-lock.json"
    protocol=read(lock)
    if protocol["status"]!="FROZEN_CONFIRMATORY":
        raise ValueError("Cannot bind a draft preregistration")
    local=command("git","rev-parse","HEAD")
    remote=command("git","ls-remote","origin","refs/heads/main").split()[0]
    api=command("gh","api","repos/devesh-pl/Sisyphus-AI/git/ref/heads/main","--jq",".object.sha")
    if (local!=remote or local!=api or command("gh","api","user","--jq",".login")!="devesh-pl"
        or command("git","remote","get-url","origin")!=REMOTE or command("git","status","--porcelain")):
        raise ValueError("Local checkout and authorized GitHub main differ")
    files=protocol["sha256"] | {str(lock.relative_to(ROOT)):digest(lock)}
    def fetch(item):
        name,want=item
        location=(ROOT/name).resolve()
        if not location.is_relative_to(ROOT) or digest(location)!=want:
            raise ValueError(f"Local lock differs for {name}")
        blob=command("gh","api",f"repos/devesh-pl/Sisyphus-AI/contents/{name}?ref={remote}","--jq",".sha")
        result=json.loads(command("gh","api",f"repos/devesh-pl/Sisyphus-AI/git/blobs/{blob}"))
        remote_bytes=base64.b64decode(result["content"])
        if result["sha"]!=blob or result["encoding"]!="base64" or hashlib.sha256(remote_bytes).hexdigest()!=want:
            raise ValueError(f"Remote lock differs for {name}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch,files.items()))
    write(OUT/"runtime/publication-receipt.json",dict(
        remote=REMOTE, branch="main",remote_sha=remote,lock_sha256=digest(lock),
        file_sha256=files,authorization_source=authorization()["source_sha256"]))
    print(remote,len(files),"verified publication dependencies")


if __name__=="__main__":
    record()
