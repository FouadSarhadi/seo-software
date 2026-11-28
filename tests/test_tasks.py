"""A task records intent; verification is proved separately from the operator's progress."""
import json
from pathlib import Path
from uuid import uuid4

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.analysis.suggestions import verify_task
from seo_analysis.core.workspace import Workspace
from seo_analysis.storage.history import History
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.server import create_app

URL = "https://example.org/a"


def _saved_run(ws, manifest, files):
    """Write one run directory and index it, without importing across test modules."""
    folder = ws.runs_dir / manifest["run_id"]
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (folder / name).write_text(content, encoding="utf-8")
    (folder / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    History(ws).index(folder)


def _audit(ws, *, pages, rules_for_url=()):
    rid = uuid4().hex
    findings = []
    for rule in rules_for_url:
        findings.append({"category": "warning", "rule": rule, "detail": "meta robots noindex",
                         "evidence_ids": ["page-000001"], "urls": [URL]})
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                    "finished_at": "2026-11-22T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": len(pages)}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": findings})})
    data = History(ws).show(rid)
    return load_audit(Path(data["directory"]), data["manifest"])


def _page(evidence_id, url):
    return {"url": url, "final_url": url, "first_status": 200, "final_status": 200, "chain": [],
            "effective_indexability": "indexable", "indexability_reason": "", "title": "A", "h1": "",
            "meta": "", "canonicals_html": [], "words": 5, "depth": 0, "content_hash": "h",
            "evidence_id": evidence_id, "observed_at": "2026-11-22T00:00:00+00:00", "markup": {}}


def test_a_task_keeps_intent_and_progress_apart_from_verification(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    baseline = _audit(ws, pages=[_page("page-000001", URL)], rules_for_url=["seo.noindex"])
    history.save_task("Acme", "seo.noindex", URL, action="task", note="Remove the noindex tag",
                      criterion="The page is indexable in a comparable audit", baseline_run="baseline-1",
                      baseline_fingerprint="fp-1")
    # A repeated submission updates the same row and never overwrites the recorded note.
    history.save_task("Acme", "seo.noindex", URL, action="task", note="", baseline_run="baseline-1")
    tasks = history.tasks("Acme")
    assert len(tasks) == 1 and tasks[0]["note"] == "Remove the noindex tag"
    assert tasks[0]["progress"] == "accepted" and tasks[0]["verification"] == "unassessed"
    history.set_task_progress("Acme", "seo.noindex", URL, "implemented")
    implemented = history.tasks("Acme")[0]
    assert implemented["progress"] == "implemented"
    assert implemented["verification"] == "unassessed"     # progress alone proves nothing
    # A capped audit that omits the page cannot confirm the fix.
    capped = _audit(ws, pages=[_page("page-000002", "https://example.org/other")])
    assert verify_task("seo.noindex", URL, capped)[0] == "unassessed"
    # A comparable audit that still reports it says so.
    assert verify_task("seo.noindex", URL, baseline)[0] == "still reported"
    # A later comparable audit without the rule confirms it.
    clean = _audit(ws, pages=[_page("page-000001", URL)])
    verification, reason = verify_task("seo.noindex", URL, clean)
    assert verification == "confirmed" and "without the rule" in reason
    # The trail records the decisions in order.
    kinds = [event["kind"] for event in history.task_events(tasks[0]["id"])]
    assert kinds[0] == "accepted" and "progress" in kinds


def test_the_worklist_shows_progress_apart_from_verification_and_exports_the_trail(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    _audit(ws, pages=[_page("page-000001", URL)], rules_for_url=["seo.noindex"])
    history.save_task("Acme", "seo.noindex", URL, action="task", note="Remove the noindex tag",
                      criterion="The page is indexable", baseline_run="baseline-1", baseline_fingerprint="fp-1")
    history.set_task_progress("Acme", "seo.noindex", URL, "implemented")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get("/tasks", params={"project": "Acme"}).text
        assert "Remove the noindex tag" in page
        assert "implemented" in page            # the operator's record
        assert "still reported" in page         # proved from the latest audit, not from progress
        token = BeautifulSoup(page, "html.parser").select_one("input[name=token]")["value"]
        reply = client.post("/tasks/progress", headers={"Origin": origin}, follow_redirects=True,
                            data={"token": token, "project": "Acme", "rule": "seo.noindex",
                                  "page_key": URL, "progress": "cancelled"})
        assert reply.status_code == 200 and "cancelled" in reply.text
        trail = client.get("/tasks/trail.csv", params={"project": "Acme"}).text
        assert "Remove the noindex tag" in trail and "progress" in trail
