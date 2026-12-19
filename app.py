import json, os, sqlite3, uuid
from contextlib import closing, asynccontextmanager
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from experiment import Config, workflow
from physics import CATALOG

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
if (ROOT/".env").exists():
    for line in (ROOT/".env").read_text(encoding="utf-8-sig").splitlines():
        setting,_,value=line.partition("=")
        if setting in {"GROQ_API_KEY","OLYMPUS_PYTHON","SUMMIT_PYTHON"}:
            os.environ.setdefault(setting,value.strip())
db=ROOT/"data"/"lab.db"
db.parent.mkdir(exist_ok=True)
pool=ThreadPoolExecutor(max_workers=1)
@asynccontextmanager
async def startup(application):
    query("UPDATE runs SET status='Interrupted' WHERE status IN ('Queued','Running')")
    yield

app=FastAPI(title="AutoPhysLab",lifespan=startup)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])
def query(sql,args=()):
    with closing(sqlite3.connect(db,timeout=10)) as conn, conn:
        conn.row_factory=sqlite3.Row
        return [dict(row) for row in conn.execute(sql,args)]
query("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, config TEXT, status TEXT, state TEXT)")

@app.get("/api/health")
def health():
    query("SELECT 1")
    return {"database":"online","groq_configured":bool(os.getenv("GROQ_API_KEY")),"model":"openai/gpt-oss-120b"}

@app.get("/api/simulators")
def catalog(): return CATALOG

@app.get("/api/runs")
def runs():
    records=query("SELECT id,created,config,status FROM runs ORDER BY rowid DESC")
    return [dict(r,config=json.loads(r["config"])) for r in records]

@app.get("/api/runs/{ident}")
def run(ident:str):
    rows=query("SELECT * FROM runs WHERE id=?",(ident,))
    if not rows: raise HTTPException(404,"Unknown run")
    r=rows[0]
    return dict(r,state=json.loads(r["state"]),config=json.loads(r["config"]))

@app.get("/api/runs/{ident}/report",response_class=PlainTextResponse)
def report(ident:str):
    r=run(ident); s=r["state"]; c=r["config"]
    rows=s.get("rows",[])
    metrics=s.get("metrics",{})
    name,unit,_,_,output,outunit,_=CATALOG[c["simulator"]]
    lines=["# AutoPhysLab experimental report","",f"Run {ident} · {r['created']} UTC · {r['status']}",
           "","## Research objective",f"{c['objective']} study of {output.lower()} as a function of {name.lower()}.",
           "","## Environment and hypothesis",f"Numerical {c['simulator']} simulator with fixed secondary controls.",
           s.get("hypothesis","Awaiting hypothesis."),"","## Methodology and design",
           f"Strategy {c['strategy']}. Maximum {c['budget']} trials. Relative Gaussian measurement noise {100*c['noise']:.2f}%.",
           "","## Experimental observations","",f"| Trial | {name} ({unit}) | {output} ({outunit}) | Seed |","|---|---:|---:|---:|"]
    for i,row in enumerate(rows,1):
        lines.append(f"| EXP{i:03d} | {row['x']:.6g} | {row['y']:.6g} | {row['seed']} |")
    lines.extend(["","## Statistical analysis"])
    for key,value in metrics.items():
        lines.append(f"- {key.replace('_',' ')} = {value:.6g}" if isinstance(value,(float,int)) else f"- {key.replace('_',' ')} = {value}")
    lines.extend(["","## Validation and discussion"])
    if c["objective"]=="scaling":
        lines.append("Error at each new trial uses a prediction fitted to earlier measurements. The scheduled three-trial checkpoints require six observations, adequate design coverage and at most 5% relative prediction RMSE for support.")
    else:
        lines.append("The best observed response is selected from the budgeted trials. Under noise this can overstate the achievable performance.")
    lines.extend(["","## Conclusion",f"The recorded decision is {metrics.get('status','pending')}.","","## Limitations",
                  "Results describe this simulated system. Adaptive sampling and repeated checks make these exploratory conclusions. The numerical trajectory and noisy summary measurement use different observation models.",
                  "","## Reproducibility",f"Initial seed {c['seed']}. Mode {c['mode']}. Provider requests {s.get('calls',0)}.",
                  "Integration uses SciPy solve_ivp. Each measurement records its own seed in the observation table."])
    return "\n".join(lines)

@app.post("/api/runs",status_code=202)
def create(config:Config):
    if config.mode=="live" and not os.getenv("GROQ_API_KEY"): raise HTTPException(409,"Provider key missing")
    ident=uuid.uuid4().hex[:16]
    query("INSERT INTO runs(id,config,status,state) VALUES(?,?,'Queued','{}')",(ident,config.model_dump_json()))
    def execute():
        def save(state):
            query("UPDATE runs SET state=? WHERE id=?",(json.dumps(state,allow_nan=False),ident))
        query("UPDATE runs SET status='Running' WHERE id=? AND status='Queued'",(ident,))
        try:
            workflow(config,save,lambda:query("SELECT status FROM runs WHERE id=?",(ident,))[0]["status"]=="Cancelled")
            status="Completed"
        except InterruptedError:
            status="Cancelled"
        except Exception as exc:
            status="Failed · "+type(exc).__name__
        query("UPDATE runs SET status=? WHERE id=? AND status!='Cancelled'",(status,ident))
    pool.submit(execute)
    return {"id":ident}

@app.post("/api/runs/{ident}/cancel")
def cancel(ident:str):
    query("UPDATE runs SET status='Cancelled' WHERE id=? AND status IN ('Queued','Running')",(ident,))
    return {"status":run(ident)["status"]}

from physics import simulate
from pydantic import BaseModel, Field
from typing import Literal
class Manual(BaseModel):
    simulator:Literal["pendulum","spring","cooling","projectile"]
    x:float
    noise:float=Field(default=0,ge=0,le=.15)
    seed:int=Field(default=42,ge=0,le=1000000)

@app.post("/api/measurement")
def measure(c:Manual):
    try: return simulate(c.simulator,c.x,c.noise,c.seed)
    except ValueError as exc: raise HTTPException(422,str(exc)) from None

from external import router
from benchmark import compare
app.include_router(router)
from external_design import Contest, contest
app.post("/api/benchmark-series")(contest)

@app.post("/api/comparison",response_class=PlainTextResponse)
def comparison(config:Config):
    import csv, io
    stream=io.StringIO()
    writer=csv.DictWriter(stream,extrasaction="ignore",fieldnames="seed strategy status trials scale relative_rmse calls seconds error".split())
    writer.writeheader()
    writer.writerows(compare(config,["adaptive","sobol","random"],[config.seed]))
    return stream.getvalue()

if (ROOT/"frontend/dist").is_dir():
    app.mount("/",StaticFiles(directory=ROOT/"frontend/dist",html=True))








