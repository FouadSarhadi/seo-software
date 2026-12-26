import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.imports import ExportInput
from seo_analysis.research.observation_bundle import ObservationBundle
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace

DOC = Path("docs/seo-workspace")
ORIGIN = "http://127.0.0.1:8766"


def test_reconcile_compare_and_refresh(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Research")
    store = KeywordStore(history)
    store.create_list("Research","Ideas","IR")
    source = ToolRunner(ws).run(tools.IMPORT, ExportInput(str((DOC/"w3-catalog.csv").resolve()),
        "keywords","Example","2026-01-03",locale="fa-IR"),project="Research",log=lambda _:None)
    assert source.status == "succeeded"
    ids = [save_bundle(history,"Research",ObservationBundle.model_validate_json((DOC/f"w3-{name}.json").read_bytes()))
           for name in ("search","reference")]
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        def doc(path, **params):
            result = client.get(path,params=params) if params else client.get(path)
            assert result.status_code == 200,result.text[:180]
            return BeautifulSoup(result.content,"html.parser").main

        def records(path):
            return list(csv.DictReader(StringIO(client.get(path).content.decode("utf-8-sig"))))

        fields = dict(project="Research",catalog=source.run_id,region="IR",language="fa")
        bulk = doc("/seo/keyword-magic-tool-2-0", **fields, tab="bulk", min_volume="20",
                   terms="خرید خودرو\nred car\nmissing")
        rows = records(bulk.select_one("a[href*='reconcile=1']")["href"])
        assert [r["Status"] for r in rows] == ["Matched","Matched","Filtered","Missing"]
        assert any(r["Intent"]=="Transactional" and float(r["Provider KD"])==35
                   and float(r["CPC (USD)"])==0.12 for r in rows[:2])
        assert {float(r["Reported volume"]) for r in rows[:2]} == {50,40}
        assert "2 phrases with one measured row" in doc("/seo/keyword-magic-tool",**fields).text
        group = doc("/seo/keyword-magic-tool",**fields).select_one("a[href*='subtopic=car']")
        assert len(doc(group["href"]).select("tbody tr")) == 1
        assert "does not verify" in doc("/seo/keyword-magic-tool", **(fields|{"region":"FR"})).text
        magic = doc("/seo/keyword-magic-tool",**fields,questions="yes",mode="broad",seed="خودرو")
        assert len(magic.select("tbody tr")) == 1
        token = magic.select_one("[name=token]")["value"]

        def post(op, **kwargs):
            result = client.post("/seo/keywords/"+op,data=dict(project="Research",token=token,**kwargs),
                                 follow_redirects=False)
            assert result.status_code==303,result.text
        post("save-catalog",list="Ideas",catalog=source.run_id,row=[r["Source row"] for r in rows[:2]])
        assert len(store.members("Research","Ideas")) == 1
        overview = doc("/seo/keyword-overview",project="Research",dataset=ids[0],capture="fa2")
        assert "fa-IR" in overview.select_one(".seo-kpis").text
        result = doc(overview.select_one("a[href*='compare_samples']")["href"])
        assert "2 shared URLs" in result.text and "0 identical positions" in result.text
        post("create-campaign", name="Monitor",host="example.test",engine="Google",language="fa",
             device="mobile",market="IR",collector="Fixture",start="2026-01-01")
        for _ in range(2):
            for capture in ("fa2","en2"):
                post("save-observation",list="Ideas",dataset=ids[0],capture=capture)
            post("track",list="Ideas",campaign="Monitor",term=["خرید خودرو","red car"])
        assert len(store.tracked("Research","Monitor")) == 2
        base="/seo/position-tracking?project=Research&campaign=Monitor&competitor=rival.test&through=2026-01-0"
        board=doc(base+"2")
        assert "rival.test" in board.select_one("#pages-ranked").text
        assert "-1 places" in board.select_one("#alerts").text
        pending=doc(base+"3")
        queue=records(pending.select_one("a[href*='queue_export']")["href"])
        assert {r["Reason"] for r in queue} == {"Stale","Partial"}
        assert all(r["Last complete"].startswith("2026-01-02") for r in queue)
        response=client.post("/seo/import",data=dict(project="Research",campaign="Monitor",through="2026-01-03",
            token=token,destination="position-tracking"),files={"file":("refresh.json",(DOC/"w3-refresh.json").read_bytes())})
        assert response.url.params["campaign"]=="Monitor"
        refreshed=doc(base+"3")
        assert "Later attempt" in refreshed.select_one("#queue").text
        assert len(refreshed.select('td[data-state="Ranked"]')) == 6
        assert "No pending" not in refreshed.select_one("#queue").text
