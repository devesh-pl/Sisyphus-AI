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
    remote_tree=json.loads(command("gh","api",f"repos/devesh-pl/Sisyphus-AI/git/trees/{remote}?recursive=1"))
    if remote_tree["truncated"]:
        raise ValueError("Cannot verify an incomplete remote tree")
    tree={item["path"]:item["sha"] for item in remote_tree["tree"] if item["type"]=="blob"}
    def fetch(item):
        name,want=item
        location=(ROOT/name).resolve()
        if not location.is_relative_to(ROOT):
            raise ValueError(f"Locked file escapes the checkout: {name}")
        data=location.read_bytes()
        if hashlib.sha256(data).hexdigest()!=want:
            raise ValueError(f"Local lock differs for {name}")
        blob=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if tree.get(name)!=blob:
            raise ValueError(f"Remote Git tree differs for {name}")
        if name.startswith("outputs/phase-11/manifests/"):
            result=json.loads(command("gh","api",f"repos/devesh-pl/Sisyphus-AI/git/blobs/{blob}"))
            if result["sha"]!=blob or result["encoding"]!="base64" or base64.b64decode(result["content"])!=data:
                raise ValueError(f"Remote manifest bytes differ for {name}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch,files.items()))
    write(OUT/"runtime/publication-receipt.json",dict(
        remote=REMOTE, branch="main",remote_sha=remote,lock_sha256=digest(lock),
        file_sha256=files,authorization_source=authorization()["source_sha256"]))
    print(remote,len(files),"verified publication dependencies")


if __name__=="__main__":
    record()
