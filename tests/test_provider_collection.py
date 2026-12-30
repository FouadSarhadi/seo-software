from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.storage.history import History
from seo_analysis.research import collection
from seo_analysis.research.keyword_suggestions import public_request
from seo_analysis.research.public_sources import query_report


def test_automated_collection(tmp_path, monkeypatch):
    calls = []

    def fake(seed, language, country, names, **kwargs):
        assert not country and kwargs["unscoped"]
        calls.append(seed)
        return dict(counts={"Bing": 3}, items=[
            dict(term="olive oil", sources=["Bing"]),
            dict(term="olive oil cake", sources=["Google autocomplete", "YouTube suggestions"]),
            dict(term="olive oil price", sources=["Google autocomplete", "Bing"]),
            dict(term="wrong subject", sources=["Bing"]),
        ])

    monkeypatch.setattr(collection, "search", fake)
    ws = studio_workspace(tmp_path)
    History(ws).add_project("Demo")
    origin = "http://127.0.0.1:8766"
    with TestClient(create_studio(ws), base_url=origin, headers={"Origin": origin}) as client:
        path = "/seo/data-providers"
        doc = BeautifulSoup(client.get(path+"?project=Demo&panel=collect").text, "html.parser")
        token = doc.select_one("main [name=token]")["value"]
        data = {"token": token, "seed": "olive oil", "project": "Demo", "language": "en",
                "feed": "Bing", "expand": "on", "owned": "on"}
        response = client.post(path+"/collect", files={k: (None, v) for k, v in data.items()})
        assert response.status_code == 200 and "1 found by multiple" in response.text
        assert len(calls) == len(set(calls)) == 3 and "wrong subject" not in response.text
        link = BeautifulSoup(response.text, "html.parser").find("a", string="Open in Keyword Magic")
        magic = client.get(link["href"])
        assert magic.status_code == 200 and "olive oil price" in magic.text
        assert client.get(response.url).status_code == 200 and len(calls) == 3
        assert "olive oil price" in client.get(str(response.url)+"&export=csv").text
        assert client.get(str(response.url)+"&export=xlsx").content.startswith(b"PK")
        assert len(calls) == 3


def test_no_location_or_private_expansion(monkeypatch):
    for source in collection.DEFAULT:
        params = public_request(source, "نرم افزار", "fa", "")[1]
        assert "gl" not in params and "market" not in params
    calls = []

    def fake(seed, *args, **kwargs):
        calls.append(seed)
        return dict(items=[dict(term="olive price", sources=["Bing"])], counts={"Bing": 1})

    monkeypatch.setattr(collection, "search", fake)
    owned = dict(source={}, rows=[dict(query="olive private", site_clicks=2, site_impressions=12),
                                  dict(query="olive price", site_clicks=0, site_impressions=3)])
    result = collection.collect("olive", "en", "", ["Bing"], True, owned, True)
    assert result["site_only"] == 1 and "olive private" not in calls
    assert result["rows"][0]["clicks"] == 0 and len(calls) == 4


def test_webmaster_aliases():
    data = "Запрос;Клики;Показы\nфраза;1;42\n"
    report = query_report(data.encode("utf-16"), "Yandex Webmaster", "sample.org",
                          "2025-01-01", "2025-01-31", "all")
    assert report["impressions"] == 42
