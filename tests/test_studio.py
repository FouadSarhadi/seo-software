import json
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace
from test_seo_reports import ORIGIN, fixture_bundle, post_bundle, token_from


def test_atlas_product(tmp_path):
    ws = studio_workspace(tmp_path / "studio")
    atlas = (Path(__file__).parents[1] / "docs/seo-workspace/inventory.js").read_text("utf8")
    groups = json.loads(atlas.split("=", 1)[1].strip().rstrip(";"))["navVariants"][0]
    next(items for name, items in groups if name == "Extras").append("Search Discovery")
    with TestClient(create_studio(ws, 8972), base_url=ORIGIN) as client:
        home = client.get("/")
        assert home.url.path == "/seo/projects"
        assert "frame-ancestors" in home.headers["Content-Security-Policy"]
        token = BeautifulSoup(home.text, "html.parser").select_one("[name=token]")["value"]
        fields = {"name": "Persian", "website": "https://example.org", "token": token}
        assert client.post("/seo/projects", data=fields).status_code == 403
        headers = {"Origin": ORIGIN}
        create = client.post("/seo/projects", data=fields, headers=headers)
        assert create.url.path == "/seo/dashboard"
        assert client.post("/seo/projects", data=fields, headers=headers).status_code == 400
        assert History(ws).targets("Persian")[0]["url"] == fields["website"]
        page = BeautifulSoup(client.get("/").text, "html.parser")
        assert [[g.summary.text, [a.text for a in g.select("a")]] for g in page.select("aside nav div")] == groups
        hints = page.select("aside nav .tool-help")
        assert len(hints)==len(page.select("aside nav a"))==30
        for button in hints:
            tip = page.find(id=button["aria-describedby"])
            assert tip["role"]=="tooltip" and tip.has_attr("hidden")
            assert tip.b.text==button.parent.a.text and len(tip.text)-len(tip.b.text)>35
        for link in page.select("aside nav a"):
            response = client.get(link["href"])
            assert response.status_code == 200
            doc = BeautifulSoup(response.text, "html.parser")
            assert doc.title.text.endswith(" | Sherlock")
            assert doc.select_one(".sherlock-mark").get_text(strip=True) == "Sherlock"
            assert doc.select_one("aside [aria-current]").text == link.text
            assert doc.select_one("#project [selected]").text == "Persian"
            assert not doc.select(".rail")
        saved = post_bundle(client, token_from(client), fixture_bundle().model_dump_json())
        assert saved.status_code == 303
        assert client.get(saved.headers["location"]).status_code == 200
        assert client.get("/audit/new?project=Persian").status_code == 200
    with TestClient(create_studio(ws, 8972), base_url=ORIGIN) as client:
        assert client.get("/").url.path == "/seo/dashboard"
    assert not History(studio_workspace(tmp_path / "other")).projects()
