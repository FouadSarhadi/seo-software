"""Normalize keyword exports. Keep paid competition, relative interest and organic KD separate."""

from datetime import date
from calendar import month_abbr
import csv
from io import StringIO
import json
from math import isfinite
import re

from seo_analysis.connectors.gsc import to_float

KEYWORD_HEADERS = {
    "query": (
        "keyword text",
        "search term",
        "کلمات کلیدی",
        "کلمه",
        "واژه",
        "کیورد",
        "عبارت جستجو",
        "کلمه‌کلیدی",
        "کلمات",
        "عبارت جست‌وجو",
        "کلیدواژه",
    ),
    "volume": (
        "avg. monthly searches",
        "average monthly searches",
        "monthly search volume",
        "search volume (avg)",
        "avg monthly searches",
        "حجم جستجوی ماهانه",
        "جستجوی ماهانه",
        "تعداد جستجو",
    ),
    "intent": (
        "intents",
        "search intents",
        "نیت جستجو",
        "نیت",
        "اینتنت",
        "قصد جستجو",
        "نوع جستجو",
    ),
    "difficulty": (
        "keyword difficulty (%)",
        "difficulty",
        "keyword difficulty %",
        "سختی کلمه کلیدی",
        "سختی",
    ),
    "cpc_usd": ("cpc ($)", "avg. cpc (usd)"),
    "global_volume": (
        "global volume",
        "global search volume",
        "global_volume",
        "حجم جستجوی جهانی",
    ),
    "trend_signal": ("trends signal",),
    "surface": ("suggestion surface",),
}
MONTHS = {m.lower(): n for n, m in enumerate(month_abbr) if m}


def keyword_number(name, value):
    if isinstance(value, bool):
        return None
    if name == "difficulty" and isinstance(value, str):
        value = value.strip().rstrip("%٪")
    if isinstance(value, str):
        value = value.strip().replace("٬", ",").replace("٫", ".")
    if isinstance(value, str) and value.endswith(("%", "٪")):
        return None
    n = to_float(value)
    if n is None or not isfinite(n) or n < 0 or (name == "difficulty" and n > 100):
        return None
    return n


def _monthly(header):
    label = str(header).strip().lower()
    matched = re.fullmatch(r"(?:searches:\s*)?([a-z]{3})[ -](20\d\d)", label)
    if matched and matched[1] in MONTHS:
        return f"{matched[2]}-{MONTHS[matched[1]]:02}"
    if re.fullmatch(r"(?:searches:\s*)?20\d\d-(?:0[1-9]|1[0-2])", label):
        return label[-7:]
    return ""


def monthly_columns(headers):
    return sorted((stamp, col) for col in headers if (stamp := _monthly(col)))


def add_keyword_details(row, source, monthly):
    currency = str(source.get("Currency") or source.get("currency") or "").upper()
    if "cpc_usd" not in row and currency == "USD" and "CPC" in source:
        row["cpc_usd"] = keyword_number("cpc_usd", source["CPC"])
    if monthly:
        row["trend"] = [
            dict(date=d, volume=keyword_number("volume", source[col]))
            for d, col in monthly
        ]
    elif isinstance(source.get("_monthly_volumes"), list):
        row["trend"] = source["_monthly_volumes"]
    if row.get("surface"):
        row["surfaces"] = [row["surface"]]
        row["is_question"] = row["surface"] == "Google questions"


def delimited(text, headers):
    """Handle Ads planner preambles, Trends relatedQueries sections and ordinary exports."""
    sample = text[:16384].splitlines()[:12]
    markers = {"TOP", "RISING"}
    if any(line.strip().upper() in markers for line in sample):
        section = ""
        for cells in csv.reader(StringIO(text)):
            if not cells:
                continue
            if len(cells) == 1 and cells[0].strip().upper() in markers:
                section = cells[0].strip().upper()
            elif section and len(cells) >= 2 and cells[0].strip():
                yield {
                    "Keyword": cells[0].strip(),
                    "Trends signal": section + " " + cells[1].strip(),
                }
        return
    for i, line in enumerate(sample):
        delim = max(("\t", ",", ";"), key=line.count)
        parts = next(csv.reader([line], delimiter=delim), [])
        if any(cell.strip().casefold() in headers for cell in parts):
            stream = StringIO(text, newline="")
            for _ in range(i):
                stream.readline()
            yield from csv.DictReader(stream, delimiter=delim)
            return
        if i == 0 and line.strip() and any(sep in line for sep in ("\t", ",", ";")):
            # Keep arbitrary, explicitly mapped headers, unless this is a Planner date/export preamble.
            if not re.search(r"(?i)keyword (?:stats|plan)|\d{4}", line):
                break
    stream = StringIO(text, newline="")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    yield from csv.DictReader(stream, dialect=dialect)


def _metric_row(hit):
    info = hit.get("keyword_data", hit)
    metrics = (
        info.get("keyword_info")
        or info.get("keywordMetrics")
        or info.get("keyword_metrics")
        or info
    )
    monthly = (
        metrics.get("monthlySearchVolumes")
        or metrics.get("monthly_search_volumes")
        or metrics.get("monthly_searches")
        or []
    )
    timeline = []
    for point in monthly:
        raw = str(point["month"])
        month = int(raw) if raw.isdecimal() else MONTHS[raw[:3].lower()]
        stamp = date(int(point["year"]), month, 1).isoformat()[:7]
        timeline.append(
            dict(
                date=stamp,
                volume=keyword_number(
                    "volume",
                    point.get(
                        "monthlySearches",
                        point.get("monthly_searches", point.get("search_volume")),
                    ),
                ),
            )
        )
    # A Google Ads competition index or a bid is not keyword difficulty or actual CPC.
    props = info.get("keyword_properties") or {}
    intent = info.get("search_intent_info") or {}
    return {
        "Keyword": info.get("keyword") or hit.get("text") or hit.get("query"),
        "Volume": metrics.get(
            "avgMonthlySearches",
            metrics.get("avg_monthly_searches", metrics.get("search_volume")),
        ),
        "KD": props.get("keyword_difficulty"),
        "CPC (USD)": metrics.get("cpc_usd"),
        "Intent": intent.get("main_intent"),
        "_monthly_volumes": sorted(timeline, key=lambda p: p["date"]),
    }


def keyword_json(raw):
    """Only read selected documented fields, never persist an entire provider response."""
    try:
        response = json.loads(raw)
        if isinstance(response, dict) and "tasks" in response:
            for task in response["tasks"]:
                for result in task.get("result") or []:
                    for item in result.get("items") or []:
                        yield _metric_row(item)
            return
        if isinstance(response, dict) and any(
            k in response
            for k in ("related_questions", "related_searches", "suggestions")
        ):
            for key, field, kind in (
                ("related_questions", "question", "Google questions"),
                ("related_searches", "query", "Google related searches"),
                ("suggestions", "value", "Autocomplete"),
            ):
                for suggestion in response.get(key, []):
                    yield {"Keyword": suggestion.get(field), "Suggestion surface": kind}
            return
        items = response if isinstance(response, list) else response["results"]
        for item in items:
            yield _metric_row(item)
    except (
        TypeError,
        KeyError,
        ValueError,
        AttributeError,
        OverflowError,
        RecursionError,
    ) as exc:
        raise ValueError("Choose a supported keyword JSON response.") from exc
