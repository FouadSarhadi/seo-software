"""Offline characterization of SR traffic reports. Run from the checkout with src on PYTHONPATH."""
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace


def seed(ws, project, kind, rows, day, **metadata):
    run = uuid4().hex
    root = ws.runs_dir / run
    root.mkdir(parents=True)
    date = f"2026-10-{day:02}"
    stamp = date + "T12:00:00Z"
    source = dict(kind=kind, provider="Offline fixture", period_start=date, observed=date, **metadata)
    manifest = dict(run_id=run, tool_id="research.import", project=project, saved_target=None,
                    started_at=stamp, finished_at=stamp, status="succeeded", warnings=[],
                    counts={"rows": len(rows)}, parameters={"kind": kind, "observed": date},
                    artifacts=["dataset.json"])
    for file, data in [("run.json", manifest), ("dataset.json", dict(schema_version=1, source=source, rows=rows))]:
        (root / file).write_text(json.dumps(data), encoding="utf8")
    History(ws).index(root)
    return run


def run_probe(root):
    ws = studio_workspace(root)
    for project in ["Site", "Empty", "Null"]:
        History(ws).add_project(project)
    rows = [dict(row=1, url="https://example.test/a", query="a", impressions=99, clicks=10, rank=2),
            dict(row=2, url="https://example.test/b", query="b", impressions=1, clicks=0, rank=40)]
    seed(ws, "Site", "gsc", rows, 1, dimensions=["query", "page"], response_aggregation=["byPage"])
    seed(ws, "Null", "gsc", [dict(rows[0], clicks=None)], 2)
    seed(ws, "Site", "ga4", [dict(row=1, url="/a", sessions=71, conversions=1)], 5, channel="")
    # Independent reference, without using the product's summary or grouping helpers.
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE sample (impressions INTEGER, clicks INTEGER, rank REAL)")
        db.executemany("INSERT INTO sample VALUES (:impressions,:clicks,:rank)", rows)
        position, ctr = db.execute("SELECT SUM(rank*impressions)/SUM(impressions), "
                                   "100.0*SUM(clicks)/SUM(impressions) FROM sample").fetchone()
    finally:
        db.close()
    with TestClient(create_studio(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        def page(route, project):
            response = client.get(route, params={"project": project})
            response.raise_for_status()
            return BeautifulSoup(response.content, "html.parser")

        def value(doc, selector, label):
            item = next(el for el in doc.select(selector) if label in el.get_text(" ", strip=True))
            return item.strong.get_text(strip=True)

        legacy = page("/tools/search-traffic", "Site")
        status = page("/tools/search-traffic", "Empty")
        retrieved = next(tr.select("td")[-1].get_text(strip=True) for tr in status.select("tr")
                         if tr.td and tr.td.get_text(strip=True) == "Search Console" and len(tr.select("td")) == 4)
        missing = page("/seo/dashboard", "Null")
        insights = page("/seo/organic-traffic-insights", "Site")
        print("Traffic reader: position displayed", value(legacy, ".metrics span", "average position"),
              "vs compatible detail reference", round(position, 3))
        print("Traffic reader: CTR displayed", value(legacy, ".metrics span", "CTR"), "vs reference", ctr)
        print("Empty project: GSC retrieved", retrieved, "(expected Not yet)")
        print("Sherlock: missing clicks displayed", value(missing, "article", "Search Console clicks"),
              "(expected unavailable)")
        print("Sherlock: disjoint GSC and all-channel GA4 cards:",
              [el.get_text(" ", strip=True) for el in insights.select("article")])
        bad = {"project": "Site", "source": "unavailable"}
        for path in ["/seo/dashboard", "/seo/organic-traffic-insights"]:
            print(path, "missing explicit source HTTP", client.get(path, params=bad).status_code)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run_probe(Path(tmp))
