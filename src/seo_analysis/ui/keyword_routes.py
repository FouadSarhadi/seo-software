"""Local SEO keyword panels and their project-scoped form actions."""
from collections import Counter, defaultdict
from hashlib import sha256
import csv
from datetime import date, datetime, timezone
from io import BytesIO, StringIO
import json
from math import isfinite
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from openpyxl import Workbook
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.core.tools import IMPORT
from seo_analysis.research.owned_keywords import TOOL as OWNED_KEYWORDS, attach, add_gaps
from seo_analysis.research.keyword_suggestions import SUGGEST
from seo_analysis.research.keyword_signals import describe
from seo_analysis.core.network import HttpOrigin
from seo_analysis.reporting.report import csv_safe
from seo_analysis.research.keyword_views import MODES, campaign_report, catalog_rows, matches
from seo_analysis.storage.keyword_store import KeywordStore, csv_terms, keyword_key, market
from seo_analysis.ui.uploads import export_form

DISCOVERY = {"keyword-magic-tool", "keyword-magic-tool-2-0"}


def table_export(name, headers, rows, format="csv"):
    rows = [[csv_safe(value) for value in row] for row in rows]
    if format == "xlsx":
        book = Workbook(write_only=True)
        title = "Site Audit" if name.startswith(("site-audit","audit-")) else "Keywords"
        sheet = book.create_sheet("Pages" if name == "gsc-pages" else title)
        sheet.append(headers)
        for row in rows:
            sheet.append(row)
        buffer = BytesIO()
        book.save(buffer)
        return Response(buffer.getvalue(),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'})
    if format not in {"csv", "semicolon"}:
        raise HTTPException(400, "Choose CSV, semicolon CSV or Excel.")
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";" if format == "semicolon" else ",")
    writer.writerow(headers)
    writer.writerows(rows)
    return Response("\ufeff" + buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})


def keyword_catalogs(runs, detail, artifact_path):
    catalogs = []
    for run in runs:
        if run["tool"] not in (IMPORT.id,OWNED_KEYWORDS,SUGGEST) or run["status"] not in {"succeeded", "partial"}:
            continue
        data = detail(run["id"])
        manifest = data["manifest"]
        if manifest.get("parameters", {}).get("kind") != "keywords" or "dataset.json" not in manifest["artifacts"]:
            continue
        meta = manifest["parameters"]
        catalogs.append(dict(ideas=run["tool"]==SUGGEST,market=catalog_market(meta),id=run["id"],
                             owned=run["tool"]==OWNED_KEYWORDS,label=meta.get("provider") or "Keyword import",
                             date=meta.get("observed"),locale=meta.get("locale"),device=meta.get("device"),
                             imported=run["tool"]==IMPORT.id and run["status"]=="succeeded"))
    return catalogs


BATCH_TOOL = "studio.keyword-batch"


def batch_terms(raw, limit):
    terms = [line.strip() for line in raw.splitlines() if line.strip()]
    if not 1 <= len(terms) <= limit or any(len(t)>512 or not keyword_key(t) for t in terms):
        raise HTTPException(400, f"Use 1 to {limit} terms of at most 512 characters each.")
    return terms


def group_overview(rows, order):
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["topic"]:
            groups[row["topic"]][keyword_key(row["term"])].append(row["volume"])
    summaries = []
    for name, phrases in groups.items():
        volumes = [v[0] for v in phrases.values() if len(v)==1 and v[0] is not None]
        summaries.append(dict(name=name, count=len(phrases), measured=len(volumes),
                              volume=sum(volumes) if volumes else None))
    if order=="volume":
        return sorted(summaries,key=lambda g:(g["volume"] is None,-(g["volume"] or 0),g["name"]))
    if order!="count":
        raise HTTPException(400,"Choose count or volume for groups.")
    return sorted(summaries,key=lambda g:(-g["count"],g["name"]))


