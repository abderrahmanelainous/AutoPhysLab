"""Compare sequential designs on measurements returned by isolated benchmark workers."""
import numpy as np
from scipy.stats import qmc
from typing import Literal
from pydantic import BaseModel, Field
from external import evaluate, Evaluation

class Contest(BaseModel):
    kind:Literal["summit","olympus"]
    strategy:Literal["random","sobol","bayesian"]
    budget:int=Field(default=4,ge=1,le=24)
    seed:int=Field(default=42,ge=0,le=1000000)

def contest(c:Contest):
    meta=evaluate(c.kind,Evaluation())
    domain=meta["domain"]
    lo,hi=np.array(list(domain.values())).T
    rng=np.random.default_rng(c.seed)
    sobol=qmc.Sobol(len(lo),scramble=True,seed=c.seed).random_base2(5)
    history=[]
    objective="sty" if c.kind=="summit" else "value"
    for i in range(c.budget):
        if c.strategy=="random":
            unit=rng.random(len(lo))
        elif c.strategy=="sobol" or i<3:
            unit=sobol[i]
        else:
            import torch
            from botorch.models import SingleTaskGP
            from botorch.fit import fit_gpytorch_mll
            from botorch.optim import optimize_acqf
            from botorch.acquisition.analytic import LogExpectedImprovement
            from gpytorch.mlls import ExactMarginalLogLikelihood
            X=torch.tensor([r["unit"] for r in history],dtype=torch.double)
            Y=torch.tensor([[r["observations"][objective]] for r in history],dtype=torch.double)
            if c.kind=="olympus": Y=-Y
            model=SingleTaskGP(X,Y)
            fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood,model))
            with torch.random.fork_rng(devices=[]):
                torch.manual_seed(c.seed+i)
                limits=torch.stack((torch.zeros_like(X[0]),torch.ones_like(X[0])))
                point,_=optimize_acqf(LogExpectedImprovement(model,Y.max()),limits,q=1,num_restarts=4,raw_samples=64)
            unit=point.detach().numpy().ravel()
        point=dict(zip(domain,(lo+unit*(hi-lo)).tolist()))
        result=evaluate(c.kind,Evaluation(point=point))
        history.append(dict(trial=i+1,point=point,unit=unit.tolist(),observations=result["observations"]))
    best=(max if c.kind=="summit" else min)(history,key=lambda r:r["observations"][objective])
    return {**meta,"config":c.model_dump(),"objective":objective,"history":history,"best":best}
