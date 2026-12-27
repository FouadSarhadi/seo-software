import csv
from io import StringIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from bs4 import BeautifulSoup

from seo_analysis.research.window_check import reconcile
from seo_analysis.research.reliability import evaluate
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace


DOC = Path("docs/seo-workspace")
FORECAST = (DOC/"w8d-forecasts.csv").read_bytes()
LABELS = (DOC/"w8d-outcomes.csv").read_bytes()


def test_independent_demand_ranges():
    check = reconcile(FORECAST,LABELS)
    assert check["counts"]==dict(Training=1,Inside=1,Below=1,Above=1,**{"Outcome only":1,"Forecast only":1})
    assert [r.get("distance") for r in check["rows"]]==[None,20,10,0,None,None]
    assert check["exact_count"]==1
    assert reconcile(FORECAST.replace(b",70",b","),LABELS)["counts"]["Abstained"]==1
    outcome = LABELS.replace(b"80,100",b"0,0")
    assert reconcile(FORECAST,outcome)["exact_count"]==3


@pytest.mark.parametrize("field,replacement",[
    (b"tokens-v2",b"tokens-v3"),(b"topic-c",b"topic-a"),(b"2026-01-08,validation",b"2026-01-10,validation"),
    (b"2026-01-24",b"2026-01-25"),(b",70",b",nan"),(b"2026-01-17,70",b"2026-01-16,70")])
def test_reject_contaminated_forecasts(field,replacement):
    with pytest.raises(ValueError):
        reconcile(FORECAST.replace(field,replacement,1),LABELS)


def test_prepared_clicks_reproduce_direct_validation():
    from seo_analysis.research.window_check import FORECAST as fields, LABEL, exact_rows
    from seo_analysis.research.reliability import FIELDS
    original = (DOC/"w8d-check.csv").read_bytes()
    rows = list(csv.DictReader(StringIO(original.decode())))
    for row in rows:
        row.update(feature_version="click-features-v2",feature_source="prior",cutoff=row["issued"],
                   minimum=row["actual"],maximum=row["actual"])
    def file(headers, data):
        buffer=StringIO()
        writer=csv.writer(buffer)
        writer.writerow(headers)
        writer.writerows(data)
        return buffer.getvalue().encode()
    forecast=file(fields,([row[k] for k in fields] for row in rows))
    outcomes=file(LABEL,([row[k] for k in LABEL] for row in reversed(rows)))
    report=reconcile(forecast,outcomes)
    assert report["counts"]=={"Training":2,"Exact outcome":3,"Abstained":1}
    prepared=evaluate(file(FIELDS,exact_rows(report)))
    for check in (prepared,evaluate(original)):
        test=check["groups"][0]["periods"][1]
        assert (test["error"],test["naive"],test["bias"],test["scored"])==(4,20,-2,2)


def test_invalid_labels():
    for raw in [LABELS.replace(b"fixture-b",b"FIXTURE-A"),LABELS.replace(b"80,100",b"90,70"),
                LABELS+LABELS.splitlines()[-1],LABELS.replace(b"search_volume",b"gsc_clicks")]:
        with pytest.raises(ValueError):
            reconcile(FORECAST,raw)
    with pytest.raises(ValueError):
        reconcile(FORECAST.replace(b"search_volume",b"ga4_sessions"),LABELS.replace(b"search_volume",b"ga4_sessions"))


def test_windows_journey(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    for project in ("QA","Other"):
        history.add_project(project)
    origin="http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as client:
        url="/seo/data-providers?project=QA"
        token=BeautifulSoup(client.get(url).text,"html.parser").select_one("#windows [name=token]")["value"]
        def send(labels):
            return client.post("/seo/data-providers/windows",data=dict(project="QA",token=token),
                files={"forecast":("a.csv",FORECAST),"labels":("b.csv",labels)})
        assert send(b"bad").status_code==400
        page=send(LABELS)
        assert page.status_code==200 and "Outcome only (1)" in page.text
        assert send(LABELS).url==page.url and len(history.list_runs("QA"))==1
        report=url+"&windows="+page.url.params["windows"]
        assert client.get(report.replace("QA","Other")).status_code==404
        selected=client.get(report+"&outcome=Above")
        assert len(BeautifulSoup(selected.text,"html.parser").select("#windows tbody tr"))==1
        raw=client.get(report+"&export=exact").content
        assert [r["actual"] for r in evaluate(raw)["rows"]]==[90]
        exported=client.get(report+"&outcome=Above&export=windows").content.decode("utf-8-sig")
        assert len(list(csv.DictReader(StringIO(exported))))==6
