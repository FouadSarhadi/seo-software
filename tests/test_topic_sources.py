import pytest
import requests

from seo_analysis.research.topic_sources import topics


def test_topics_partial_and_duplicates(monkeypatch):
    def get(url,params,**kwargs):
        if params["action"]=="query":
            raise requests.Timeout()
        response=requests.Response()
        response.status_code=200
        response._content = (b'["seed",["one","one"]]' if "wikipedia" in url else
                             b'{"search":[{"label":"one","aliases":["two"]}]}')
        return response

    monkeypatch.setattr(requests,"get",get)
    report=topics("seed","fa")
    assert report["unavailable"]==["Wikipedia text"]
    assert report["items"]==[dict(term="one",sources=["Wikidata","Wikipedia"]),
                             dict(term="two",sources=["Wikidata"])]
    with pytest.raises(ValueError):
        topics("seed","invalid")
