"""Capture one excluded candidate transport failure without changing qualification."""
import json
from http.client import HTTPConnection

from agents.local import MODEL
from experiments.phase10c import EXTRA, OUT, save
from experiments.pilot10 import ROOT, read, runtime
from experiments.vault_play import sampling_for


def main():
    target=OUT/"qualification/TinyLlama-http-diagnosis.json"
    if target.exists():
        return
    call=read(OUT/"qualification/TinyLlama-vault.json")["calls"][0]
    payload=dict(model=MODEL,messages=[dict(role="system",content=call["system"]),
                                       dict(role="user",content=call["user"])],
                 **sampling_for(call["user"],"legal-mask-v1"))
    with runtime(ROOT/"data/models"/EXTRA[0]) as model:
        if model["sha256"]!=EXTRA[1]:
            raise RuntimeError("Candidate digest changed")
        connection=HTTPConnection("127.0.0.1",8766,timeout=45)
        try:
            connection.request("POST","/v1/chat/completions",json.dumps(payload),{"Content-Type":"application/json"})
            response=connection.getresponse()
            save(target,dict(status=response.status,body=response.read().decode(),disposition="excluded diagnostic",
                             confirmatory=False))
        finally:
            connection.close()


if __name__=="__main__":
    main()
