import csv
from io import StringIO
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.research.reliability import evaluate
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace


RAW = Path("docs/seo-workspace/w8d-check.csv").read_bytes()


def test_manual_holdout_and_replay():
    report=evaluate(RAW)
    group,=report["groups"]
    validation,test=group["periods"]
    assert group["baseline"]==20 and validation["error"]==3
    assert (test["error"],test["naive"],test["bias"])==(4,20,-2)
    assert (test["total"],test["scored"],test["bounded"],test["covered"])==(3,2,2,1)
    assert "test includes abstentions" in group["reasons"]
    assert test["examples"][0]["residual"]==-6
    mismatch=evaluate(RAW.replace(b"2026-01-24,50",b"2026-01-25,50"))
    assert any("lead times" in r for r in mismatch["groups"][0]["reasons"])
    header,*rows=RAW.splitlines()
    assert evaluate(b"\n".join([header,*reversed(rows)]))==report
    with pytest.raises(ValueError):
        evaluate(RAW+rows[-1])


@pytest.mark.parametrize("before,after",[
    (b"site-c",b"SITE-A"),(b"2026-01-09",b"2026-01-08"),(b"2026-01-17",b"2026-01-19"),
    (b"32,28",b"nan,28"),(b"32,28",b"32,33"),(b"32,28",b"32,"),(b"gsc_clicks",b"impressions"),
    (b"10,,,",b"10,2,,"),(b"50,44",b"50.5,44")])
def test_bad_inputs(before,after):
    with pytest.raises(ValueError):
        evaluate(RAW.replace(before,after))


def test_binary_and_missing_baseline():
    rows=RAW.decode().splitlines()
    sample=[rows[0]]
    for line,(y,p) in zip(rows[1:],[(0,""),(1,""),(1,.75),(1,.9),(0,.8),(1,.1)],strict=True):
        sample.append(",".join([*line.replace("gsc_clicks","top10").split(",")[:11],str(y),str(p),"",""]))
    group,=evaluate("\n".join(sample).encode())["groups"]
    assert group["baseline"]==.5 and group["periods"][0]["error"]==.0625
    assert "test does not beat baseline" in group["reasons"]
    assert group["periods"][1]["bands"][-1]["observed"]==.5
    assert group["periods"][1]["bands"][-1]["n"]==2
    separate=evaluate(RAW.replace(b"site-c",b"site-z").replace(b"mobile,fixture,site-z",b"desktop,fixture,site-z"))
    assert len(separate["groups"])==2
    assert separate["groups"][0]["periods"][0]["naive"] is None


def test_validation_journey(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    for project in ("QA","Other"):
        history.add_project(project)
    origin="http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as client:
        url="/seo/data-providers?project=QA"
        doc=BeautifulSoup(client.get(url).text,"html.parser")
        token=doc.select_one("#validation [name=token]")["value"]
        def send(raw):
            return client.post("/seo/data-providers/validate",data=dict(token=token,project="QA"),
                files={"validation_file":("check.csv",raw)})
        assert send(b"bad").status_code==400
        page=send(RAW)
        assert "Insufficient evidence" in page.text
        assert page.url==send(RAW).url
        assert len(history.list_runs("QA"))==1
        key=page.url.params["validation"]
        assert client.get(url.replace("QA","Other")+"&validation="+key).status_code==404
        response=client.get(url+"&validation="+key+"&export=report")
        rows=list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        assert len(rows)==2 and float(rows[1]["Error"])==4
