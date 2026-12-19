"""Sequential bounded Bayesian optimization for a single laboratory control."""
import numpy as np
import torch
from botorch.acquisition.analytic import LogExpectedImprovement
from botorch.acquisition.logei import qLogNoisyExpectedImprovement
from botorch.fit import fit_gpytorch_mll
from botorch.models import SingleTaskGP
from botorch.optim import optimize_acqf
from gpytorch.mlls import ExactMarginalLogLikelihood

def candidate(rows, bounds, minimize, noisy, seed):
    lo,hi=bounds
    X=torch.tensor([[(r["x"]-lo)/(hi-lo)] for r in rows],dtype=torch.double)
    Y=torch.tensor([[r["y"]] for r in rows],dtype=torch.double)
    if minimize: Y=-Y
    box=torch.tensor([[0.],[1.]],dtype=torch.double)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed)
        model=SingleTaskGP(X,Y)
        fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood,model))
        acq=(qLogNoisyExpectedImprovement(model,X_baseline=X) if noisy else
             LogExpectedImprovement(model,Y.max()))
        point,value=optimize_acqf(acq,box,q=1,num_restarts=4,raw_samples=64)
    return lo+(hi-lo)*point.item(),value.item()
