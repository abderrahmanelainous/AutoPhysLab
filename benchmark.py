"""Matched-seed comparison of actual scientific runs."""
import argparse, csv, time
from experiment import Config, workflow

def compare(config, strategies, seeds):
    for seed in seeds:
        for strategy in strategies:
            start=time.monotonic()
            record=dict(seed=seed,strategy=strategy)
            try:
                settings=Config(**{**config.model_dump(),"seed":seed,"strategy":strategy,"mode":"offline"})
                result=workflow(settings)
                record.update(result["metrics"],trials=len(result["rows"]),calls=result["calls"])
            except Exception as error:
                record.update(status="FAILED",error=type(error).__name__)
            yield {**record,"seconds":round(time.monotonic()-start,3)}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--simulator",default="pendulum")
    parser.add_argument("--seeds",type=int,nargs="+",default=[42,43])
    parser.add_argument("--strategies",nargs="+",default=["adaptive","random","sobol","uncertainty"])
    parser.add_argument("--budget",type=int,default=8)
    parser.add_argument("--noise",type=float,default=.01)
    args=parser.parse_args()
    import sys
    writer=csv.DictWriter(sys.stdout,extrasaction="ignore",fieldnames="seed strategy status trials scale relative_rmse calls seconds error".split())
    writer.writeheader()
    writer.writerows(compare(Config(simulator=args.simulator,budget=args.budget,noise=args.noise),args.strategies,args.seeds))

