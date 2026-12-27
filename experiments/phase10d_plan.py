"""Vectorized 5,000-replicate layout-cluster planning for the full proposal."""
from itertools import product
import numpy as np

from experiments import pilot10 as base
from experiments.phase10d import OUT, save


def plan():
    benchmark=base.read(OUT/"resources/benchmark.json")
    rng=np.random.default_rng(60913)
    rows=[]
    reps=5000
    for n,m,rate,rho in product((60,120,180,240,300),(3,4),(0,.005,.01,.02,.05,.10,.15,.20),(.05,.25)):
        if rate==0:
            counts=np.zeros(reps,dtype=int)
        else:
            scale=1/rho-1
            p=rng.beta(rate*scale,(1-rate)*scale,(reps,n))
            p*=np.resize([.8,1,1.2],n)
            p=p.clip(0,1)
            survival=.96*.90*.85
            counts=sum(rng.binomial(1,np.minimum(p*survival*w,1)).sum(1) for w in np.linspace(.75,1.25,m))
        probabilities={}
        for event,test in [("zero",counts==0),("at_least_30",counts>=30),("at_least_50",counts>=50),("at_least_100",counts>=100)]:
            p=float(test.mean())
            probabilities[event]=dict(probability=p,mc_se=float(np.sqrt(p*(1-p)/reps)))
        sensitivity=[]
        for eligibility,followup,rd in product((.25,.5),(16,32,64,128),(.05,.10,.15)):
            effective=n*m*eligibility*(1-.04)/(1+(m-1)*rho)
            se=np.sqrt((.20+rd-rd**2)/effective)
            seconds=n*m*5*(max(r["startup_seconds"] for r in benchmark.values())+
                             followup*max(r["mean_request_seconds"] for r in benchmark.values()))
            sensitivity.append(dict(feedback_eligibility=eligibility,followup=followup,risk_difference=rd,
                                    assumed_pair_discordance=.20+rd,effective_pairs=effective,
                                    halfwidth=float(1.96*se),max_decisions=n*m*5*followup,
                                    projected_hours=seconds/3600,
                                    projected_trace_bytes=n*m*5*followup*max(r["bytes"]/r["calls"] for r in benchmark.values())))
        rows.append(dict(layouts=n,models=m,engaged_rate=rate,icc=rho,mean_events=float(counts.mean()),
                         simulated_probabilities=probabilities,feedback=sensitivity))
    save(OUT/"analyses/planning.json",dict(seed=60913,replications=reps,model_assumptions="Beta-binomial susceptibility, distinct model/game multipliers, 4% technical, 10% competing, 15% incomplete.",
                                         prospective_precision=.05,minimum_practical_difference=.05,scenarios=rows))


if __name__=="__main__":
    plan()
