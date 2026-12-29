"""On-demand topic candidates. Neither endpoint supplies search demand."""
import requests

HEADERS = {"User-Agent":"SherlockSEO/1.0 (https://github.com/FouadSarhadi/seo-software)"}


def topics(seed, language):
    if language not in {"fa","en","ar","de","fr","es","tr"} or not 1<=len(seed.strip())<=150:
        raise ValueError("Choose a topic and supported language.")
    params = dict(format="json",limit=10)
    sources = {
        "Wikipedia": (f"https://{language}.wikipedia.org/w/api.php",
                      dict(params,action="opensearch",search=seed,namespace=0)),
        "Wikipedia text": (f"https://{language}.wikipedia.org/w/api.php",
                           dict(action="query",format="json",list="search",srsearch='"'+seed+'"',
                                srlimit=10,srprop="",srnamespace=0)),
        "Wikidata": ("https://www.wikidata.org/w/api.php",
                     dict(params,action="wbsearchentities",language=language,search=seed,uselang=language)),
    }
    found = {}
    unavailable = []
    for name,(url,query) in sources.items():
        try:
            response = requests.get(url,params=query,headers=HEADERS,timeout=(3,6),allow_redirects=False)
            response.raise_for_status()
            payload = response.json()
            if name=="Wikipedia":
                labels = payload[1]
            elif name=="Wikipedia text":
                labels = [r["title"] for r in payload["query"]["search"]]
            else:
                labels = [word for hit in payload["search"] for word in
                          [hit.get("label"),*(hit.get("aliases") or [])]]
            for term in labels:
                if isinstance(term,str) and 1<=len(term.strip())<=150:
                    found.setdefault(term.strip(),set()).add(name)
        except (requests.RequestException,ValueError,TypeError,KeyError,IndexError,AttributeError):
            unavailable.append(name)
    return dict(items=[dict(term=k,sources=sorted(v)) for k,v in found.items()][:40],
                unavailable=unavailable)