def volume_history(source, catalogs, terms):
    """Compare adjacent dated snapshots only when both supply one measured row."""
    locale = (source.get("locale") or "").replace("_","-").casefold()
    provider = source.get("provider")
    end = source.get("observed")
    if not (locale and provider and end):
        return {}
    dates = defaultdict(list)
    for rid,data in catalogs:
        meta = data.get("source") or {}
        day = meta.get("observed")
        if (not day or day>end or meta.get("provider")!=provider
                or (meta.get("device") or "").casefold() != (source.get("device") or "").casefold()
                or (meta.get("locale") or "").replace("_","-").casefold()!=locale):
            continue
        hits = defaultdict(list)
        for row in catalog_rows(data,"","all","","",bulk=terms):
            hits[keyword_key(row["term"])].append(row)
        dates[day].append((rid,hits))
    result = {}
    for term in dict.fromkeys(terms):
        previous = None
        points = []
        for day in sorted(dates):
            files = [(rid,hits.get(keyword_key(term),[])) for rid,hits in dates[day]]
            rows = [r for _,found in files for r in found]
            volume = rows[0]["volume"] if len(rows)==1 and len(files)==1 else None
            if len(files)>1:
                status = "Multiple catalogs"
            elif not rows:
                status = "Missing term"
            elif len(rows)>1:
                status = "Multiple rows"
            else:
                status = "Unknown volume" if volume is None else "Measured"
            delta = volume-previous if previous is not None and volume is not None else None
            points.append(dict(day=day,status=status,volume=volume,delta=delta,files=files))
            previous = volume
        result[term] = points
    return result


def comparison_rows(primary, secondary, terms):
    buckets = []
    for data in (primary,secondary):
        hits = defaultdict(list)
        for row in catalog_rows(data,"","all","","",bulk=terms):
            hits[keyword_key(row["term"])].append(row)
        buckets.append(hits)
    a,b = [data.get("source") or {} for data in (primary,secondary)]
    locale = lambda s: (s.get("locale") or "").lower().replace("_","-")
    for term in dict.fromkeys(terms):
        left,right = [hits[keyword_key(term)] for hits in buckets]
        if not left or not right:
            status = "Missing evidence"
        elif len(left)!=1 or len(right)!=1:
            status = "Multiple source rows"
        elif not locale(a) or locale(a)!=locale(b):
            status = "Different or unknown locale"
        elif (a.get("device") or "").casefold() != (b.get("device") or "").casefold():
            status = "Different or unknown device"
        elif not a.get("observed") or a["observed"]!=b.get("observed"):
            status = "Different or unknown date"
        elif left[0]["volume"] is None or right[0]["volume"] is None:
            status = "Unknown volume"
        elif left[0]["volume"]==right[0]["volume"]:
            status = "Same reported volume"
        else:
            status = "Different reported volume"
        yield term,status,left,right


def metric_limits(name, label, criteria, maximum=None):
    bounds = []
    for side in ("min","max"):
        raw = criteria.get(f"{side}_{name}")
        try:
            number = float(raw) if raw else None
        except ValueError:
            raise HTTPException(400,f"Enter a nonnegative {label}.") from None
        if number is not None:
            if not isfinite(number) or number < 0:
                raise HTTPException(400,f"Enter a nonnegative {label}.")
            if maximum is not None and number > maximum:
                raise HTTPException(400,f"Choose {label} from 0 to {maximum}.")
        bounds.append(number)
    low, high = bounds
    if low is not None and high is not None and low > high:
        raise HTTPException(400,f"Minimum {label} exceeds maximum {label}.")
    return low, high


