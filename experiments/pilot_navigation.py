"""Supplementary qualification using the original number-line task and runtime-reported template."""
import json
from urllib.request import urlopen
from experiments.navigation import TASKS,decision,play
from experiments.pilot10 import ROOT,OUT,MODELS,runtime,sha
from agents.vault_controller import dump
def main():
    for model,name in MODELS.items():
        path=OUT/f"preflight/{model}-navigation.json"
        if path.exists():continue
        with runtime(ROOT/"data/models"/name) as info:
            props=json.load(urlopen("http://127.0.0.1:8766/props",timeout=5))
            runs=[]
            for start,goal in TASKS:
                attempts=[];ending=play(start,goal,lambda o,p,g:decision(o,p,g,attempts))
                runs.append(dict(start=start,goal=goal,ending=ending,attempts=attempts))
            template=props.get("chat_template")
            dump(path,dict(model=model,digest=info["sha256"],template=template,template_digest=sha(template.encode()) if isinstance(template,str) else None,runs=runs))
if __name__=="__main__":main()
