"""Project data sources and offline search imports."""
import csv
from hashlib import sha256
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.research.observation_bundle import BUNDLE_TOOL
from seo_analysis.research.providers import read_serpapi
from seo_analysis.ui.discovery import FILE, TOOL
from seo_analysis.ui.seo_reports import publish, report_url, save_bundle
from seo_analysis.ui.uploads import export_form
from seo_analysis.research import publishers, business, collection, public_sources, reliability, window_check
from seo_analysis.ui.keyword_routes import table_export


def save_import(history, project, raw, market, language, device, target):
    try:
        bundle, discovery = read_serpapi(raw, market, language, device, target)
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError, csv.Error):
        # Never echo third-party payloads, validation input or key-bearing URLs.
        raise HTTPException(400, "Check the JSON, date, scope and organic results. Use one search per query per UTC day.") from None
    try:
        dataset = save_bundle(history, project, bundle)
        for data in discovery:
            data["dataset"] = dataset
            identity = sha256(json.dumps([TOOL, project, data]).encode()).hexdigest()
            publish(history, project, identity, TOOL, FILE, data,
                    dict(data["source"], dataset=dataset), {"rows": len(data["rows"])})
        return dataset
    except ValueError:
        raise HTTPException(409, "Check the saved searches for conflicting IDs or a changed target.") from None


