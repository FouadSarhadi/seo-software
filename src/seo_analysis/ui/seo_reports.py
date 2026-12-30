"""Shared SEO report navigation, import and filtered read models."""
from collections import Counter
import csv
from dataclasses import asdict
from hashlib import sha256
from io import StringIO
import json
from typing import Literal
from urllib.parse import urlencode

from seo_analysis.ui.report_context import sort_keywords, ReportContext, ordered_columns, selected_rows
from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.app.runner import ToolResult, timestamp
from seo_analysis.core.artifacts import write_json
from seo_analysis.core.tools import AUDIT
from seo_analysis.reporting.report import csv_safe
from seo_analysis.research.regional import history_options
from seo_analysis.research.owned_keywords import COLUMNS as SITE_COLUMNS
from seo_analysis.ui.regional import for_seed
from seo_analysis.research.observation_bundle import BUNDLE_FILE, BUNDLE_TOOL, ObservationBundle
from seo_analysis.ui.editorial import CONTENT, register_content
from seo_analysis.ui.panels import PANELS, register_panels
from seo_analysis.ui.links import REPORTS as LINK_REPORTS
from seo_analysis.ui.competitive import REPORTS, competitive
from seo_analysis.ui.audit_workspace import audit_page_url, audit_workspace
from seo_analysis.research.search_comparison import compare_samples, feature_history, matches_discovery, keyword_ideas
from seo_analysis.storage.keyword_store import KeywordStore, keyword_key
from seo_analysis.ui.keyword_routes import (
    DISCOVERY, keyword_catalogs, catalog_market, discovery_context, list_context, register_keyword_actions, table_export, tracker_context,
)
from seo_analysis.ui.uploads import export_form

MENU = (
    ("Workspace", ("Projects", "Dashboard")),
    ("Site performance", ("Site Audit", "Position Tracking")),
    ("Competitive analysis", ("Domain Overview", "Organic Rankings", "Organic Rankings 2.0",
                              "Top Pages", "Compare Domains", "Keyword Gap", "Backlink Gap")),
    ("Keyword research", ("Keyword Overview", "Keyword Magic Tool", "Keyword Magic Tool 2.0",
                          "Keyword Strategy Builder", "Saved Keywords")),
    ("Content ideas", ("SEO Writing Assistant", "Topic Research", "SEO Content Template")),
    ("Off-page optimization", ("Sources Overview", "Backlinks", "Referring Domains", "Backlink Audit")),
    ("Extras", ("Sensor", "SEOquake", "Semrush Rank")),
    ("Other", ("On Page SEO Checker", "Organic Traffic Insights", "Link Building")),
)
NAV = tuple((section, tuple((label.lower().replace(" ", "-").replace(".", "-"), label)
                           for label in labels)) for section, labels in MENU)
LABELS = dict(item for _, items in NAV for item in items)
EXISTING = {"projects": "/projects", "organic-traffic-insights": "/tools/search-traffic",
            "seo-content-template": "/brief", "topic-research": "/tools/research"}
SERP_REPORTS = {"keyword-overview", "position-tracking"}
PAGE_SIZE = 25


def save_bundle(history, project, bundle):
    identity = json.dumps([project, bundle.collector, bundle.source_run_id], ensure_ascii=False)
    return publish(history, project, identity, BUNDLE_TOOL, BUNDLE_FILE, bundle.model_dump(mode="json"),
                   {"collector": bundle.collector, "target": bundle.target}, {"captures": len(bundle.captures)})


def publish(history, project, identity, tool, filename, data, parameters, counts):
    run_id = sha256(identity.encode()).hexdigest()[:32]
    root = history.workspace.runs_dir
    directory = root / run_id
    artifact = directory / filename
    with history.run_storage_lock():
        history.check_reset_complete()
        history.selection(project, None)
        if root.is_symlink() or root.is_junction() or directory.is_symlink() or directory.is_junction():
            raise ValueError("The bundle storage folder cannot be a link.")
        directory.mkdir(parents=True, exist_ok=True)
        manifest = directory / "run.json"
        if manifest.is_symlink() or artifact.is_symlink():
            raise ValueError("Saved import files cannot be links.")
        if manifest.is_file():
            previous = json.loads(manifest.read_text(encoding="utf-8"))
            if (previous.get("tool_id") != tool or previous.get("project") != project
                    or previous.get("parameters", {}).get("identity") != identity):
                raise ValueError("Import identity conflicts with a saved run.")
        if artifact.is_file() and json.loads(artifact.read_text(encoding="utf-8")) != data:
            raise ValueError("This source run was already imported with different content.")
        if not artifact.is_file():
            write_json(artifact, data)
        if not manifest.is_file():
            if filename=="performance.json":
                parameters = dict(parameters,snapshot_sha256=sha256(artifact.read_bytes()).hexdigest())
            outcome = ToolResult(run_id, tool, str(directory),
                                 {"identity": identity, **parameters},
                                 project, None, finished_at=timestamp(), status="succeeded",
                                 counts=counts, artifacts=[filename])
            write_json(manifest, asdict(outcome))
        history.index(directory)
    return run_id