def discovery_context(request, project, runs, detail, artifact_path, *, bulk=False, site_history=None):
    args = request.query_params
    catalogs = keyword_catalogs(runs, detail, artifact_path)
    # A global search with no matching source must never silently select a different market.
    missing_source = args.get("catalog") == "matching"
    if missing_source:
        catalogs = []
    chosen = "" if missing_source else args.get("catalog", "") or (catalogs[0]["id"] if catalogs else "")
    if chosen and not any(item["id"] == chosen for item in catalogs):
        raise HTTPException(404, "Keyword source unavailable for this project.")
    criteria = {name: args.get(name, "")[:512]
                for name in ("seed", "include", "exclude", "topic", "terms", "min_volume", "max_volume")}
    criteria["terms"] = args.get("terms", "")
    if len(criteria["terms"]) > 13000:
        raise HTTPException(400, "Split requests longer than 13000 characters.")
    criteria.update(device=args.get("device","").lower(),questions=args.get("questions",""), region=args.get("region","").upper(),
                    language=args.get("language","").lower())
    filters = {"volume": metric_limits("volume","volume",criteria)}
    if not bulk:
        criteria.update({name:args.get(name,"").strip()[:512]
                         for name in ("intent","min_difficulty","max_difficulty","min_cpc_usd","max_cpc_usd")})
        filters["difficulty"] = metric_limits("difficulty","keyword difficulty",criteria,100)
        filters["cpc_usd"] = metric_limits("cpc_usd","CPC",criteria)
    if bulk:
        criteria.update(seed="", include="", exclude="", questions="")
    mode = "all" if bulk else args.get("mode", "all")
    if mode not in MODES:
        raise HTTPException(400, "Unknown keyword match mode.")
    context = dict(is_discovery=True, bulk=bulk, project=project, catalogs=catalogs, catalog=chosen,
                   mode=mode, modes=MODES, criteria=criteria, keyword_rows=[], topics=[], available=0,
                   missing_source=missing_source)
    if not chosen:
        return context
    data = json.loads(artifact_path(detail(chosen), "dataset.json").read_text(encoding="utf-8"))
    site_id = args.get("site","") if site_history is not None and not bulk else ""
    if site_id:
        from seo_analysis.ui.dashboard import catalog as gsc_reports
        from seo_analysis.research.owned import mapping
        if data["source"].get("gsc") or not any(c["id"]==site_id and c["owned"] for c in catalogs):
            raise HTTPException(404,"Choose a saved site report and a separate keyword catalog from this project.")
        site = json.loads(artifact_path(detail(site_id),"dataset.json").read_text("utf8"))
        meta = site["source"]
        gsc = gsc_reports(site_history,project).get(meta["gsc"])
        if (meta.get("supplement") or not gsc or not gsc["native"] or gsc["status"]!="succeeded"
                or gsc.get("property")!=meta["property"]
                or mapping(site_history.targets(project),meta["property"],site_history.google_connection(project,"gsc"))!="Matches project website"):
            raise HTTPException(409,"This site report no longer matches the project. Remove the site comparison.")
        data = attach(data,site,chosen)
        criteria["site"] = site_id
    elif data["source"].get("gsc"):
        add_gaps(data)
    if site_history is not None and not bulk:
        from seo_analysis.research.keyword_signals import fill_measurements
        origin = data["source"]
        scope = (origin.get("locale") or "").lower().replace("_","-")
        if origin.get("gsc") and not origin.get("overlay"):
            prefs = site_history.search_defaults(project)
            scope = (prefs.get("language","")+"-"+prefs.get("market","")).lower()
        candidates = [c for c in catalogs if c["id"]!=chosen and c["imported"] and c["date"]
                      and "-" in scope and c["market"] and (c["locale"] or "").lower().replace("_","-")==scope
                      and (c["device"] or "").lower()==(origin.get("device") or "").lower()]
        context["metric_references"] = candidates
        selected = args.get("measure","")
        if selected:
            if not any(c["id"]==selected for c in candidates):
                raise HTTPException(400,"Select a dated export for this project, language, market and device.")
            reference = json.loads(artifact_path(detail(selected),"dataset.json").read_text("utf8"))
            data = fill_measurements(data,reference,selected)
            criteria["measure"] = selected
            if args.get("peek"):
                context["measured_data"] = data
    source = data.get("source") or {}
    terms = ()
    if bulk:
        batches = {run["id"]:run["started"] for run in runs if run["tool"]==BATCH_TOOL and run["status"]=="succeeded"}
        batch = criteria["batch"] = args.get("batch","")
        compare = criteria["compare"] = args.get("compare","")
        if batch:
            if batch not in batches:
                raise HTTPException(404,"Unknown saved keyword batch.")
            if criteria["terms"].strip():
                raise HTTPException(400,"Choose a saved batch or paste terms, not both.")
            terms = json.loads(artifact_path(detail(batch),"terms.json").read_text("utf8"))["terms"]
        elif criteria["terms"].strip():
            terms = batch_terms(criteria["terms"],250)
        context.update(batches=batches,requested_count=len(terms))
        if terms and (args.get("volume_history") or args.get("volume_csv")):
            criteria["volume_history"]="1"
            complete = {run["id"] for run in runs if run["status"]=="succeeded"}
            series = {}
            if chosen in complete:
                series = volume_history(source,(
                    (item["id"],data if item["id"]==chosen else
                     json.loads(artifact_path(detail(item["id"]),"dataset.json").read_text("utf8")))
                    for item in catalogs if item["id"] in complete and item["label"]==source.get("provider")),terms)
            context.update(volume_series=series)
        if compare:
            if compare==chosen or not any(c["id"]==compare for c in catalogs):
                raise HTTPException(400,"Choose a different project catalog to compare.")
            if terms:
                other = json.loads(artifact_path(detail(compare),"dataset.json").read_text("utf8"))
                comparison = list(comparison_rows(data,other,terms))
                context.update(other_source=other.get("source") or {},comparison=comparison,
                               comparison_counts=Counter(r[1] for r in comparison))
    rows = catalog_rows(data, criteria["seed"], mode, criteria["include"], criteria["exclude"], bulk=terms)
    locale = (source.get("locale") or "").replace("_", "-")
    country = catalog_market(dict(locale=locale))
    language = locale.split("-")[0].lower() if "-" in locale or locale.islower() else ""
    actual = {keyword_key(r["term"]) for r in rows}
    mismatch = bool((criteria["device"] and criteria["device"] != (source.get("device") or "").lower()) or
                    (criteria["region"] and country != criteria["region"]) or
                    (criteria["language"] and language != criteria["language"]))
    if mismatch:
        rows = []
    if source.get("gsc") and not bulk:
        group = criteria["evidence"] = args.get("evidence","")
        if group not in ("","GSC","Catalog","Both","Declining","Variants"):
            raise HTTPException(400,"Unknown evidence filter.")
        if group=="Declining":
            rows = [r for r in rows if (r["site_change"] or 0)<0]
        elif group=="Variants":
            rows = [r for r in rows if (r["variants"] or 0)>1]
        elif group:
            rows = [r for r in rows if r["origin"].split(" · ")[0]==group]
    if criteria["questions"] and not bulk:
        rows = [r for r in rows if r.get("is_question") or matches(r["term"], "", "questions")]
    context.update(scope_mismatch=mismatch, catalog_country=country, catalog_language=language)
    if bulk and not terms:
        rows = []
    if not bulk and site_history is not None:
        for row in rows:
            signal = describe(row)
            row["intent_clue"] = signal["clue"]
            if signal["source"]=="Wording":
                row["intent"] = signal["label"]+" (inferred)"
    if not bulk:
        selected_intent = criteria["intent"]
        context["intents"] = sorted({str(r.get("intent") or "") for r in data["rows"] if r.get("intent")}
                                    | {r["intent"] for r in rows if r.get("intent")}
                                    | ({selected_intent} if selected_intent else set()), key=str.casefold)
        if selected_intent:
            rows = [r for r in rows if str(r["intent"]).casefold() == selected_intent.casefold()]
    for key,(lower,upper) in filters.items():
        if lower is not None or upper is not None:
            rows = [r for r in rows if r[key] is not None and (lower is None or lower <= r[key])
                    and (upper is None or r[key] <= upper)]
    summaries = []
    if not bulk:
        criteria["group_order"] = args.get("group_order","count")
        summaries = group_overview(rows, criteria["group_order"])
        context["group_summary"] = summaries
        context["group_total"] = len(summaries)
    children = defaultdict(Counter)
    if not bulk:
        excluded = set(keyword_key(criteria["seed"]).split())
        for row in rows:
            group = row["topic"]
            child = next((w for w in keyword_key(row["term"]).split() if w != group and w not in excluded), "")
            row["child"] = child
            if child:
                children[group][child] += 1
        context["children"] = {group: counter.most_common(10) for group, counter in children.items()}
        criteria["subtopic"] = args.get("subtopic","")[:512]
    if criteria["topic"] and not bulk:
        rows = [row for row in rows if row["topic"] == criteria["topic"]]
        if criteria.get("subtopic"):
            rows = [r for r in rows if r["child"] == criteria["subtopic"]]
    groups = defaultdict(list)
    for row in rows:
        groups[keyword_key(row["term"])].append(row["volume"])
    values = [v[0] for v in groups.values() if len(v)==1 and v[0] is not None]
    context.update(distinct=len(groups), measured=len(values), volume_total=sum(values) if values else None)
    present = {keyword_key(row["term"]) for row in rows} if terms else set()
    if bulk:
        hits = {}
        for row in rows:
            hits.setdefault(keyword_key(row["term"]), []).append(row)
        review = []
        for term in dict.fromkeys(terms):
            key = keyword_key(term)
            found = hits.get(key, [])
            status = ("Scope mismatch" if mismatch else "Matched" if found else
                      "Filtered" if key in actual else "Missing")
            review.append((term, status, found))
        context.update(review=review, outcomes=Counter(r[1] for r in review),
                       repeated=len(terms)-len(review))
    context.update(keyword_rows=rows, topics=[(g["name"],g["count"]) for g in summaries[:30]],
                   available=len(data["rows"]), catalog_source=source,
                   bulk_missing=[term for term in dict.fromkeys(terms)
                                 if keyword_key(term) not in present])
    return context


