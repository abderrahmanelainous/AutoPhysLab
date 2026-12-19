import math
import pytest
from experiment import Config, workflow
from physics import simulate

@pytest.mark.parametrize("simulator,expected",[
    ("pendulum",2*math.pi/math.sqrt(9.79)),("spring",2*math.pi/math.sqrt(18-.06**2)),
    ("cooling",10*math.exp(-1.3)),("projectile",math.sqrt(2/9.79))])
def test_reference(simulator,expected):
    value=simulate(simulator,10 if simulator=="cooling" else 1,0,22)
    assert value["y"]==pytest.approx(expected,rel=.001)
    assert len(value["trajectory"])==121

def test_noise():
    assert simulate("pendulum",1,.1,42)==simulate("pendulum",1,.1,42)
    with pytest.raises(ValueError): simulate("pendulum",-1,.1,42)

@pytest.mark.parametrize("strategy",["sobol","random","adaptive","uncertainty"])
def test_closed_loop(strategy):
    s=workflow(Config(strategy=strategy,budget=5))
    assert s["metrics"]["status"]=="INCONCLUSIVE"
    assert len(s["rows"])==5 and s["calls"]==0
    assert [e["role"] for e in s["events"]]==["hypothesis"]+["planner","controller","analyst"]*5
    assert all(.25<=r["x"]<=3 for r in s["rows"])
    assert len(set(r["x"] for r in s["rows"]))==5

def test_checkpoint():
    s=workflow(Config(noise=0,budget=12))
    assert len(s["rows"])==6 and s["metrics"]["status"]=="SUPPORTED"

@pytest.mark.parametrize("objective",["minimize","maximize"])
def test_acquisition(objective):
    result=workflow(Config(objective=objective,budget=4,noise=0))
    assert result["metrics"]["status"]=="BUDGET_EXHAUSTED"
    assert .25<=result["rows"][-1]["x"]<=3
    values=[r["y"] for r in result["rows"]]
    assert result["metrics"]["best_observed"]==(min if objective=="minimize" else max)(values)

def test_cancel():
    with pytest.raises(InterruptedError):
        workflow(Config(),cancelled=lambda:True)

def test_revision():
    for seed in range(10):
        s=workflow(Config(seed=seed,noise=.15,budget=8))
        if s.get("revisions"):
            assert s["metrics"]["status"]=="INCONCLUSIVE"
            assert len(s["rows"])==8
            return
    pytest.fail("Expected a revised hypothesis for at least one seed")