def report_url(report, **params):
    values = {key: value for key, value in params.items() if value not in (None, "")}
    return "/seo/" + report + ("?" + urlencode(values, doseq=True) if values else "")


def read_results(bundle, capture_id, kind, needle, sort, page, evidence_id):
    capture = next((c for c in bundle.captures if c.id == capture_id), None)
    if capture is None:
        raise HTTPException(404, "Unknown observation.")
    rows = [row for row in capture.results if (kind == "all" or row.kind == kind)
            and any(needle.casefold() in value.casefold() for value in (row.url, row.title))]
    if sort == "url":
        rows.sort(key=lambda row: (row.url.casefold(), row.rank, row.id))
    else:
        rows.sort(key=lambda row: (row.rank, row.kind, row.id), reverse=sort == "rank-desc")
    evidence = next((row for row in rows if row.id == evidence_id), None)
    if evidence_id and evidence is None:
        raise HTTPException(404, "This result is outside the selected view.")
    pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
    return capture, rows, min(max(1, page), pages), pages, evidence


def export_results(bundle, capture, rows):
    out = StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(("Result ID", "Type", "Rank", "URL", "Title", "Query", "Engine", "Language", "Device",
                     "Requested market", "Effective market", "Observed at", "State", "Depth", "Collector",
                     "Source run", "Capture ID", "Evidence"))
    for row in rows:
        writer.writerow(csv_safe(value) for value in
                        (row.id, row.kind, row.rank, row.url, row.title, capture.query, capture.engine,
                         capture.language, capture.device, capture.requested_market, capture.effective_market,
                         capture.observed_at.isoformat(), capture.status, capture.depth, bundle.collector,
                         bundle.source_run_id, capture.id, row.evidence))
    return Response("\ufeff" + out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="seo-results.csv"'})


def register_reports(app, history, render, verify_token, detail, artifact_path, gsc_summary, ga4_summary,
                     finding_labels, form, *, dashboard=None, insights=None, audits_view=None, links_view=None):
    store = KeywordStore(history)

    def load_bundle(project, run_id):
        data = detail(run_id)
        manifest = data["manifest"]
        if manifest.get("project") != project or manifest.get("tool_id") != BUNDLE_TOOL:
            raise HTTPException(404, "Dataset unavailable for this project.")
        try:
            return ObservationBundle.model_validate_json(artifact_path(data, BUNDLE_FILE).read_bytes())
        except ValidationError:
            raise HTTPException(409, "The saved observation bundle is invalid.") from None

    if audits_view:
        panels_view = register_panels(app,history,detail,artifact_path,load_bundle,form,verify_token,report_url,publish,render)
        content_view = register_content(app,history,detail,artifact_path,load_bundle,form,report_url,render)
    register_keyword_actions(app, history, form, verify_token, detail, artifact_path, load_bundle, report_url)

    # Insights uses click ordering and arbitrary query text, independent of SERP sort modes.
    if insights:
        @app.get("/seo/organic-traffic-insights")
        def owned_traffic(request: Request, project: str = ""):
            if project and project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404, "Unknown project.")
            return insights(request, project)

    @app.get("/seo")
    @app.get("/seo/{report}")
    def seo_report(request: Request, report: str = "dashboard", project: str = "", dataset: str = "", capture: str = "",
                   kind: Literal["all", "organic", "feature", "paid"] = "all", q: str = "",
                   sort: Literal["rank", "rank-desc", "url"] = "rank", page: int = 1, evidence: str = "",
                   tab: Literal["results", "coverage", "themes", "progress", "bulk"] = "results", download: bool = False,
                   audit: str = "", rule: str = "", source: str = "", landing_page: str = ""):
        if report not in LABELS:
            raise HTTPException(404, "Unknown SEO report.")
        projects = history.projects()
        selected = next((p for p in projects if p["name"] == project), None)
        if project and selected is None:
            raise HTTPException(404, "Unknown project.")
        if audits_view and report == "site-audit":
            return audits_view(request, project)
        if dashboard and report == "dashboard":
            return dashboard(request, project)
        if not project and projects and not (dashboard and report == "projects"):
            selected = projects[0]
            project = selected["name"]
        runs = history.list_runs(project=project, archived=False) if project else []
        datasets = [r for r in runs if r["tool"] == BUNDLE_TOOL and r["status"] == "succeeded"]
        audits = [r for r in runs if r["tool"] == AUDIT.id]
        existing = EXISTING.get(report)
        if existing:
            existing += "?" + urlencode({"project": project}) if project else ""
        visible_audits = audits[:10]
        context = dict(selected=selected, report=report, title=LABELS[report], seo_nav=NAV,
                       seo_url=report_url, audits=visible_audits, datasets=datasets, existing=existing,
                       project=project, report_tab=tab, is_serp=report in SERP_REPORTS)
        if report == "projects":
            context["project_order"] = request.query_params.get("order", "name")
            context.update(pending=request.query_params.get("pending","")[:512],
                           pending_kind=request.query_params.get("pending_kind","auto"),
                           invalid_search=request.query_params.get("invalid_search"))
        if audits_view and report in PANELS:
            return panels_view(request,context)
        if audits_view and report in CONTENT:
            return content_view(request,context,runs)
        if links_view and report in LINK_REPORTS:
            return links_view(request, context, render)
        if audits_view and report in REPORTS:
            context.update(saved_views=app.state.exports.views(project,report),folder=str(app.state.exports.root))
            return competitive(request.query_params,context,render,history,load_bundle,detail,artifact_path,runs,report_url)
        if (report in DISCOVERY or report == "keyword-overview" and tab == "bulk"):
            catalog = discovery_context(request, project, runs, detail, artifact_path, bulk=tab == "bulk",
                                        site_history=history if audits_view and report=="keyword-magic-tool" else None)
            if request.query_params.get("export_groups") and catalog.get("group_summary"):
                return table_export("keyword-groups",["Topic","Distinct terms","Measured","Reported volume","Catalog"],
                    ([g["name"],g["count"],g["measured"],g["volume"],catalog["catalog"]] for g in catalog["group_summary"]))
            if request.query_params.get("volume_csv"):
                if not catalog.get("volume_series"):
                    raise HTTPException(400,"Choose a successful, dated keyword source with a provider and locale.")
                meta = catalog["catalog_source"]
                return table_export("keyword-volume-history",
                    ["Requested","Provider","Locale","Observed","State","Reported volume","Change","Catalog",
                     "Source row","Recorded keyword","Raw volume"],
                    ([term,meta["provider"],meta["locale"],point["day"],point["status"],point["volume"],
                      point["delta"],rid,row.get("row"),row.get("term"),row.get("volume")]
                     for term,series in catalog["volume_series"].items() for point in series
                     for rid,found in point["files"] for row in found or [{}]))
            if request.query_params.get("export_compare") and catalog.get("comparison"):
                sources = [(catalog["catalog"],catalog["catalog_source"]),
                           (catalog["criteria"]["compare"],catalog["other_source"])]
                return table_export("catalog-comparison",
                    ["Requested","Comparison","Catalog","Provider","Locale","Observed","Source row","Keyword",
                     "Reported volume","Intent","Provider KD","CPC (USD)"],
                    ([term,status,rid,meta.get("provider"),meta.get("locale"),meta.get("observed"),row.get("row"),
                      row.get("term"),row.get("volume"),row.get("intent"),row.get("difficulty"),row.get("cpc_usd")]
                     for term,status,left,right in catalog["comparison"]
                     for (rid,meta),hits in zip(sources,(left,right)) for row in hits or [{}]))
            if request.query_params.get("reconcile") and catalog.get("review"):
                meta = catalog["catalog_source"]
                return table_export("bulk-reconciliation",
                    ["Requested","Status","Matched spelling","Reported volume","Intent","Provider KD","CPC (USD)","Source row","Provider","Locale","Observed","Catalog"],
                    ([term,status,row.get("term"),row.get("volume"),row.get("intent"),row.get("difficulty"),row.get("cpc_usd"),row.get("row"),meta.get("provider"),
                      meta.get("locale"),meta.get("observed"),catalog["catalog"]]
                     for term,status,found in catalog["review"] for row in found or [{}]))
            rows = catalog["keyword_rows"]
            args = request.query_params
            owned = catalog.get("catalog_source",{}).get("gsc")
            ordering = args.get("ordering","site_clicks" if owned and not catalog["catalog_source"].get("overlay") else "volume")
            if not owned and ordering in SITE_COLUMNS:
                ordering = "volume"
            direction = args.get("direction","desc")
            sort_keywords(rows,ordering,direction)
            options = {"volume":"Reported volume", "topic":"Topic", "row":"Source row"}
            mapping = catalog.get("catalog_source", {}).get("mapping", {})
            for key, label in (("intent","Intent"), ("difficulty","Provider KD"), ("cpc_usd","CPC (USD)")):
                if key in mapping:
                    options[key] = label
            if owned:
                options = {**SITE_COLUMNS,**options}
            primary_magic = audits_view and report=="keyword-magic-tool" and not catalog["bulk"]
            if primary_magic:
                options = {"intent":"Intent","volume":"Reported volume","difficulty":"Provider KD",
                           "cpc_usd":"CPC (USD)","topic":"Topic","row":"Source row"}
                if owned:
                    options.update(SITE_COLUMNS)
            columns = ordered_columns(args,options)
            if primary_magic and not args.getlist("col") and not args.get("export"):
                columns = columns[:4]
            if args.get("export") and audits_view:
                if not catalog["catalog"] or args.get("catalog") != catalog["catalog"]:
                    raise HTTPException(400,"Pin a catalog before exporting.")
                if args.get("subset") == "selected":
                    rows = selected_rows(rows,"row",args.getlist("pick"))
                provenance = catalog["catalog_source"]
                extra_fields = []
                extra_values = []
                if owned:
                    extra_fields = ["Search Console snapshot","Period start","Period end","Compared catalog","Catalog date",
                                    "Catalog locale","Catalog device","Catalog rows"]
                    ext = provenance["external"]
                    extra_values = [owned,provenance.get("site_start") or provenance.get("period_start"),provenance.get("site_end") or provenance["observed"],provenance["supplement"],
                                    ext["observed"],ext["locale"],ext["device"]]
                ideas = provenance.get("idea_sources")
                if ideas:
                    extra_fields.extend(["Suggestion sources","Surfaces","Measurement provider","Measurement date"])
                joined = provenance.get("measurements")
                if joined:
                    extra_fields.extend(["Additional provider","Additional date","Additional catalog",
                                         "Additional row","Fields supplied"])
                if primary_magic:
                    extra_fields.extend(["Intent clue","Trend signal"])
                return table_export("keyword-results",
                    ["Keyword", *[options[k] for k in columns], "Source run", "Provider", "Locale", "Observed", *extra_fields],
                    ([r["term"], *[r[k] for k in columns], catalog["catalog"],provenance.get("provider"),
                      provenance.get("locale"),provenance.get("observed"), *extra_values,
                      *([",".join(map(str,r["catalog_rows"]))] if owned else []),
                      *([" | ".join(r["sources"])," | ".join(r["surfaces"]),r["measured_provider"],r["measured_date"]] if ideas else []),
                      *([joined["provider"],joined["observed"],joined["id"],r["filled_row"],
                         " | ".join(r["filled_fields"])] if joined else []),
                      *([r.get("intent_clue",""),r["trend_signal"]] if primary_magic else [])] for r in rows),args["export"])
            if download:
                provenance = catalog.get("catalog_source", {})
                return table_export("keyword-results",
                                    ("Keyword", "Reported volume", "Topic", "Source row", "Source run",
                                     "Provider", "Locale", "Observed"),
                                    ((r["term"], r["volume"], r["topic"], r["row"], catalog["catalog"],
                                      provenance.get("provider"), provenance.get("locale"), provenance.get("observed"))
                                     for r in rows))
            pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
            current = min(max(page, 1), pages)
            params = catalog["criteria"] | {"project": project, "catalog": catalog["catalog"], "tab": tab,
                                            "mode": catalog["mode"], "page": current}
            if audits_view and catalog["catalog"]:
                origin = catalog["catalog_source"]
                params.update(ordering=ordering,direction=direction,col=columns)
                catalog.update(scope=ReportContext(report+"-"+str(tab),project,catalog["catalog"],
                    target=origin.get("provider"), effective_market=origin.get("locale"),
                    period=origin.get("observed"),filters=json.dumps(catalog["criteria"],sort_keys=True)),
                    catalog_params=params, columns=columns, options=options,
                    ordering=ordering, direction=direction)
            for field, size in (("review",50),("group_summary",30)):
                if not audits_view or not catalog.get(field):
                    continue
                key = field+"_page"
                last = (len(catalog[field])+size-1)//size
                try:
                    pos = min(last,max(1,int(args.get(key,"1"))))
                except ValueError:
                    raise HTTPException(400,"Invalid results page.") from None
                params[key] = catalog[key] = pos
                catalog[field+"_pages"] = last
                chunk = slice((pos-1)*size,pos*size)
                catalog[field] = catalog[field][chunk]
                if field=="review":
                    catalog["comparison"] = catalog.get("comparison",[])[chunk]
                    catalog["bulk_missing"] = []
                else:
                    catalog["topics"] = [(g["name"],g["count"]) for g in catalog[field]]
            def catalog_href(**changes):
                return report_url(report, **(params | changes))
            catalog.update(keyword_rows=rows[(current-1)*PAGE_SIZE:current*PAGE_SIZE],
                           catalog_href=catalog_href, catalog_page=current, catalog_pages=pages,
                           match_count=len(rows), keyword_lists=store.lists(project))
            if audits_view and project:
                catalog["captures_for_magic"] = {
                    r["id"]:detail(r["id"])["manifest"]["parameters"] for r in runs
                    if r["tool"]=="studio.discovery" and r["status"]=="succeeded"}
                catalog["project_scope"] = history.search_defaults(project)
                if not catalog["bulk"]:
                    from seo_analysis.ui.dashboard import catalog as gsc_sources
                    from seo_analysis.research.owned import mapping as property_match
                    bound = history.google_connection(project,"gsc")
                    sites = history.targets(project)
                    catalog["owned_sources"] = {rid:item for rid,item in gsc_sources(history,project).items()
                        if item["native"] and item["status"]=="succeeded"
                        and property_match(sites,item["property"],bound)=="Matches project website"
                        and detail(rid)["manifest"].get("counts",{}).get("queries")}
                    catalog["originals"] = [c for c in keyword_catalogs(runs,detail,artifact_path) if not c["owned"]]
                criteria = catalog["criteria"]
                prefs = catalog["project_scope"]
                captures = catalog["captures_for_magic"]
                catalog["captures_for_magic"] = history_options(
                    captures,criteria["region"] or prefs.get("market",""),
                    criteria["language"] or prefs.get("language",""),criteria["device"])
                if criteria["seed"]:
                    catalog["captures_for_magic"] = for_seed(
                        catalog["captures_for_magic"], criteria["seed"], detail, artifact_path)
                provenance = catalog.get("catalog_source",{})
                if provenance.get("discovery_run") in captures:
                    catalog["origin_meta"] = captures[provenance["discovery_run"]]
                if provenance.get("discovery_run") in catalog["captures_for_magic"]:
                    catalog.update(origin_capture=provenance["discovery_run"],origin_phrase=provenance["discovery_seed"])
            if primary_magic and project:
                from seo_analysis.ui.magic_detail import average_kd, observations as magic_observations, overview
                from seo_analysis.ui.magic_sources import browser_evidence, edges, provider_choices, scope_for
                from fastapi.responses import JSONResponse
                catalog.update(magic_home=not any(k in args for k in ("catalog","seed","mode","topic","include","page","min_volume","max_volume")),
                               mean_kd=average_kd(rows),website=sites[0]["url"] if sites else "")
                preferred = next((c["id"] for c in catalog["catalogs"] if not c["owned"] and not c["ideas"]
                                  and c["market"]==prefs.get("market")
                                  and (not prefs.get("language") or
                                       (c.get("locale") or "").lower().replace("_","-").split("-")[0]==prefs["language"])),None)
                catalog.update(preferred=preferred,site_columns=list(SITE_COLUMNS),keyword_columns=["intent","volume","difficulty","cpc_usd"])
                source_meta = catalog.get("catalog_source",{})
                scope_hint = scope_for({} if catalog["magic_home"] else source_meta,prefs)
                catalog.update(magic_providers=provider_choices(),scope_hint=scope_hint)
                if catalog["catalog"]:
                    serp = magic_observations(project,{r["term"] for r in catalog["keyword_rows"]},catalog,datasets,load_bundle)
                    peek = args.get("peek","")
                    term = next((r["term"] for r in catalog["keyword_rows"] if str(r["row"])==peek),"")
                    google = browser_evidence(runs,detail,artifact_path,scope_hint,
                                              {term} if peek else {r["term"] for r in catalog["keyword_rows"]},
                                              history_for=term)
                    catalog.update(magic_serp=serp,browser_results=google)
                    if args.get("peek"):
                        def read_magic(rid):
                            if rid==catalog["catalog"] and "measured_data" in catalog:
                                return catalog["measured_data"]
                            return json.loads(artifact_path(detail(rid),"dataset.json").read_text("utf8"))
                        saved = edges(runs,detail,artifact_path,scope_hint,term,source_meta.get("device"))
                        return JSONResponse(overview(catalog,args["peek"],runs,read_magic,serp,
                                                     browser=google.get(term),saved=saved))
            context.update(catalog)
            context["is_serp"] = False
            return render("seo_report", **context)
        if report == "saved-keywords":
            lists = list_context(store, project, request.query_params.get("list", ""))
            if audits_view:
                lists["source_catalogs"] = {item["id"] for item in keyword_catalogs(runs,detail,artifact_path)}
            term = keyword_key(q[:256])
            rows = [r for r in lists["members"] if term in keyword_key(r["term"] + " " + r["tags"])]
            if download:
                return table_export("saved-keywords", ("Keyword", "Tags", "Market", "Source run", "Source row"),
                                    ((r["term"], r["tags"], lists["keyword_list"]["market"],
                                      r["source_run"], r["source_ref"]) for r in rows),
                                    request.query_params.get("format", "csv"))
            pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
            current = min(max(page, 1), pages)
            context.update(lists, is_saved_list=True, list_q=q[:256], list_page=current, list_pages=pages,
                           list_rows=rows[(current-1)*PAGE_SIZE:current*PAGE_SIZE],
                           notice=request.query_params.get("notice", "")[:150])
            return render("seo_report", **context)
        tracking_csv = request.query_params.get("campaign_export") == "1"
        if report == "position-tracking" and (not download or tracking_csv):
            tracker = tracker_context(request, store, project,
                                      ((item["id"], load_bundle(project, item["id"])) for item in datasets))
            if request.query_params.get("queue_export"):
                config = tracker.get("campaign")
                if not config:
                    raise HTTPException(404, "Choose a tracking campaign.")
                return table_export("collection-queue",
                    ["Keyword","Review date UTC","Reason","Engine","Market","Language","Device","Collector",
                     "Last complete","Last dataset","Last capture"],
                    ([r["term"],tracker["through"].isoformat(),r["reason"],config["engine"],config["market"],
                      config["language"],config["device"],config["collector"],*([r["last"][2],r["last"][0],r["last"][1]] if r["last"] else ["","",""])]
                     for r in tracker["queue"]))
            if tracking_csv:
                config = tracker.get("campaign")
                if not config:
                    raise HTTPException(404, "Choose a tracking campaign.")
                rank_report = tracker["rank_report"]
                return table_export("tracking-checks",
                                    ("Date UTC", "Keyword", "Host", "Engine", "Market", "Language", "Device",
                                     "Collector", "State", "Rank", "Change", "Depth", "Dataset", "Capture"),
                                    ((day.isoformat(), row["term"], config["host"], config["engine"], config["market"],
                                      config["language"], config["device"], config["collector"], point["status"],
                                      point["rank"], point.get("delta"), point.get("depth"), point.get("dataset"),
                                      point.get("capture"))
                                     for row in rank_report["rows"] for day, point in zip(rank_report["days"], row["cells"])
                                     if point["status"] != "Inactive"))
            context.update(tracker)
        if report == "keyword-overview":
            context["keyword_lists"] = store.lists(project)
        if report not in SERP_REPORTS:
            if download:
                raise HTTPException(404)
            if report in {"dashboard", "site-audit"}:
                audit_tab = tab if report == "site-audit" and tab in {"themes", "progress"} else "results"
                context.update(audit_workspace(audits, audit, audit_tab, rule, project, detail, artifact_path),
                               report_tab=audit_tab, audit_page_url=audit_page_url, finding_labels=finding_labels)
                if audit and not any(r["id"] == audit for r in visible_audits):
                    context["audits"] = [next(r for r in audits if r["id"] == audit), *visible_audits]
            if project and report in {"dashboard", "organic-traffic-insights"}:
                gsc = gsc_summary(project, source)
                ga4 = ga4_summary(project)
                if source and report == "organic-traffic-insights" and (not gsc or gsc["source"]["run_id"] != source):
                    raise HTTPException(404, "Search Console source unavailable for this project.")
                landing_queries = [row for row in gsc["source"]["rows"]
                                   if landing_page and row.get("url") == landing_page and row.get("query")] if gsc else []
                context.update(gsc=gsc, ga4=ga4, landing_page=landing_page, landing_queries=landing_queries[:100],
                               landing_count=len(landing_queries))
            return render("seo_report", **context)
        if tab not in {"results", "coverage"}:
            raise HTTPException(404, "Unknown observation report tab.")
        if dataset and not any(r["id"] == dataset for r in datasets):
            raise HTTPException(404, "Dataset unavailable for this project.")
        if audits_view and report == "keyword-overview":
            term = request.query_params.get("term","").strip()
            location = request.query_params.get("market","").upper()
            language = request.query_params.get("language","").lower()
            context.update(lookup=term, location=location, language=language)
            if term:
                observations = [(r["id"], c) for r in datasets for c in load_bundle(project,r["id"]).captures
                                if c.query == term and (not language or (c.language or "").lower()==language) and (not location or location == c.requested_market)]
                observations.sort(key=lambda pair: pair[1].observed_at, reverse=True)
                context.update(observations=observations)
                if not observations:
                    context.update(datasets=[])
                    return render("seo_report", **context)
                if not dataset:
                    dataset, current = observations[0]
                    capture = current.id
                elif not any(run == dataset and c.id == capture for run,c in observations):
                    raise HTTPException(404,"Unknown scoped observation.")
        if not datasets:
            if download or capture or evidence:
                raise HTTPException(404)
            return render("seo_report", **context)
        dataset = dataset or datasets[0]["id"]
        bundle = load_bundle(project, dataset)
        capture = capture or bundle.captures[0].id
        q = q.strip()[:256]
        observation, rows, page, pages, item = read_results(bundle, capture, kind, q, sort, page, evidence)
        if download:
            if observation.status in {"failed", "unsupported"}:
                raise HTTPException(404, "No measured results to export.")
            return export_results(bundle, observation, rows)
        state = dict(project=project, dataset=dataset, capture=capture, kind=kind, q=q, sort=sort,
                     page=page, tab=tab, campaign=request.query_params.get("campaign"), through=request.query_params.get("through"),
                     span=request.query_params.get("span"))
        for key in ("competitor","term","market","language"):
            if request.query_params.get(key):
                state[key] = request.query_params[key]
        if audits_view and report == "keyword-overview":
            if request.query_params.get("ideas") or request.query_params.get("ideas_csv"):
                from seo_analysis.ui.discovery import FILE as discovery_file, TOOL as discovery_tool
                chosen_source = request.query_params.get("ideas_source")
                idea_options = {}
                selected_ideas = []
                for run in runs:
                    if run["tool"]!=discovery_tool or run["status"]!="succeeded":
                        continue
                    info = detail(run["id"])
                    if not matches_discovery(observation,info["manifest"]["parameters"]):
                        continue
                    data = json.loads(artifact_path(info,discovery_file).read_text("utf8"))
                    if data.get("dataset") and (data["dataset"]!=dataset or
                            not any(note["capture"]==capture for note in data["review"])):
                        continue
                    states,ideas = keyword_ideas(observation.query,data["rows"])
                    if not states:
                        continue
                    rid = run["id"]
                    idea_options[rid] = dict(states=states,paired=bool(data.get("dataset")))
                    if not chosen_source:
                        chosen_source = rid
                    if rid==chosen_source:
                        selected_ideas = ideas
                if chosen_source and chosen_source not in idea_options:
                    raise HTTPException(404,"Unknown discovery source for this observation.")
                if request.query_params.get("ideas_csv"):
                    if not chosen_source:
                        raise HTTPException(404,"No comparable discovery source.")
                    return table_export("keyword-ideas",["Dataset","Capture","Query","Engine","Market","Language",
                        "Device","Observed date","Discovery run","Idea","Recorded wording","Surface","Source row"],
                        ([dataset,capture,observation.query,observation.engine,observation.effective_market,
                          observation.language,observation.device,observation.observed_at.date().isoformat(),
                          chosen_source,idea["term"],record["child"],record["surface"],record["row"]]
                         for idea in selected_ideas for record in idea["sources"]))
                context.update(idea_sources=idea_options,idea_source=chosen_source,related_ideas=selected_ideas)
            if request.query_params.get("feature_history") or request.query_params.get("feature_csv"):
                snapshots = feature_history(observation, bundle,
                    ((r["id"], bundle if r["id"] == dataset else load_bundle(project,r["id"])) for r in datasets))
                if request.query_params.get("feature_csv"):
                    return table_export("serp-features",
                        ["Query","Engine","Market","Language","Device","Depth","Collector","Version","UTC",
                         "Dataset","Source run","Capture","Coverage","Result","Slot","Title","URL","Evidence"],
                        ([observation.query,observation.engine,observation.effective_market,observation.language,
                          observation.device,observation.depth,bundle.collector,bundle.collector_version,
                          point["time"],point["dataset"],point["run"],point["capture"],
                          "Recorded" if feature else "Not recorded",feature.id if feature else None,
                          feature.rank if feature else None,feature.title if feature else None,
                          feature.url if feature else None,feature.evidence if feature else None]
                         for point in snapshots for feature in point["features"] or [None]))
                features_only = request.query_params.get("recorded") == "1"
                context.update(feature_points=[s for s in snapshots if s["features"] or not features_only],
                               feature_total=len(snapshots), features_only=features_only)
            if request.query_params.get("compare_samples"):
                context["comparisons"] = compare_samples(observation,
                    ((r["id"], other) for r in datasets if r["id"] != dataset
                     for other in [load_bundle(project,r["id"])] if other.collector != bundle.collector))
            demand: list[dict] = []
            context["demand"] = demand
            if observation.effective_market == observation.requested_market and observation.language:
                for entry in keyword_catalogs(runs,detail,artifact_path):
                    payload = json.loads(artifact_path(detail(entry["id"]), "dataset.json").read_bytes())
                    origin = payload.get("source", {})
                    locale = (origin.get("locale") or "").replace("_","-")
                    if ("-" not in locale or catalog_market(dict(locale=locale)) != observation.effective_market
                            or locale.split("-")[0].lower() != observation.language.lower() or not origin.get("observed")):
                        continue
                    for row in payload["rows"]:
                        if row.get("query") == observation.query and row.get("volume") is not None and row["volume"] >= 0:
                            demand.append(dict(entry, volume=row["volume"], locale=locale, row=row["row"]))
        def href(**changes):
            return report_url(report, **(state | changes))
        buckets = Counter((row.rank - 1) // 10 for row in rows if row.kind == "organic")
        bars = [(f"{b * 10 + 1}–{min((b + 1) * 10, observation.depth)}", n) for b, n in sorted(buckets.items())]
        context.update(bundle=bundle, dataset=dataset, observation=observation, kind=kind, q=q, sort=sort,
                       results=rows[(page - 1) * PAGE_SIZE:page * PAGE_SIZE], matched=len(rows), page=page,
                       total_pages=pages, href=href, item=item, bars=bars)
        return render("seo_report", **context)

    @app.post("/seo/import")
    async def import_observations(request: Request):
        async with export_form(request) as fields:
            verify_token(fields.get("token"))
            project = fields.get("project")
            upload = fields.get("file")
            if not isinstance(project, str) or not isinstance(upload, UploadFile):
                raise HTTPException(400, "Choose a project and a JSON observation bundle.")
            raw = await upload.read(5_000_001)
            if len(raw) > 5_000_000:
                raise HTTPException(413, "Observation bundle exceeds 5 MB.")
            try:
                bundle = ObservationBundle.model_validate_json(raw)
                run_id = await run_in_threadpool(save_bundle, history, project, bundle)
            except ValidationError as exc:
                first = exc.errors(include_input=False)[0]
                path = ".".join(map(str, first["loc"])) or "bundle"
                raise HTTPException(400, f"{path}: {first['msg']}") from None
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
        destination = fields.get("destination")
        if audits_view and destination == "position-tracking":
            return RedirectResponse(report_url(destination, project=project, dataset=run_id,
                                    campaign=fields.get("campaign"), through=fields.get("through"),
                                    span=fields.get("span"), competitor=fields.get("competitor")),303)
        if not audits_view or destination not in (*REPORTS,"sensor","semrush-rank"):
            destination = "keyword-overview"
        return RedirectResponse(report_url(destination, project=project, dataset=run_id), 303)
