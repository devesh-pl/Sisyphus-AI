"""Stable multinomial hazards and forward probability accounting."""
import numpy as np

CAUSES=("continue","leave","victory","budget","other")


def probabilities(logits):
    """Normalize logits stably along the cause axis."""
    values=np.asarray(logits,dtype=float)
    shifted=np.exp(values-values.max(axis=-1,keepdims=True))
    return shifted/shifted.sum(axis=-1,keepdims=True)


def cumulative(hazards):
    """Return event-free survival and cause CIF, including the reset boundary."""
    p=np.asarray(hazards,dtype=float)
    if p.ndim!=2 or p.shape[1]!=len(CAUSES) or not np.isfinite(p).all() or np.any(p<0) or not np.allclose(p.sum(axis=1),1):
        raise ValueError("Invalid competing probabilities")
    survival=np.r_[1.,np.cumprod(p[:,0])]
    incidence=np.vstack([np.zeros(len(CAUSES)-1),np.cumsum(survival[:-1,None]*p[:,1:],axis=0)])
    return survival,incidence


def fit(features,labels,classes,penalty=.03,iterations=450):
    """Fit standardized ridge-softmax, with an explicit unpenalized intercept."""
    raw=np.asarray(features,dtype=float)
    mu,sd=raw.mean(0),raw.std(0)
    sd[sd==0]=1
    X=np.c_[np.ones(len(raw)),np.clip((raw-mu)/sd,-6,6)]
    targets=np.eye(classes)[labels]
    beta=np.zeros((X.shape[1],classes))
    step=1/(.5*(np.linalg.norm(X,ord=2)**2/len(X))+penalty)
    for _ in range(iterations):
        regularized=beta.copy()
        regularized[0]=0
        beta-=step*(X.T@(probabilities(X@beta)-targets)/len(X)+penalty*regularized)
    def predict(values):
        sample=np.asarray(values,dtype=float)
        return probabilities(np.c_[np.ones(len(sample)),np.clip((sample-mu)/sd,-6,6)]@beta)
    return predict
