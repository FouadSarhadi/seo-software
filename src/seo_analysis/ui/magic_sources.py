"""Project-scoped, versioned Keyword Magic suggestions and local browser evidence."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

from seo_analysis.research.keyword_signals import suggestion_key, question
from seo_analysis.research.keyword_suggestions import (
    DEFAULT,
    OPTIONAL,
    SUGGEST,
    OBSERVATION,
    search,
)
from seo_analysis.storage.keyword_store import text, market
from seo_analysis.ui.keyword_routes import keyword_catalogs


def _list(value, limit=1000):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError("Invalid or oversized observation.")
    return value


def _url(url):
    url = text(url, "URL", 4096)
    parts = urlsplit(url)
    if (
        parts.scheme not in ("https", "http")
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or any(c.isspace() for c in url)
    ):
        raise ValueError("Invalid result URL.")
    return url


def clean_record(record, term):
    if record["query"] != term:
        raise ValueError("The search must match the open preview.")
    when = datetime.fromisoformat(record["date"])
    if not when.tzinfo or when > datetime.now(timezone.utc) + timedelta(minutes=10):
        raise ValueError("Check the observation date.")
    organic = []
    seen_urls = set()
    for r in _list(record.get("organic", []), 100):
        url = _url(r["url"])
        if url in seen_urls:
            continue
        seen_urls.add(url)
        organic.append(dict(url=url, title=" ".join(r.get("title", "").split())[:512]))
    answer = record.get("answer", "").strip()
    if len(answer) > 20000:
        raise ValueError("Answer exceeds 20,000 characters.")
    links = (
        list(dict.fromkeys(_url(url) for url in _list(record.get("links", []), 250)))
        if answer
        else []
    )
    data = dict(
        query=term,
        date=when.astimezone(timezone.utc).isoformat(),
        answer=answer,
        links=links,
        organic=organic,
    )
    seen = {suggestion_key(term), ""}
    for kind in ("questions", "related"):
        data[kind] = []
        for item in _list(record.get(kind, [])):
            value = text(item, "suggestion", 512)
            key = suggestion_key(value)
            if key not in seen:
                data[kind].append(value)
                seen.add(key)
    if not (answer or organic or data["questions"] or data["related"]):
        raise ValueError("No readable results for this keyword.")
    return data


def scope_for(source, prefs):
    from seo_analysis.ui.keyword_routes import catalog_market

    locale = (source.get("locale") or "").replace("_", "-")
    language = locale.split("-")[0] if "-" in locale or locale.islower() else ""
    return dict(
        market=catalog_market(dict(locale=locale)) or prefs.get("market") or "",
        language=language.lower() or prefs.get("language") or "",
    )


def browser_evidence(runs, detail, artifact, scope, terms, *, history_for=""):
    latest = {}
    history = []
    for run in runs:
        if run["tool"] != OBSERVATION or run["status"] != "succeeded":
            continue
        ref = detail(run["id"])
        meta = ref["manifest"]["parameters"]
        term = meta["query"]
        if term not in terms or any(meta.get(k) != v for k, v in scope.items()):
            continue
        if term == history_for:
            history.append((meta["date"], ref))
            continue
        if term in latest and latest[term]["date"] >= meta["date"]:
            continue
        latest[term] = json.loads(artifact(ref, "google.json").read_text("utf8"))
    if history:
        # Newest snapshot owns the SERP and answer. Previous observations only contribute phrases.
        history.sort(key=lambda p: p[0], reverse=True)
        newest = json.loads(artifact(history[0][1], "google.json").read_text("utf8"))
        earlier = []
        for stamp, ref in history[1:]:
            item = json.loads(artifact(ref, "google.json").read_text("utf8"))
            earlier.append(
                dict(
                    questions=item["questions"],
                    related=item["related"],
                    label="Google · " + stamp[:10],
                )
            )
        latest[history_for] = dict(newest, earlier=earlier)
    return latest


def edges(runs, detail, artifact, scope, term, device):
    for run in runs:
        if run["tool"] != "studio.discovery" or run["status"] != "succeeded":
            continue
        ref = detail(run["id"])
        meta = ref["manifest"]["parameters"]
        if (
            any(v and meta.get(k) != v for k, v in scope.items())
            or device
            and meta.get("device") != device
        ):
            continue
        data = json.loads(artifact(ref, "discovery.json").read_text("utf8"))
        record = dict(
            questions=[],
            related=[],
            label=f"{meta.get('engine', 'Saved')} · {meta.get('observed', '')}",
        )
        for item in data["rows"]:
            if item["parent"] == term and item.get("state") == "observed":
                record["questions" if item["surface"] == "paa" else "related"].append(
                    item["child"]
                )
        if record["questions"] or record["related"]:
            yield record


def suggestions_file(seed, items, language, country, base=None, source_id=""):
    from seo_analysis.ui.keyword_routes import catalog_market

    provider_names = set()
    seen = set()
    rows = []
    old = {}
    if base:
        info = base["source"]
        locale = (info.get("locale") or "").replace("_", "-")
        same = (
            catalog_market(dict(locale=locale)) == country
            and locale.split("-")[0].lower() == language
            and not info.get("device")
        )
        if same and not info.get("gsc"):
            for r in base["rows"]:
                term = r.get("query")
                old[term] = r if term not in old else None
    for item in _list(items, 2000):
        term = text(item["term"], "phrase", 512)
        key = suggestion_key(term)
        if not key or key in seen:
            continue
        seen.add(key)
        labels = list(
            dict.fromkeys(text(n, "label", 60) for n in _list(item["sources"], 16))
        )
        surfaces = list(
            dict.fromkeys(
                text(n, "type", 60) for n in _list(item.get("surfaces", []), 16)
            )
        )
        if not labels:
            raise ValueError("Choose a source for each suggestion.")
        provider_names.update(labels)
        extra = {}
        match = old.get(term)
        if match:
            from seo_analysis.research.keyword_signals import MEASUREMENTS

            extra = {
                k: match[k] for k in MEASUREMENTS if match.get(k) not in (None, "", [])
            }
            if extra:
                extra.update(
                    measured_row=match.get("measured_row", match["row"]),
                    measured_date=match.get(
                        "measured_date", base["source"].get("observed")
                    ),
                    measured_provider=match.get(
                        "measured_provider", base["source"].get("provider")
                    ),
                )
        rows.append(
            dict(
                row=len(rows) + 1,
                query=term,
                sources=labels,
                surfaces=surfaces,
                is_question=bool(set(surfaces) & {"Question", "Google questions"})
                or question(term),
                **extra,
            )
        )
    if not rows or len(provider_names) > 20:
        raise ValueError("Select one or more valid suggestions.")
    source = dict(
        provider="Ideas · " + seed[:65],
        kind="keywords",
        retrieval="reviewed suggestions",
        locale=language + "-" + country,
        device="",
        observed=datetime.now(timezone.utc).date().isoformat(),
        idea_sources=sorted(provider_names),
        idea_seed=seed,
        reference=source_id,
        mapping={
            k: k
            for k in ("query", "volume", "intent", "difficulty", "cpc_usd")
            if any(row.get(k) is not None for row in rows)
        },
    )
    return dict(schema_version=1, source=source, rows=rows)


def register_sources(app, history, detail, artifact, form, publish, report_url):
    def resolve(project, catalog_id):
        if project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404, "Unknown project.")
        if not catalog_id:
            return None
        if not any(
            c["id"] == catalog_id
            for c in keyword_catalogs(
                history.list_runs(project, archived=False), detail, artifact
            )
        ):
            raise HTTPException(404, "Select a keyword source in this project.")
        return json.loads(
            artifact(detail(catalog_id), "dataset.json").read_text("utf8")
        )

    def save(project, tool, file, data, meta, counts):
        identity = sha256(
            json.dumps([project, tool, data], sort_keys=True).encode()
        ).hexdigest()
        return publish(history, project, identity, tool, file, data, meta, counts)

    @app.post("/seo/discovery/suggest")
    async def find(request: Request):
        f = await form(request, repeated=("provider",))
        resolve(f.get("project", ""), "")
        try:
            return await run_in_threadpool(
                search,
                f.get("seed", ""),
                f.get("language", "").lower(),
                f.get("market", "").upper(),
                f.get("provider", []),
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/seo/discovery/ideas")
    async def ideas(request: Request):
        f = await form(request, max_bytes=2000000)
        project, ref = f.get("project", ""), f.get("catalog", "")

        def prepare():
            base = resolve(project, ref)
            language = f.get("language", "").lower()
            if (
                not language.isascii()
                or not language.isalpha()
                or not 2 <= len(language) <= 3
            ):
                raise ValueError("Choose a language.")
            data = suggestions_file(
                text(f.get("seed", ""), "seed", 512),
                json.loads(f["items"]),
                language,
                market(f.get("market", "").upper()),
                base,
                ref,
            )
            return save(
                project,
                SUGGEST,
                "dataset.json",
                data,
                data["source"],
                {"rows": len(data["rows"])},
            )

        try:
            rid = await run_in_threadpool(prepare)
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
            raise HTTPException(
                400, "Check the selected suggestions, market and language."
            ) from exc
        return dict(
            url=report_url(
                "keyword-magic-tool",
                project=project,
                catalog=rid,
                seed=f["seed"].strip(),
                mode="all",
            )
        )

    @app.post("/seo/discovery/google-preview")
    async def google(request: Request):
        f = await form(request, max_bytes=2000000)
        project, ref = f.get("project", ""), f.get("catalog", "")

        def prepare():
            base = resolve(project, ref)
            if not base:
                raise HTTPException(404)
            row = next((r for r in base["rows"] if str(r["row"]) == f.get("row")), None)
            if not row:
                raise HTTPException(404)
            record = clean_record(json.loads(f["record"]), row["query"])
            meta = dict(
                scope_for(base["source"], history.search_defaults(project)),
                query=record["query"],
                date=record["date"],
                catalog=ref,
                scope_verified=False,
            )
            return save(
                project,
                OBSERVATION,
                "google.json",
                record,
                meta,
                {
                    key: len(record[key])
                    for key in ("questions", "related", "organic", "links")
                },
            )

        try:
            rid = await run_in_threadpool(prepare)
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            OverflowError,
            RecursionError,
        ) as exc:
            raise HTTPException(
                400,
                "No matching, readable browser results. Check the keyword and date.",
            ) from exc
        return dict(id=rid)


def provider_choices():
    return {
        name: name in DEFAULT
        for name in (*DEFAULT, *OPTIONAL)
        if name != "Google via SerpApi" or os.environ.get("SHERLOCK_SERPAPI_KEY")
    }
