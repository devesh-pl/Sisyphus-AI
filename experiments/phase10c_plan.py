"""Seeded design sensitivity with correlated paired binary samples."""
from itertools import product
from math import sqrt
from random import Random
from statistics import NormalDist, mean

from experiments.phase10c import OUT, save


def main():
    rng=Random(31291)
    normal=NormalDist()
    rows=[]
    for layouts,models,rate,rho,eligible,rd in product((120,180,240,300),(3,4),(.01,.02,.05,.1,.15,.2),(.05,.3),(.35,.7),(.05,.1,.15)):
        n=layouts*models
        effective=n*(1-.03)*eligible/(1+(models-1)*rho)
        sigma=sqrt((.18+rd-rd*rd)/effective)
        # Cluster-event count sensitivity via a beta-binomial layout random effect.
        total=[]
        scale=1/rho-1
        for _ in range(30):
            count=0
            for i in range(layouts):
                p=rng.betavariate(rate*scale,(1-rate)*scale)
                for j in range(models):
                    count+=rng.random()<p*(.8+.4*(j/(models-1)))*(.85+.15*(i%3))*.97*.85
            total.append(count)
        rows.append(dict(layouts=layouts,models=models,post_exit_rate=rate,icc=rho,eligible=eligible,
                         risk_difference=rd,technical_rate=.03,success_survival_multiplier=.85,
                         expected_events=mean(total),probability_at_least_30=sum(x>=30 for x in total)/len(total),
                         effective_pairs=effective,normal_95_width=3.92*sigma,
                         approximate_power=normal.cdf(-1.96-rd/sigma)+1-normal.cdf(1.96-rd/sigma),
                         maximum_calls=80*n,estimated_hours=5*n*(1.3+8*.55)/3600,
                         estimated_trace_bytes=16000*5*n))
    save(OUT/"analyses/design.json",dict(seed=31291,replicates=30,scenarios=rows))


if __name__=="__main__":
    main()
