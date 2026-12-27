import csv
from io import StringIO
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.search_diagnostics import annotate
from seo_analysis.storage.history import History
from seo_analysis.ui.dashboard import save
from seo_analysis.ui.insights import report
from seo_analysis.ui.studio import create_studio, studio_workspace


def diagnostics(values, partial=False):
    data = dict(source=dict(period_start="2026-01-01",observed="2026-01-06",partial=partial),
                pages=[dict(url="https://example.test/a",date=f"2026-01-0{i}",clicks=clicks,impressions=impressions)
                       for i,(clicks,impressions) in enumerate(values,1)])
    view = report(data,{},"2026-01-05","2026-01-06","","",False)
    annotate(view,data,"",False)
    return view["rows"][0]


def test_decline_decomposition():
    values = [(30,100)]*2+[(20,100)]*2+[(6,60)]*2
    row = diagnostics(values)
    assert row["signals"]==["loss","decay","ctr"]
    assert row["impression_effect"]==-12 and row["ctr_effect"]==-16
    assert row["change"]==-28 and row["prior_rate_gap"]==12
    assert row["ctr_delta_pp"]==-10
    assert diagnostics(values,True)["signals"]==[]
    assert diagnostics([(None,100)]+values[1:])["signals"]==["loss","ctr"]
    assert diagnostics(values[:4]+[(0,0)]*2)["signals"]==["loss","decay"]
    zero = diagnostics(values[:4]+[(0,100)]*2)
    assert zero["ctr_effect"]==-40
    for a,b in [(19,104),(1,4),(22,265),(0,15)]:
        row=diagnostics(values[:4]+[(a,b)]*2)
        assert row["impression_effect"]+row["ctr_effect"]==pytest.approx(row["change"])


def test_same_day_overlap_and_filtered_download(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Research")
    pages="Date,Page,Clicks,Impressions\n"
    pairs="Date,Page,Query,Clicks,Impressions\n"
    for i,c in enumerate([20,20,10,10,5,5],1):
        pages+=f"2026-01-0{i},https://example.test/a,{c},100\n"
        pairs+=f"2026-01-0{i},https://example.test/a,blue,{c},100\n"
    pairs+="2026-01-06,https://example.test/b,blue,1,6\n"
    pairs+="2026-01-05,https://example.test/c,blue,0,0\n"
    pairs+="2026-01-05,https://example.test/a,red,1,1\n"
    pairs+="2026-01-06,https://example.test/c,red,1,1\n"
    source=save(history,"Research",dict(property="sc-domain:example.test",start="2026-01-01",end="2026-01-06"),
                [pages.encode(),pairs.encode(),b"Date,Clicks,Impressions,Position\n2026-01-06,6,106,4\n"])
    with TestClient(create_studio(ws),base_url="http://127.0.0.1:8766") as client:
        def doc(path):
            result=client.get(path)
            assert result.status_code==200
            return BeautifulSoup(result.content,"html.parser").main
        path="/seo/organic-traffic-insights?"+urlencode(dict(project="Research",source=source,
            start="2026-01-05",end="2026-01-06",signal="decay"))
        page=doc(path)
        assert len(page.select("tbody tr"))==1
        query=doc(page.select_one("tbody a")["href"])
        assert "signal=decay" in query.select_one("#return-page")["href"]
        shared=doc(query.select_one('a[href*="signal=overlap"]')["href"])
        assert [r["value"] for r in shared.select("[name=terms]")]==["blue"]
        trend=shared.select_one('a[aria-label*="open page declines"]')
        assert "signal=overlap" not in trend["href"]
        assert doc(trend["href"]).select_one("tbody")
        detail=shared.select_one(".search-signals")
        assert "1 shared" in detail.text and "example.test/b" in detail.text
        assert doc(detail.a["href"]).select_one("#investigation h2").text=="blue"
        download=client.get(shared.select_one('a[href*="export=1"]')["href"])
        record,=csv.DictReader(StringIO(download.content.decode("utf-8-sig")))
        assert record["overlap_urls"]=="1" and float(record["prior_rate_gap"])==10
        assert client.get(path.replace("decay","overlap")).status_code==400
