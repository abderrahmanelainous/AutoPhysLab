from fastapi.testclient import TestClient
import pytest, time
import app

@pytest.fixture
def api(tmp_path,monkeypatch):
    path=tmp_path/"test.db"
    with app.sqlite3.connect(app.db) as source, app.sqlite3.connect(path) as dest:
        source.backup(dest)
    monkeypatch.setattr(app,"db",path)
    return TestClient(app.app)

def test_lifecycle(api):
    assert api.get("/api/health").status_code==200
    assert api.post("/api/runs",json={"budget":-1}).status_code==422
    created=api.post("/api/runs",json={"budget":3}).json()["id"]
    url="/api/runs/"+created
    for _ in range(150):
        record=api.get(url).json()
        if record["status"]=="Completed": break
        time.sleep(.05)
    assert record["state"]["metrics"]["status"]=="INCONCLUSIVE"
    assert len(record["state"]["rows"])==3
    assert "EXP003" in api.get(url+"/report").text
    assert api.get("/api/runs/unknown").status_code==404

def test_external_contract(api):
    assert api.post("/api/external/rogue",json={}).status_code==422
    assert api.post("/api/external/olympus",json={"point":{"x":"hello"}}).status_code==422

def test_live_schema_and_budget():
    from experiment import Decision
    from pydantic import ValidationError
    with pytest.raises(ValidationError): Decision.model_validate_json('{"strategy":"shell"}')