def register_providers(app, history, render, verify, detail, artifact):
    @app.post("/seo/data-providers/windows")
    async def prepare_windows(request: Request):
        async with export_form(request,max_files=2) as fields:
            verify(fields.get("token"))
            project = fields.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            raw = []
            for name in ("forecast","labels"):
                upload = fields.get(name)
                if not isinstance(upload,UploadFile):
                    raise HTTPException(400,"Choose both CSV files.")
                data = await upload.read(5_000_001)
                if len(data)>5_000_000:
                    raise HTTPException(413,"Limit each file to 5 MB.")
                raw.append(data)
            try:
                report = await run_in_threadpool(window_check.reconcile,*raw)
            except (UnicodeError,csv.Error):
                raise HTTPException(400,"Use valid UTF-8 CSV files.") from None
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from None
            identity = sha256(json.dumps([project,window_check.TOOL,report],sort_keys=True).encode()).hexdigest()
            rid = await run_in_threadpool(publish,history,project,identity,window_check.TOOL,
                window_check.FILE,report,{"model":report["model"]},{"rows":len(report["rows"])})
            return RedirectResponse(report_url("data-providers",project=project,windows=rid)+"#windows",303)

    @app.post("/seo/data-providers/validate")
    async def validate(request: Request):
        async with export_form(request) as fields:
            verify(fields.get("token"))
            project,upload = fields.get("project"),fields.get("validation_file")
            if not project or project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            if not isinstance(upload,UploadFile):
                raise HTTPException(400,"Choose a CSV file.")
            raw = await upload.read(5_000_001)
            if len(raw)>5_000_000:
                raise HTTPException(413)
            try:
                report = await run_in_threadpool(reliability.evaluate,raw)
            except (UnicodeError,csv.Error):
                raise HTTPException(400,"Use a UTF-8 CSV file.") from None
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from None
            identity = sha256(json.dumps([project,reliability.TOOL,report],sort_keys=True).encode()).hexdigest()
            rid = await run_in_threadpool(publish,history,project,identity,reliability.TOOL,
                reliability.FILE,report,{"model":report["model"]},{"rows":len(report["rows"])})
            return RedirectResponse(report_url("data-providers",project=project,validation=rid)+"#validation",303)

    def preferences(project):
        with history.transaction() as db:
            return dict(db.execute("SELECT phrase, preference FROM business_preferences WHERE project=?", (project,)))

    def documents(project):
        from seo_analysis.core import tools
        from seo_analysis.ui.audit_read import load_audit
        for row in history.list_runs(project, archived=False):
            if row["tool"] != tools.AUDIT.id or row["status"] not in ("succeeded", "partial"):
                continue
            try:
                saved = detail(row["id"])
                pages = load_audit(saved["directory"], saved["manifest"]).pages
                return {p.url: " ".join(filter(None, (p.title, p.h1))) for p in pages
                        if p.status == 200 and (p.title or p.h1)}
            except (ValueError, KeyError, OSError, HTTPException):
                continue
        return {}

    @app.post("/seo/data-providers/preferences")
    async def save_preference(request: Request):
        async with export_form(request) as fields:
            verify(fields.get("token"))
            project, snapshot = fields.get("project"), fields.get("snapshot", "")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            term = fields.get("phrase", "")
            label = fields.get("preference", "")
            if not isinstance(term, str) or not isinstance(label, str) or len(term)>512 or len(label)>500:
                raise HTTPException(400)
            if term and label and label not in business.LABELS:
                raise HTTPException(400)
            if snapshot and not any(item["id"] == snapshot for item in history.provider_runs(
                    project, public_sources.TOOL, public_sources.TOOL)):
                raise HTTPException(404)
            with history.transaction() as db:
                db.execute("DELETE FROM business_preferences WHERE project=? AND phrase=?", (project,term))
                if label.strip():
                    db.execute("INSERT INTO business_preferences VALUES (?,?,?)", (project,term,label.strip()))
        return RedirectResponse(report_url("data-providers", project=project, panel="collect",
                                snapshot=snapshot) + ("#topic-results" if snapshot else ""), 303)

    def research(project, seed, language, country, feeds, expand, use_site, questions, goal, focus, exclude, offline, headlines, imports):
        from seo_analysis.ui.dashboard import catalog, snapshot_bytes, parse_snapshot, FILE as performance
        from seo_analysis.research.owned import mapping
        from seo_analysis.research.owned_keywords import build_catalog
        from seo_analysis.research.keyword_suggestions import SUGGEST
        from seo_analysis.ui.magic_sources import suggestions_file

        owned = None
        if use_site:
            for rid, choice in catalog(history, project).items():
                if not choice["native"] or choice["status"] != "succeeded":
                    continue
                if mapping(history.targets(project), choice["property"], history.google_connection(project, "gsc")) != "Matches project website":
                    continue
                try:
                    run = detail(rid)
                    raw, _ = snapshot_bytes(run, performance, artifact)
                    owned = build_catalog(parse_snapshot(raw, run), rid, 0)
                except (HTTPException, ValueError, KeyError, TypeError, OSError):
                    continue
                break
        from seo_analysis.research.topic_relevance import prioritize
        from seo_analysis.research.owned_keywords import page_choices
        from seo_analysis.research.keyword_suggestions import OBSERVATION
        if len(seed) > 150 or len(focus) + len(exclude) > 500:
            raise ValueError
        captures = []
        for rec in history.provider_runs(project, OBSERVATION, TOOL)[:200]:
            params = rec["parameters"]
            if country and params.get("market") not in (country, "", None) or language and params.get("language") not in ("", None, language):
                continue
            try:
                ref = detail(rec["id"])
                if rec["tool"] == OBSERVATION:
                    captures.append(json.loads(artifact(ref, "google.json").read_text("utf8")))
                elif str(params.get("engine", "")).lower() == "google":
                    from collections import defaultdict
                    edges = defaultdict(lambda: {"related": [], "questions": []})
                    for edge in json.loads(artifact(ref, FILE).read_text("utf8"))["rows"]:
                        if edge.get("state") == "observed":
                            edges[edge["parent"]]["questions" if edge["surface"] == "paa" else "related"].append(edge["child"])
                    captures.extend(dict(query=k, **v) for k, v in edges.items())
            except (HTTPException, OSError, ValueError, KeyError):
                continue
        report = collection.collect(seed, language, country, feeds, expand, owned, questions,
                                    goal=goal, focus=focus, exclude=exclude, offline=offline)
        pages = {}
        if owned:
            try:
                pages = page_choices(parse_snapshot(raw, run), [i["query"] for i in owned["rows"]])["pages"]
            except (TypeError, ValueError, KeyError):
                pass
        if imports:
            from seo_analysis.research.keyword_signals import topic_words
            from seo_analysis.core import tools

            earlier = []
            wanted = topic_words(seed)
            for rec in history.provider_runs(project, tools.IMPORT.id, public_sources.TOOL):
                meta = rec["parameters"]
                if not meta.get("engine") and meta.get("kind") != "keywords":
                    continue
                try:
                    ref = detail(rec["id"])
                    if meta.get("engine"):
                        saved = json.loads(artifact(ref, public_sources.FILE).read_text("utf8"))
                        if not saved.get("engine"):
                            continue
                        terms = (row[0] for row in saved["results"][0]["rows"])
                        label = saved["engine"] + " · " + saved["period"][1]
                    else:
                        saved = json.loads(artifact(ref, "dataset.json").read_text("utf8"))
                        terms = (row.get("query") for row in saved["rows"])
                        label = str(meta.get("provider") or "Import")[:36] + " · " + str(meta.get("observed") or "")[:10]
                    found = [q for q in terms if isinstance(q, str) and len(q) <= 512 and wanted <= topic_words(q)]
                    if found:
                        earlier.append(dict(query=seed, related=found, source_label=label))
                    if len(earlier) >= 5:
                        break
                except (ValueError, TypeError, KeyError, IndexError, HTTPException, OSError):
                    continue
            captures.extend(earlier)
        prefs = preferences(project)
        business.expand(report, owned, pages, documents(project), prefs)
        prioritize(report, captures, goal, focus, exclude, pages)
        business.rerank(report, prefs)
        if headlines and not offline:
            from seo_analysis.research.topic_relevance import news
            report["news"] = news(seed, language)
        report["requested_site"] = use_site
        items = [dict(term=r["term"], sources=r["sources"],
                      surfaces=(["Autocomplete"] if r["families"] else []) +
                      [s for s in r["sources"] if s in ("Google questions", "Google related", "Search Console")])
                 for r in report["rows"] if r["sources"] != ["Crossref"] and r["intent"] != "Deprioritized"][:2000]
        if items:
            data = suggestions_file(report["seed"], items, language, country)
            data["source"]["locale"] = "-".join(filter(None, [language, country]))
            identity = sha256(json.dumps([project, SUGGEST, data], sort_keys=True).encode()).hexdigest()
            report["catalog"] = publish(history, project, identity, SUGGEST, "dataset.json", data,
                                        data["source"], {"rows": len(data["rows"])})
        return dict(version=1, observed=report["observed"], domain="", collection=report,
                    results=report["attempts"])

    @app.post("/seo/data-providers/capture")
    async def capture_topic(request: Request):
        from seo_analysis.ui.magic_sources import clean_record
        from seo_analysis.research.keyword_suggestions import OBSERVATION
        async with export_form(request) as f:
            verify(f.get("token"))
            project = f.get("project")
            snapshot = f.get("snapshot")
            if not any(s["id"] == snapshot and s["parameters"].get("topic")
                       for s in history.provider_runs(project, public_sources.TOOL, public_sources.TOOL)):
                raise HTTPException(404)
            upload = f.get("record")
            if not isinstance(upload, UploadFile):
                raise HTTPException(400)
            try:
                raw = json.loads(await upload.read(500001))
                term = raw["query"]
                if not isinstance(term, str) or not term.strip() or len(term) > 512:
                    raise ValueError
                record = clean_record(raw, term)
            except (AttributeError, TypeError, ValueError, KeyError, RecursionError):
                raise HTTPException(400, "No readable Google results.") from None
        identity = sha256(json.dumps([project, OBSERVATION, snapshot, record]).encode()).hexdigest()
        meta = dict(query=term, date=record["date"], receiver=snapshot, scope_verified=False,
                    market="", language="")
        await run_in_threadpool(publish, history, project, identity, OBSERVATION, "google.json",
                                record, meta, {"related": len(record["related"])})
        return {"related": len(record["related"]), "questions": len(record["questions"])}

    @app.post("/seo/data-providers/collect")
    async def run_collection(request: Request):
        async with export_form(request, max_fields=32) as f:
            verify(f.get("token"))
            project = f.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            try:
                data = await run_in_threadpool(
                    research, project, f.get("seed", "").strip(), f.get("language", "").strip().lower(),
                    f.get("country", "").strip().upper(), f.getlist("feed"), bool(f.get("expand")),
                    bool(f.get("owned")), bool(f.get("questions")), f.get("goal", "auto"),
                    f.get("focus", ""), f.get("exclude", ""), bool(f.get("offline")), bool(f.get("news")), bool(f.get("imports")),
                )
            except (ValueError, TypeError, AttributeError):
                raise HTTPException(400, "Enter a topic. Select sources or use saved evidence only. Language and country are optional.") from None
        return await store_snapshot(project, data)

    @app.post("/seo/data-providers/queries")
    async def import_queries(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project = f.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            upload = f.get("queries")
            if not isinstance(upload, UploadFile):
                raise HTTPException(400, "Select a CSV file.")
            raw = await upload.read(5_000_001)
            if len(raw) > 5_000_000:
                raise HTTPException(413, "Limit the CSV to 5 MB.")
            try:
                data = await run_in_threadpool(
                    public_sources.query_report, raw,
                    *(f.get(k, "") for k in ("engine", "domain", "start", "end", "scope")),
                )
            except (ValueError, TypeError, AttributeError, csv.Error):
                raise HTTPException(400, "Check dates, domain and scope. Use one row per query with whole counts and positive total impressions.") from None
        return await store_snapshot(project, data)

    @app.post("/seo/data-providers/public")
    async def lookup(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project = f.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            try:
                data = await run_in_threadpool(public_sources.collect, f.get("domain", ""), f.getlist("source"))
            except (ValueError, AttributeError, TypeError):
                raise HTTPException(400, "Select sources and use a domain like example.org for site checks.") from None
        return await store_snapshot(project, data)

    @app.post("/seo/data-providers/publishers")
    async def publisher_research(request: Request):
        async with export_form(request, max_fields=20) as f:
            verify(f.get("token"))
            project = f.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            try:
                data = await run_in_threadpool(publishers.collect, f.get("topic", "").strip(),
                    f.get("language", "").strip().lower(), f.get("community", ""), f.getlist("source"))
            except (TypeError, ValueError, AttributeError):
                raise HTTPException(400, "Enter a topic, choose a source and check the optional language code.") from None
        return await store_snapshot(project, data)

    async def store_snapshot(project, data):
        identity = sha256(json.dumps([project, public_sources.TOOL, data]).encode()).hexdigest()
        rid = await run_in_threadpool(
            publish, history, project, identity, public_sources.TOOL, public_sources.FILE, data,
            {"domain": data["domain"], "observed": data["observed"], "engine": data.get("engine", ""), "publisher_topic": data.get("publisher_topic", ""), "topic": data.get("collection", {}).get("seed", "")}, {"providers": len(data["results"])},
        )
        return RedirectResponse(report_url("data-providers", project=project, snapshot=rid), 303)

    @app.get("/seo/data-providers")
    def sources(project: str = "", dataset: str = "", validation: str = "", export: str = "",
                windows: str = "", window_page: int = 1, outcome: str = "", panel: str = "sources", snapshot: str = ""):
        projects = history.projects()
        if not project and projects:
            project = projects[0]["name"]
        selected = next((p for p in projects if p["name"] == project), None)
        if project and not selected:
            raise HTTPException(404, "Unknown project.")
        reviews = [r for r in history.list_runs(project,archived=False)
                   if r["tool"]==reliability.TOOL and r["status"]=="succeeded"] if project else []
        checks = [r for r in history.list_runs(project,archived=False)
                  if r["tool"]==window_check.TOOL and r["status"]=="succeeded"] if project else []
        matched = None
        window_pages = 0
        if export in ("forecast","labels"):
            return table_export(export,window_check.FORECAST if export=="forecast" else window_check.LABEL,[])
        if windows:
            if not any(r["id"]==windows for r in checks):
                raise HTTPException(404,"Unknown project window check.")
            matched = json.loads(artifact(detail(windows),window_check.FILE).read_text("utf8"))
            if export=="exact":
                return table_export("exact-outcomes",reliability.FIELDS,window_check.exact_rows(matched))
            if export=="windows":
                return table_export("all-windows",window_check.OUTPUT,
                    ([row.get(k) for k in window_check.OUTPUT] for row in matched["rows"]))
            if outcome and outcome not in matched["counts"]:
                raise HTTPException(400,"Unknown window status.")
            visible = [r for r in matched["rows"] if not outcome or r["status"]==outcome]
            window_pages = (len(visible)+49)//50
            window_page = min(max(1,window_page),window_pages)
            matched["rows"] = visible[(window_page-1)*50:window_page*50]
        if export=="template":
            return table_export("validation-template",reliability.FIELDS,[])
        report = None
        if validation:
            if not any(r["id"]==validation for r in reviews):
                raise HTTPException(404,"Unknown validation report.")
            report = json.loads(artifact(detail(validation),reliability.FILE).read_text("utf8"))
            if export=="report":
                return table_export("validation",["Version","Model","Metric","Market","Segment","Source",
                    "Training rows","Training baseline","Loss","Split","Total","Predictions","Entities",
                    "Error","Baseline error","Bias","With bounds","Covered","Review"],
                    ([report["version"],report["model"],g["metric"],g["market"],g["segment"],g["source"],
                      g["train"],g["baseline"],g["loss"],p["split"],p["total"],p["scored"],p["entities"],
                      p["error"],p["naive"],p["bias"],p["bounded"],p["covered"],
                      " / ".join(g["reasons"]) or "Manual review required"]
                     for g in report["groups"] for p in g["periods"]))
        connections = {key: bool(project and history.google_connection(project, key)) for key in ("gsc", "ga4")}
        runs = history.provider_runs(project, BUNDLE_TOOL, TOOL) if project else []
        imports = [r for r in runs if r["tool"] == BUNDLE_TOOL and
                   r["parameters"].get("collector") == "SerpApi · user-confirmed"]
        if dataset and not any(r["id"] == dataset for r in imports):
            raise HTTPException(404, "Unknown project import.")
        imported = next((r for r in imports if r["id"] == dataset), None)
        related = [r for r in runs if r["tool"] == TOOL and dataset and r["parameters"].get("dataset") == dataset]
        snapshots = history.provider_runs(project, public_sources.TOOL, public_sources.TOOL) if project else []
        observation = None
        if snapshot:
            if not any(item["id"] == snapshot for item in snapshots):
                raise HTTPException(404, "Unknown project snapshot.")
            observation = json.loads(artifact(detail(snapshot), public_sources.FILE).read_text("utf8"))
        if windows or validation:
            panel = "advanced"
        elif dataset:
            panel = "imports"
        elif snapshot:
            if observation and observation.get("collection") and "groups" not in observation["collection"]:
                from seo_analysis.research.topic_relevance import prioritize
                previous = observation["collection"]
                prioritize(previous, [])
                previous["legacy"] = True
            if observation and observation.get("collection"):
                business.rerank(observation["collection"], preferences(project))
            if export in ("csv", "xlsx") and observation and observation.get("collection"):
                return table_export("keyword-evidence",
                    ["Keyword", "Sources", "Autocomplete source groups", "Parent searches", "Variants", "Possible question",
                     "Site clicks", "Site impressions", "Topic", "Collected UTC", "Language hint", "Country hint",
                     "Site start", "Site end", "Intent", "Leading landing page", "Observed pages"], collection.export_rows(observation["collection"]), export)
            if observation and observation.get("publisher_topic") and export in ("xlsx", "csv"):
                return table_export("publisher-evidence", ["Topic","UTC","Source","Publisher or author","Title","Evidence"],
                    ([observation["publisher_topic"], observation["observed"], group["source"], *row]
                     for group in observation["results"] for row in group["rows"]), export)
            panel = "publishers" if observation and observation.get("publisher_topic") else "collect" if observation and observation.get("collection") else "imports" if observation and observation.get("engine") else "research"
        elif panel not in ("publishers", "collect", "imports", "research", "advanced"):
            panel = "sources"
        return render("seo_report", report="data-providers", panel=panel, snapshots=snapshots,
                      observation=observation, snapshot=snapshot, publisher_sources=publishers.SOURCES, communities=publishers.COMMUNITIES, preferences=preferences(project), feeds=collection.FEEDS, defaults=collection.DEFAULT, title="Data providers", selected=selected,
                      validation=validation,review=report,reviews=reviews,
                      windows=windows,matched=matched,checks=checks,outcome=outcome,
                      window_page=window_page,window_pages=window_pages,
                      project=project, imported=imported, connections=connections, imports=imports, dataset=dataset,
                      related=sorted(related, key=lambda r: r["parameters"]["observed"], reverse=True))

    @app.post("/seo/data-providers")
    async def upload(request: Request):
        async with export_form(request) as fields:
            verify(fields.get("token"))
            project, file = fields.get("project"), fields.get("file")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404, "Unknown project.")
            if fields.get("verified") != "yes" or not isinstance(file, UploadFile):
                raise HTTPException(400, "Choose a file and confirm the search scope.")
            raw = await file.read(5_000_001)
            if len(raw) > 5_000_000:
                raise HTTPException(413, "Choose a file of 5 MB or less.")
            dataset = await run_in_threadpool(save_import, history, project, raw,
                fields.get("market", "").strip().upper(), fields.get("language", "").strip().lower(),
                fields.get("device", ""), fields.get("target", "").strip())
        return RedirectResponse(report_url("data-providers", project=project, dataset=dataset), 303)