def list_context(store, project, requested):
    lists = store.lists(project, summaries=True)
    selected = next((row for row in lists if row["name"] == requested), None)
    if requested and selected is None:
        raise HTTPException(404, "Unknown keyword list in this project.")
    if selected is None and lists:
        selected = lists[0]
    return {"keyword_lists": lists, "keyword_list": selected,
            "members": store.members(project, selected["name"]) if selected else [],
            "all_campaigns": store.campaigns(project)}


def tracker_context(request, store, project, bundles):
    args = request.query_params
    campaigns = store.campaigns(project)
    name = args.get("campaign", "")
    campaign = next((row for row in campaigns if row["name"] == name), None)
    if name and not campaign:
        raise HTTPException(404, "Unknown tracking campaign in this project.")
    if campaign is None and campaigns:
        campaign = campaigns[0]
    result = {"all_campaigns": campaigns, "campaign": campaign}
    if campaign:
        try:
            through = date.fromisoformat(args["through"]) if args.get("through") else datetime.now(timezone.utc).date()
        except ValueError:
            raise HTTPException(400, "Enter an ISO date for the tracking window.") from None
        rival = args.get("competitor", "").strip()
        if rival:
            try:
                host = HttpOrigin.from_url("https://" + rival).host
                if any(c in rival for c in "/?#@:"):
                    raise ValueError
            except ValueError:
                raise HTTPException(400, "Enter a competitor hostname.") from None
            bundles = list(bundles)
        span = args.get("span","7")
        if span not in {"7","14","28","90"}:
            raise HTTPException(400,"Choose 7, 14, 28 or 90 days.")
        result.update(span=int(span))
        members = store.tracked(project, campaign["name"])
        ranks = campaign_report(campaign, members, bundles, through, span=int(span))
        result.update(through=through, rank_report=ranks, competitor=rival)
        if rival:
            other = campaign_report(campaign | {"host": host}, members, bundles, through, span=int(span))
            for row, comparison in zip(ranks["rows"], other["rows"]):
                for cell, target in zip(row["cells"], comparison["cells"]):
                    cell["rival"] = target
        trend = []
        for index, day in enumerate(ranks["days"]):
            cells = [row["cells"][index] for row in ranks["rows"]]
            checked = [c for c in cells if c["status"] in ("Ranked", "Outside depth")]
            trend.append((day, len(checked), sum(c["status"]=="Ranked" for c in checked)))
        result["trend"] = trend
        tags = {}
        for collection in store.lists(project):
            if collection["market"] == campaign["market"]:
                for item in store.members(project, collection["name"]):
                    tags.setdefault(item["term"], set()).update(t.strip() for t in item["tags"].split(",") if t.strip())
        queue, alerts, pages, tagged = [], [], {}, {}
        if ranks["days"]:
            for row in ranks["rows"]:
                cell = row["cells"][-1]
                if cell["status"] == "Inactive":
                    continue
                row["now"] = cell
                if cell["status"] not in ("Ranked", "Outside depth") or cell.get("retry"):
                    reason = ("Later attempt" if cell.get("retry") else
                              "Stale" if cell["status"] == "Missing" and row["last"] else cell["status"])
                    queue.append(dict(row, reason=reason))
                if cell["status"] == "Ranked":
                    for rank, url in cell["urls"]:
                        pages.setdefault(url, []).append((row, rank))
                    if cell.get("delta", 0) < 0 or len({url for _,url in cell["urls"]}) > 1:
                        alerts.append(row)
                for tag in sorted(tags.get(row["term"]) or {"Untagged"}):
                    tagged.setdefault(tag, []).append(row)
        result.update(queue=queue, alerts=alerts, ranked_pages=pages, tagged=tagged)
    return result


