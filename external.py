import json, os, subprocess, sys
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router=APIRouter()
class Evaluation(BaseModel):
    point:dict[str,float]|None=Field(default=None,max_length=20)

@router.post("/api/external/{kind}")
def evaluate(kind:Literal["summit","olympus"], request:Evaluation):
    executable=os.getenv(kind.upper()+"_PYTHON",sys.executable)
    env={k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","PATH","WINDIR","TEMP","TMP","HOME","USERPROFILE","LOCALAPPDATA"}}
    try:
        proc=subprocess.run([executable,str(Path(__file__).with_name("external_worker.py"))],env=env,
            input=json.dumps({"kind":kind,"point":request.point}),capture_output=True,text=True,timeout=45,check=True)
        result=json.loads(proc.stdout)
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        raise HTTPException(503,type(e).__name__) from None
    if "error" in result: raise HTTPException(422 if result["error"]=="Invalid benchmark point" else 503,result["error"])
    return result

