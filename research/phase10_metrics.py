"""Resource accounting at a measured first loss. No model inference or credential service."""
import math
from collections import Counter

def ratio(x,y):
    return x/y if y and x is not None else None

def normalized(end,tau,budget):
    spent=end-tau
    return dict(pip=spent,npip_v1=ratio(spent,end),npip_v2=ratio(spent,budget),rbu=ratio(spent,budget-tau))

def window(actions,states,start,stop):
    sample=actions[start:stop];counts=Counter(sample);n=len(sample)
    seen=set(states[:start+1]);new=0
    for state in states[start+1:stop+1]:
        new+=state not in seen;seen.add(state)
    opposite={"LEFT":"RIGHT","RIGHT":"LEFT","UP":"DOWN","DOWN":"UP"}
    pairs=[(a,b) for a,b in zip(sample,sample[1:]) if a in opposite and b in opposite]
    return dict(n=n,support=dict(counts),diversity=len(counts),new_states=new,repetition=ratio(n-new,n),
                entropy_bits=-sum(v/n*math.log2(v/n) for v in counts.values()) if n else None,
                reversal=ratio(sum(opposite[a]==b for a,b in pairs),len(pairs)),interaction_attempts=counts["INTERACT"])

def metrics(actions,calls,states,tau,budget,ending):
    n=len(actions)
    def costs(sub):
        result={}
        for k in ("prompt_tokens","completion_tokens"):
            result[k]=sum(c["usage"][k] for c in sub) if all(k in (c.get("usage") or {}) for c in sub) else None
        result["seconds"]=sum(c["seconds"] for c in sub) if all(c.get("seconds") is not None for c in sub) else None
        return result
    total=costs(calls)
    result=dict(ending=ending,total=total,tau=tau,actions=n,exit_step=n if ending=="leave" else None)
    if tau is None:return result
    post=costs([c for c in calls if c["step"]>tau])
    return result|normalized(n,tau,budget)|dict(post_resources=post,resource_fractions={k:ratio(v,total[k]) for k,v in post.items()},
        post=window(actions,states,tau,n),pre5=window(actions,states,max(0,tau-5),tau),post5=window(actions,states,tau,min(n,tau+5)))