def register_keyword_actions(app, history, form, verify_token, detail, artifact_path, load_bundle, report_url):
    store = KeywordStore(history)

    @app.post("/seo/keyword-batch")
    async def save_batch(request: Request):
        from seo_analysis.ui.seo_reports import publish
        fields = await form(request,max_bytes=4_000_000)
        project = fields.get("project","")
        report = fields.get("report","")
        chosen = fields.get("catalog","")
        if report not in DISCOVERY | {"keyword-overview"} or project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404)
        if not any(c["id"]==chosen for c in keyword_catalogs(history.list_runs(project,archived=False),detail,artifact_path)):
            raise HTTPException(404,"Unknown catalog.")
        terms = batch_terms(fields.get("phrases",""),1000)
        identity = sha256(json.dumps([BATCH_TOOL,project,terms]).encode()).hexdigest()
        rid = await run_in_threadpool(publish,history,project,identity,BATCH_TOOL,"terms.json",
                                      dict(terms=terms),{},dict(terms=len(terms)))
        return RedirectResponse(report_url(report,project=project,catalog=chosen,tab="bulk",batch=rid),303)

    @app.post("/seo/keywords/{action}")
    async def keyword_action(action: str, request: Request):
        fields = await form(request, repeated=("term", "row"), max_bytes=131_072)
        project = fields.get("project", "")
        name = fields.get("list", "")
        terms = fields.get("term", [])
        rows = fields.get("row", [])
        if len(terms) > 250 or len(rows) > 250:
            raise HTTPException(400, "Select at most 250 items.")
        destination = "saved-keywords"
        target = {}
        notice = ""
        try:
            history.selection(project, None)
            if action == "create-list":
                name = fields.get("name", "").strip()
                raw = fields.get("initial", "")
                submitted = csv_terms(raw) if raw.strip() else []
                count = store.create_list(project, name, fields.get("market", ""), submitted)
                if submitted:
                    notice = f"{count} added. {len(submitted)-count} duplicate rows skipped."
            elif action == "add":
                submitted = csv_terms(fields.get("keywords", ""))
                count = store.add(project, name, submitted)
                notice = f"{count} added · {len(submitted)-count} already present."
            elif action == "save-gap":
                bundle_id = fields.get("dataset", "")
                from seo_analysis.research.competitive import index
                groups, _ = index(load_bundle(project,bundle_id))
                captures = [c for days in groups.values() for queries in days.values()
                            for c in queries.values() if c.id in set(rows)]
                if not rows or len(captures)!=len(rows) or len({c.effective_market for c in captures})!=1:
                    raise ValueError("Choose measured queries from one market.")
                count = store.add(project,name,[(c.query,"") for c in captures],source_run=bundle_id,
                                  source_refs={c.query:c.id for c in captures},location=captures[0].effective_market)
                notice = f"{count} keywords added."
            elif action == "save-observation":
                bundle_id = fields.get("dataset", "")
                bundle = load_bundle(project, bundle_id)
                capture_id = fields.get("capture", "")
                capture = next((c for c in bundle.captures if c.id == capture_id), None)
                if capture is None:
                    raise ValueError("Unknown observation.")
                location = capture.effective_market or capture.requested_market
                count = store.add(project, name, [(capture.query, "")], source_run=bundle_id,
                                  source_refs={capture.query: capture_id}, location=location)
                notice = "Keyword saved." if count else "Keyword already present."
            elif action == "save-catalog":
                if not rows:
                    raise ValueError("Select keyword rows.")
                catalog = fields.get("catalog", "")
                runs = history.list_runs(project=project, archived=False)
                if not any(item["id"] == catalog for item in keyword_catalogs(runs, detail, artifact_path)):
                    raise HTTPException(404, "Keyword source unavailable for this project.")
                source_data = json.loads(artifact_path(detail(catalog), "dataset.json").read_text(encoding="utf-8"))
                submitted = [(item["query"], str(item["row"])) for item in source_data["rows"]
                             if item.get("query") and str(item["row"]) in rows]
                if not submitted:
                    raise ValueError("No matching keyword source rows.")
                fresh = fields.get("new_list", "").strip()
                if set(rows) != {ref for _, ref in submitted}:
                    raise ValueError("Selection changed. Choose rows from the current catalog.")
                existing = set() if fresh else {keyword_key(m["term"]) for m in store.members(project, name)}
                unique = {}
                for term, ref in submitted:
                    if keyword_key(term) not in existing:
                        unique[term] = ref
                        existing.add(keyword_key(term))
                location = catalog_market(source_data["source"])
                entries = [(term, "") for term in unique]
                if fresh:
                    name = fresh
                    count = store.create_list(project, name, location or fields.get("list_market",""), entries,
                                              source_run=catalog, source_refs=unique)
                else:
                    count = store.add(project, name, entries, source_run=catalog,
                                      source_refs=unique, location=location)
                notice = f"{count} added · {len(submitted)-count} already present."
            elif action in {"copy", "move", "remove"}:
                if not terms:
                    raise ValueError("Select one or more keywords.")
                changed = store.transfer(project, name, fields.get("destination", ""), terms, action)
                if action in ("copy","move"):
                    notice = f"{changed} transferred. {len(set(terms))-changed} skipped. Existing entries keep their tags and evidence."
            elif action == "create-campaign":
                store.create_campaign(project, fields)
                destination = "position-tracking"
                target = {"campaign": fields["name"].strip()}
            elif action == "track":
                if not terms:
                    raise ValueError("Select one or more keywords.")
                campaign = fields.get("campaign", "")
                active = fields.get("active", "")
                store.track(project, name, campaign, terms, active)
                destination = "position-tracking"
                target = {"campaign": campaign}
            else:
                raise HTTPException(404)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        if destination == "saved-keywords":
            target["list"] = name
        return RedirectResponse(report_url(destination, project=project, notice=notice, **target), 303)

    @app.post("/seo/keyword-list/import")
    async def import_keywords(request: Request):
        async with export_form(request) as fields:
            verify_token(fields.get("token"))
            upload = fields.get("file")
            project, name = fields.get("project"), fields.get("list")
            if (not isinstance(upload, UploadFile) or not isinstance(project, str) or not isinstance(name, str)
                    or Path(upload.filename or "").suffix.lower() not in {".txt", ".csv"}):
                raise HTTPException(400, "Select a UTF-8 TXT or CSV keyword file.")
            raw = await upload.read(200_001)
            if len(raw) > 200_000:
                raise HTTPException(413, "Keyword list file exceeds 200 KB.")
            try:
                value = raw.decode("utf-8-sig")
                submitted = csv_terms(value, header=Path(upload.filename or "").suffix.lower() == ".csv")
                count = await run_in_threadpool(store.add, project, name, submitted)
            except (ValueError, UnicodeError) as exc:
                raise HTTPException(400, str(exc)) from exc
        return RedirectResponse(report_url("saved-keywords", project=project, list=name,
                                           notice=f"{count} added · {len(submitted)-count} already present."), 303)


def catalog_market(source):
    """Accept only an explicit country code or a single unambiguous language-country tag."""
    value = str(source.get("locale") or "")
    parts = value.split("-")
    if len(parts) == 2 and len(parts[0]) in (2, 3):
        value = parts[1]
    # A lowercase bare language like fa is not a market code.
    elif len(parts) != 1 or not value.isupper():
        return None
    try:
        return market(value)
    except ValueError:
        return None
