import time
from pathlib import Path
from typing import Literal, TypedDict
import numpy as np
from scipy.stats import qmc, t
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from physics import CATALOG, simulate

class Config(BaseModel):
    simulator: Literal["pendulum","spring","cooling","projectile"]="pendulum"
    objective: Literal["scaling","maximize","minimize"]="scaling"
    budget: int=Field(default=8, ge=3, le=40)
    seed: int=Field(default=42, ge=0, le=1000000)
    noise: float=Field(default=.01, ge=0, le=.15)
    strategy: Literal["adaptive","sobol","random","uncertainty"]="adaptive"
    mode: Literal["offline","live"]="offline"

class State(TypedDict, total=False):
    rows: list
    events: list
    x: float
    metrics: dict
    hypothesis: str
    exponent: float
    revisions: int
    calls: int

from provider import Decision, Provider

def workflow(c, save=lambda s:None, cancelled=lambda:False):
    name,unit,lo,hi,out,_,power=CATALOG[c.simulator]
    rng=np.random.default_rng(c.seed)
    sobol=qmc.Sobol(1,scramble=True,seed=c.seed).random_base2(6).ravel()
    provider=Provider() if c.mode=="live" else None
    def event(role,s,summary):
        if cancelled(): raise InterruptedError("Run cancelled")
        strategy=c.strategy
        tokens=0
        if provider:
            data={"task":summary,"hypothesis":s.get("hypothesis"),"metrics":s.get("metrics"),
                  "history":[{"x":r["x"],"y":r["y"]} for r in s["rows"]],"requested_strategy":strategy}
            try:
                decision,tokens=provider.decide(role,data)
            finally:
                s["calls"]=provider.calls
                save(s)
            summary,strategy=decision.summary,decision.strategy
        s["events"]=[*s["events"],dict(role=role,summary=summary,tokens=tokens)]
        s["calls"]=provider.calls if provider else 0
        return strategy
    def hypothesis(s):
        nonlocal power
        if s.get("metrics",{}).get("status")=="CONTRADICTED":
            power=float(np.polyfit(np.log([r["x"] for r in s["rows"]]),np.log([r["y"] for r in s["rows"]]),1)[0])
            s["revisions"]=1
        s["exponent"]=power
        s["hypothesis"]=f"{out} scales with {name.lower()} raised to {power:g} under fixed controls."
        if c.objective!="scaling":
            s["hypothesis"]=f"Find the observed {c.objective} solution for {out} by varying {name} within its declared bounds."
        event("hypothesis",s,s["hypothesis"])
        if provider: s["hypothesis"]=s["events"][-1]["summary"]
        return s
    def planner(s):
        rows=s["rows"]; n=len(rows)
        method=event("planner",s,f"Select the next {name.lower()} in [{lo},{hi}] {unit} for a power-law test.")
        if method=="random": x=rng.uniform(lo,hi)
        elif n<3 or method=="sobol": x=lo+(hi-lo)*sobol[n]
        elif c.objective!="scaling":
            from optimization import candidate
            x,_=candidate(rows,(lo,hi),c.objective=="minimize",c.noise>0,c.seed+n)
        elif method=="uncertainty":
            import torch
            from botorch.models import SingleTaskGP
            from botorch.fit import fit_gpytorch_mll
            from gpytorch.mlls import ExactMarginalLogLikelihood
            inputs=torch.tensor([[(r["x"]-lo)/(hi-lo)] for r in rows],dtype=torch.double)
            outputs=torch.tensor([[r["y"]] for r in rows],dtype=torch.double)
            model=SingleTaskGP(inputs,outputs)
            fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood,model))
            grid=torch.linspace(0,1,201,dtype=torch.double)[:,None]
            with torch.no_grad():
                scores=model.posterior(grid).variance.flatten()
                scores[torch.cdist(grid,inputs).amin(1)<.001]=-1
                x=lo+(hi-lo)*grid[scores.argmax()].item()
        else:
            # Concentrate measurements near the interval with the largest scaled residual.
            ordered=sorted(rows,key=lambda r:r["x"])
            edges=[lo]+[r["x"] for r in ordered]+[hi]
            residual=np.abs(np.array([r["y"]-s["metrics"]["scale"]*r["x"]**power for r in ordered]))
            weights=1+np.interp((np.array(edges[1:])+edges[:-1])/2,edges[1:-1],residual)/(max(residual)+1e-12)
            i=int(np.argmax(np.diff(edges)*weights))
            x=(edges[i]+edges[i+1])/2
        s["x"]=float(x)
        return s
    def controller(s):
        event("controller",s,f"Execute {c.simulator} at {name}={s['x']:.5g} {unit}.")
        start=time.perf_counter()
        measurement=simulate(c.simulator,s["x"],c.noise,c.seed+len(s["rows"]))
        measurement.update(experiment_id=f"EXP{len(s['rows'])+1:03d}",execution_ms=1000*(time.perf_counter()-start))
        s["rows"]=[*s["rows"],measurement]
        return s
    def analyst(s):
        rows=s["rows"]; n=len(rows)
        X=np.array([r["x"]**power for r in rows]); y=np.array([r["y"] for r in rows])
        # One-step-ahead error uses only earlier observations for fitting.
        if n>1:
            rows[-1]["prediction_error"]=float((s["metrics"]["scale"]*X[-1]-y[-1])/max(abs(y[-1]),1e-9))
        scale=float(np.mean(y/X))
        errors=[r["prediction_error"] for r in rows[1:]]
        rmse=float(np.sqrt(np.mean(np.square(errors)))) if errors else None
        supported=n>=6 and n%3==0 and rmse<=.05 and np.ptp(X)>.25*(hi**power-lo**power)
        status="SUPPORTED" if supported else "INCONCLUSIVE" if n==c.budget else "UNDER_INVESTIGATION"
        s["metrics"]=dict(scale=scale,relative_rmse=rmse,status=status)
        if c.objective=="scaling" and n>=3:
            residuals=y-scale*X
            s["metrics"].update(mae=float(np.mean(abs(residuals))),rmse=float(np.sqrt(np.mean(residuals**2))))
            if n%3==0 and not s.get("revisions"):
                # Under the registered scaling law the ratios have constant Gaussian variance.
                checkpoints=max(c.budget//3,1)
                margin=t.ppf(1-.05/(2*checkpoints),n-1)*np.std(y/X,ddof=1)/np.sqrt(n)
                s["metrics"]["scale_interval"]=[float(scale-margin),float(scale+margin)]
            if not s.get("revisions") and c.simulator=="pendulum":
                s["metrics"]["gravity_estimate_m_s2"]=float((2*np.pi/scale)**2)
            if not s.get("revisions") and c.simulator=="cooling":
                s["metrics"]["cooling_rate_estimate_per_s"]=float(-np.log(scale)/10)
            if n==6 and n<c.budget and rmse>.15 and not s.get("revisions") and all(y>0):
                status="CONTRADICTED"
                s["metrics"]["status"]=status
            if s.get("revisions"):
                status="INCONCLUSIVE" if n==c.budget else "UNDER_INVESTIGATION"
                s["metrics"]["status"]=status
        if c.objective!="scaling":
            best=(min if c.objective=="minimize" else max)(rows,key=lambda r:r["y"])
            status="BUDGET_EXHAUSTED" if n>=c.budget else "UNDER_INVESTIGATION"
            s["metrics"].update(status=status,best_input=best["x"],best_observed=best["y"])
        event("analyst",s,f"{status} after {n} measurements. Prequential relative RMSE {rmse}.")
        save(s)
        return s
    graph=StateGraph(State)
    for node in (hypothesis,planner,controller,analyst): graph.add_node(node.__name__,node)
    for a,b in ((START,"hypothesis"),("hypothesis","planner"),("planner","controller"),("controller","analyst")): graph.add_edge(a,b)
    graph.add_conditional_edges("analyst",lambda s: "hypothesis" if s["metrics"]["status"]=="CONTRADICTED" else "planner" if s["metrics"]["status"]=="UNDER_INVESTIGATION" else END)
    return graph.compile().invoke({"rows":[],"events":[]},{"recursion_limit":4*c.budget+4})



