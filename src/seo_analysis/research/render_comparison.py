"""Compare an analyst-provided DOM observation with one exact crawl page."""
from datetime import datetime, timedelta, timezone
import json
from urllib.parse import urlsplit

from seo_analysis.core.urls import url_key
from seo_analysis.research.audit_duplicates import usable

TOOL = "studio.rendered-page"
FILE = "rendered.json"


def instant(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("A capture timestamp needs its time zone.")
    return stamp.astimezone(timezone.utc)


def parse_capture(raw, page):
    if not usable(page) or not page.observed_at:
        raise ValueError("Choose a complete, dated, direct HTML response.")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Paste the complete SEO Studio page capture.") from exc
    fields = {"url","observed","title","description","heading"}
    if (not isinstance(data,dict) or set(data)!=fields|{"version","headings","canonical"}
            or type(data["version"]) is not int or data["version"]!=1
            or type(data["headings"]) is not int or not 0<=data["headings"]<=100000
            or not isinstance(data["canonical"],list) or len(data["canonical"])>100
            or not all(isinstance(s,str) and len(s)<=8192 and not any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in s)
                       for s in [*(data[k] for k in fields),*data["canonical"]])):
        raise ValueError("Use the original capture with all fields intact.")
    for value in [data["url"],*data["canonical"]]:
        parts = urlsplit(value)
        if parts.scheme not in ("http","https") or not parts.hostname or parts.username is not None or parts.port==0:
            raise ValueError("Use public HTTP page addresses without credentials.")
    if urlsplit(data["url"]).fragment or url_key(data["url"])!=url_key(page.url):
        raise ValueError("Capture the same URL, including its query string, without a fragment.")
    if instant(data["observed"])>datetime.now(timezone.utc)+timedelta(minutes=5):
        raise ValueError("The capture time is in the future. Check the browser clock.")
    if not data["headings"] and data["heading"]:
        raise ValueError("The heading count conflicts with the first heading.")
    return data


def comparison(data,page):
    lag = (instant(data["observed"])-instant(page.observed_at)).total_seconds()
    fields = [("Title",page.title,data["title"]),("Description",page.meta,data["description"]),
              ("First H1",page.h1,data["heading"]),("H1 count",page.h1_count,data["headings"]),
              ("Canonical URLs",page.canonicals,tuple(data["canonical"]))]
    rows = [(label,a,b,"Unknown" if a is None else "Same" if a==b else "Different") for label,a,b in fields]
    return dict(observed=data["observed"],lag=round(lag/60,1),rows=rows)
