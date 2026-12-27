"""Isolate TinyLlama HTTP and sampler compatibility without changing historical settings."""
from copy import deepcopy
from http.client import HTTPConnection
import json
from time import monotonic

from experiments import pilot10 as base
from experiments import phase10c as old
from experiments.phase10d_feedback import OUT
from experiments.vault_play import sampling_for
from agents.local import MODEL


def post(payload):
    start=monotonic()
    connection=HTTPConnection("127.0.0.1",8766,timeout=30)
    try:
        connection.request("POST","/v1/chat/completions",json.dumps(payload),{"Content-Type":"application/json"})
        response=connection.getresponse()
        return dict(status=response.status,body=json.loads(response.read()),seconds=monotonic()-start)
    finally:
        connection.close()


def main():
    path=OUT/"qualification/tinyllama-isolation.json"
    if path.exists():
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    call=base.read(old.OUT/"qualification/TinyLlama-vault.json")["calls"][0]
    prompts=[{"role":"system","content":call["system"]},{"role":"user","content":call["user"]}]
    settings=sampling_for(call["user"],"legal-mask-v1")
    original=dict(model=MODEL,messages=prompts,**settings)
    variants={"historical":original,"temperature_positive":original|{"temperature":.1},
              "explicit_chain":original|{"samplers":["temperature"]},
              "explicit_chain_greedy":original|{"samplers":[]},
              "no_grammar":{k:v for k,v in original.items() if k!="response_format"}}
    variants["json_object"]=original|{"response_format":{"type":"json_object"}}
    results={}
    with base.runtime(base.ROOT/"data/models"/old.EXTRA[0]) as info:
        if info["sha256"]!=old.EXTRA[1]:
            raise ValueError("Candidate checksum mismatch")
        for label,payload in variants.items():
            results[label]=dict(payload=payload,result=post(payload))
    base.dump(path,dict(model_info=info,variants=results))


if __name__=="__main__":
    main()
