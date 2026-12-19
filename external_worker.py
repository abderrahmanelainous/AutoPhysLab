"""Isolated external benchmark worker. Reads one JSON request on stdin."""
import contextlib, json, math, sys
from importlib.metadata import version

def evaluate(kind, supplied):
    if kind=="olympus":
        from olympus.surfaces.surface_dejong import Dejong
        surface=Dejong(param_dim=2)
        domain={p.name:[float(p.low),float(p.high)] for p in surface.param_space}
    elif kind=="summit":
        from summit.benchmarks import SnarBenchmark
        from summit.utils.dataset import DataSet
        surface=SnarBenchmark()
        domain={v.name:list(map(float,v.bounds)) for v in surface.domain.input_variables}
    else:
        raise ValueError("Unknown benchmark")
    record={"library":kind,"version":version(kind),"domain":domain}
    if supplied is None: return record
    if set(domain)!=set(supplied) or any(not math.isfinite(v) or not domain[k][0]<=v<=domain[k][1] for k,v in supplied.items()):
        raise ValueError("Invalid benchmark point")
    if kind=="olympus":
        import numpy as np
        value=surface.run([supplied[k] for k in domain])
        record["observations"]={"value":float(np.asarray(value).ravel()[0])}
    else:
        ds=DataSet([list(supplied.values())],columns=list(supplied))
        result=surface.run_experiments(ds)
        record["observations"]={v.name:float(result[v.name].iloc[-1]) for v in surface.domain.output_variables}
    return record

if __name__=="__main__":
    try:
        request=json.load(sys.stdin)
        with contextlib.redirect_stdout(sys.stderr):
            result=evaluate(request["kind"],request.get("point"))
        print(json.dumps(result,allow_nan=False))
    except Exception as e:
        print(json.dumps({"error":str(e)[:200]}))

