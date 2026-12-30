"""Exercise source updates without OAuth, live Google requests or a real scheduler."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from threading import Event
from time import monotonic, sleep

import pytest
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.connectors import search_console
from seo_analysis.connectors.google import GoogleConnection
from seo_analysis.storage.history import History
from seo_analysis.ui import owned_refresh
from seo_analysis.ui.owned_refresh import OwnedRefresh, UpdateBusy
from seo_analysis.ui.studio import create_studio, studio_workspace

ORIGIN = "http://127.0.0.1:8766"
PROP = "sc-domain:example.test"
FIELDS = dict(start="2026-03-01",end="2026-03-02",binding=PROP)
NOW = datetime(2026,3,7,10,tzinfo=timezone.utc)


def setup(tmp_path):
    ws = studio_workspace(tmp_path/"data")
    history = History(ws)
    for project in ("A","B"):
        history.add_project(project,website="https://example.test/")
        history.set_google_connection(project,"gsc",PROP,"Test")
    return history


def completed(updater, project="A"):
    until = monotonic()+20
    while monotonic()<until:
        with updater.guard:
            if not updater.workers:
                return updater.jobs[project]
        sleep(.02)
    raise AssertionError("Update did not settle")


def simulated_google(monkeypatch, calls, empty_day=None):
    @contextmanager
    def session(connection):
        assert connection.service=="gsc"
        yield PROP, object()

    def reply(_,method,url,*,json):
        day = json["startDate"]
        dims = json["dimensions"]
        calls.append((day,tuple(dims)))
        assert json["endDate"]==day and json["dataState"]=="final"
        if day==empty_day and dims==["date"]:
            return {"rows":[]}
        sample = dict(date=day,page="https://example.test/a",query="خودرو")
        return {"rows":[dict(keys=[sample[k] for k in dims],clicks=10,impressions=100,position=2.5)]}

    monkeypatch.setattr(GoogleConnection,"session",session)
    monkeypatch.setattr(search_console,"google_json",reply)


def test_partial_recovery_uses_only_missing_day_and_preserves_last_good(tmp_path,monkeypatch):
    history = setup(tmp_path)
    app = create_studio(history.workspace)
    updater = app.state.owned_refresh
    calls = []
    simulated_google(monkeypatch,calls,empty_day="2026-03-03")
    with TestClient(app,base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        def dashboard():
            return BeautifulSoup(client.get("/seo/dashboard?project=A").text,"html.parser")
        token=dashboard().select_one("[name=token]")["value"]
        data=dict(project="A",service="gsc",token=token,dashboard="1")
        def sync(**fields):
            result=client.post("/seo/insights/sync",data=data|fields,follow_redirects=False)
            assert result.status_code==303,result.text
            return completed(updater)
        first=sync(**FIELDS)
        assert first["state"]=="ready" and len(calls)==8
        report=dashboard()
        assert report.select_one("[data-gsc-trend=clicks] strong").text=="20"
        assert not updater.status("A","gsc")["schedule"]
        broken=sync(**(FIELDS|dict(end="2026-03-03")))
        assert broken["state"]=="partial" and broken["reused"]==8 and len(calls)==12
        report=dashboard()
        assert report.select_one("[data-gsc-trend=clicks] strong").text=="20"
        assert broken["result"] in report.find("a",string="Inspect partial report")["href"]
        assert "Showing the last complete report" in client.get("/seo/projects").text
        attempt=report.select_one('button[name=retry]')["value"]
        assert client.post("/seo/insights/sync",data=data|dict(project="B",retry=attempt)).status_code==400
        simulated_google(monkeypatch,calls)
        fixed=sync(retry=attempt)
        assert fixed["state"]=="ready" and fixed["reused"]==11 and len(calls)==13
        assert calls[-1]==("2026-03-03",("date",))
        assert dashboard().select_one("[data-gsc-trend=clicks] strong").text=="30"
        assert client.post("/seo/insights/sync",data=data|dict(retry=attempt)).status_code==400
        assert client.post("/seo/insights/refresh",data=data|dict(binding=PROP,attempt=fixed["id"],
                           cadence="1",token="bad")).status_code==403
        schedule=data|dict(binding=PROP,attempt=fixed["id"],cadence="7")
        assert client.post("/seo/insights/refresh",data=schedule,follow_redirects=False).status_code==303
        assert "Updates · Weekly" in dashboard().text
        assert "Next update due" in client.get("/seo/projects").text
        assert client.post("/seo/insights/refresh",data=schedule|{"cadence":"0"}).status_code==200
        assert not updater.status("A","gsc")["schedule"]
        assert token not in str(updater.status("A","gsc"))
        # A corrupt daily cache entry must not displace or corrupt its prior published report.
        import json
        report_file=history.workspace.runs_dir / fixed["result"] / "performance.json"
        snapshot=json.loads(report_file.read_text("utf8"))
        last=snapshot["source"]["partitions"][-1]
        path=history.workspace.runs_dir / last["run"] / "dataset.json"
        cached=json.loads(path.read_text("utf8"))
        cached["source"]["dimensions"]=["date"]
        path.write_text(json.dumps(cached),"utf8")
        refreshed=sync(**(FIELDS|dict(end="2026-03-03")))
        assert refreshed["state"]=="ready" and refreshed["reused"]==11 and len(calls)==14
        assert calls[-1]==("2026-03-03",("date","page","query"))
        assert json.loads(report_file.read_text("utf8"))==snapshot


def test_stopping_duplicate_and_interrupted_collection(tmp_path,monkeypatch):
    history=setup(tmp_path)
    running=Event()
    release=Event()
    def blocked(history,project,service,fields,progress):
        running.set()
        release.wait(5)
        assert progress.get("stop")
        raise ValueError("private failure text")
    monkeypatch.setattr(owned_refresh,"collect",blocked)
    first=OwnedRefresh(history,lambda:NOW)
    other=OwnedRefresh(history,lambda:NOW)
    job=first.submit("A","gsc",FIELDS|dict(client_file="private",token="secret",refresh="1"))
    assert running.wait(5)
    try:
        for runner in (first,other):
            with pytest.raises(UpdateBusy):
                runner.submit("A","gsc",FIELDS)
        other.store.recover()
        assert other.status("A","gsc")["latest"]["state"]=="running"
        with pytest.raises(UpdateBusy):
            first.cancel("A","ga4",job["id"])
        with pytest.raises(UpdateBusy):
            first.cancel("A","gsc","stale")
        first.cancel("A","gsc",job["id"])
    finally:
        release.set()
    assert completed(first)["state"]=="stopped"
    receipt=other.status("A","gsc")["latest"]
    assert "secret" not in str(receipt) and "private" not in str(receipt)
    assert other.store.retry_fields("A","gsc",receipt["id"])==FIELDS
    abandoned=other.store.begin("A","gsc",FIELDS,"manual",NOW)
    first.store.recover()
    assert first.status("A","gsc")["latest"]["state"]=="interrupted"
    assert first.store.retry_fields("A","gsc",abandoned["id"])==FIELDS
    def failure(*args):
        raise RuntimeError("never echo an OAuth exception")
    monkeypatch.setattr(owned_refresh,"collect",failure)
    other.submit("A","gsc",{"retry":abandoned["id"]})
    assert completed(other)["state"]=="failed"
    assert "OAuth" not in str(first.status("A","gsc"))


def test_opt_in_schedule_catches_up_once_respects_rebinding_and_preserves_scope(tmp_path,monkeypatch):
    history=setup(tmp_path)
    now=[NOW]
    updater=OwnedRefresh(history,lambda:now[0])
    calls=[]
    simulated_google(monkeypatch,calls)
    with pytest.raises(ValueError):
        updater.configure("A","gsc",PROP,1,"made-up")
    updater.submit("A","gsc",FIELDS)
    manual=completed(updater)
    assert manual["state"]=="ready"
    with pytest.raises(ValueError):
        updater.configure("B","gsc",PROP,1,manual["id"])
    updater.configure("A","gsc",PROP,7,manual["id"])
    updater.tick()
    assert len(calls)==8 and not updater.store.due(NOW.date())
    now[0]+=timedelta(days=19)
    restarted=OwnedRefresh(history,lambda:now[0])
    requests=[]
    def capture(history,project,service,fields,progress):
        requests.append(fields)
        return manual["result"]
    monkeypatch.setattr(owned_refresh,"collect",capture)
    due = restarted.store.due(now[0].date())[0]
    restarted.tick()
    assert completed(restarted)["reason"]=="scheduled"
    restarted.tick()
    updater.tick()
    assert requests == [dict(start="2026-01-26",end="2026-03-22",binding=PROP)]
    assert restarted.status("A","gsc")["schedule"]["next_day"]=="2026-04-02"
    with pytest.raises(ValueError,match="changed"):
        updater.submit("A","gsc",requests[0],scheduled=due)
    history.set_google_connection("A","gsc","sc-domain:another.test","Another")
    assert restarted.status("A","gsc")["schedule"] is None
    assert not restarted.status("A","gsc")["attempts"]
    with pytest.raises(ValueError,match="changed"):
        restarted.submit("A","gsc",FIELDS)
    now[0]+=timedelta(days=10)
    restarted.tick()
    assert len(requests)==1


def test_ga4_retry_uses_the_confirmed_landing_origin_and_stream(tmp_path):
    history=setup(tmp_path)
    prop="properties/123"
    history.set_google_connection("A","ga4",prop,"Test")
    updater=OwnedRefresh(history,lambda:NOW)
    fields=FIELDS|dict(binding=prop,origin="https://example.test",channel="google",stream="222")
    for changes in ({"origin":"https://user:pass@example.test"},{"stream":"invalid"},{"channel":"none"}):
        with pytest.raises(ValueError):
            updater.submit("A","ga4",fields|changes)
    settings=owned_refresh.settings_for("ga4",fields|{"token":"never store this"},NOW)
    assert settings==fields
    updater.validate_site("A","ga4",prop,settings)
    with pytest.raises(ValueError,match="matching"):
        updater.validate_site("A","ga4",prop,settings|dict(origin="https://another.test"))
    attempt=updater.store.begin("A","ga4",settings,"manual",NOW)
    updater.store.recover()
    assert updater.store.retry_fields("A","ga4",attempt["id"])==fields
    history.remove_google_connection("A","ga4")
    with pytest.raises(ValueError):
        updater.store.retry_fields("A","ga4",attempt["id"])


def test_completion_during_dashboard_assembly_keeps_the_poll(tmp_path,monkeypatch):
    from seo_analysis.ui import dashboard
    history=setup(tmp_path)
    app=create_studio(history.workspace)
    simulated_google(monkeypatch,[])
    with TestClient(app,base_url=ORIGIN) as client:
        updater=app.state.owned_refresh
        updater.submit("A","gsc",FIELDS)
        finished=completed(updater)
        assert finished["state"]=="ready"
        running=finished|dict(state="running")
        updater.jobs["A"]=running
        catalog=dashboard.catalog
        def finish_after_read(*args):
            running.update(finished)
            return {}
        monkeypatch.setattr(dashboard,"catalog",finish_after_read)
        url="/seo/dashboard?project=A&google=sync"
        first=client.get(url)
        assert "Syncing Search Console" in first.text and 'http-equiv="refresh"' in first.text
        monkeypatch.setattr(dashboard,"catalog",catalog)
        assert "Sync complete." in client.get(url).text


def test_force_refresh_reuses_local_history_beyond_google_window(tmp_path, monkeypatch):
    from seo_analysis.ui import owned_sync

    history = setup(tmp_path)
    calls = []
    simulated_google(monkeypatch, calls)
    monkeypatch.setattr(owned_sync, "reporting_end", lambda: NOW.date())
    owned_sync.collect(history, "A", "gsc", FIELDS, {})
    assert len(calls) == 8
    calls.clear()
    monkeypatch.setattr(owned_sync, "reporting_end", lambda: NOW.date().replace(year=2028))
    progress = {}
    owned_sync.collect(history, "A", "gsc", FIELDS | {"refresh":"1"}, progress)
    assert progress["completed"] == 8
    assert not calls
