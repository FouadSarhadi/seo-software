"""Project-scoped, append-only drafts with optimistic concurrency."""
from datetime import datetime, timezone
import json
from uuid import uuid4

from fastapi import HTTPException


def documents(history, project):
    with history.transaction() as db:
        return [dict(r) for r in db.execute("""
            SELECT document,version,saved,target,title FROM editorial_versions v
            WHERE project=? AND version=(SELECT MAX(version) FROM editorial_versions
            WHERE project=v.project AND document=v.document) ORDER BY saved DESC""",(project,))]


def versions(history, project, doc):
    with history.transaction() as db:
        return [dict(r) for r in db.execute("""SELECT version,saved FROM editorial_versions
            WHERE project=? AND document=? ORDER BY version DESC""",(project,doc))]


def revision(history, project, doc, version=""):
    with history.transaction() as db:
        row = db.execute("""SELECT * FROM editorial_versions WHERE project=? AND document=?
            AND (?='' OR version=?) ORDER BY version DESC LIMIT 1""",(project,doc,version,version)).fetchone()
    if not row:
        raise HTTPException(404,"Unknown project revision.")
    return dict(row) | {"evidence":json.loads(row["evidence"])}


def save(history, project, title, body, target, evidence, doc="", base=""):
    if len(title)>500 or len(body)>150000:
        raise HTTPException(400,"Limit the title to 500 characters and the draft to 150,000.")
    with history.transaction() as db:
        version = 1
        if doc:
            old = db.execute("""SELECT * FROM editorial_versions WHERE project=? AND document=?
                ORDER BY version DESC LIMIT 1""",(project,doc)).fetchone()
            if not old:
                raise HTTPException(404)
            if str(old["version"])!=str(base):
                raise HTTPException(409,"A newer version exists. Copy your edits before reloading.")
            if (title,body)==(old["title"],old["body"]):
                return doc,old["version"]
            version = old["version"]+1
        else:
            doc = uuid4().hex
        db.execute("INSERT INTO editorial_versions VALUES (?,?,?,?,?,?,?,?)",
                   (project,doc,version,datetime.now(timezone.utc).isoformat(),target,title,body,
                    json.dumps(evidence,ensure_ascii=False)))
    return doc,version


def plans(history,project):
    with history.transaction() as db:
        return [dict(r) for r in db.execute("""SELECT plan,name,version,saved FROM content_plans p
            WHERE project=? AND version=(SELECT MAX(version) FROM content_plans
                WHERE project=p.project AND plan=p.plan) ORDER BY saved DESC""",(project,))]


def load_plan(history,project,plan,version=""):
    with history.transaction() as db:
        row = db.execute("""SELECT * FROM content_plans WHERE project=? AND plan=?
            AND (?='' OR version=?) ORDER BY version DESC LIMIT 1""",(project,plan,version,version)).fetchone()
    if not row:
        raise HTTPException(404,"Unknown plan revision.")
    return dict(row) | {"pages":json.loads(row["pages"])}


def save_plan(history,project,name,dataset,scope,pages,plan="",base="0"):
    if not name.strip() or len(name)>100 or not 1<=len(pages)<=500:
        raise HTTPException(400,"Choose a plan name and 1–500 pages.")
    queries = []
    for key,page in pages.items():
        parent = page["parent"]
        if parent and (parent==key or parent not in pages or pages[parent]["parent"]):
            raise HTTPException(400,"Choose another top-level pillar. Move existing subpages first.")
        if not page["terms"] or len(page["terms"])>50 or len(page["tag"])>60:
            raise HTTPException(400,"Keep 1–50 phrases per page and a tag of at most 60 characters.")
        queries.extend(page["terms"])
    if len(set(queries))!=len(queries):
        raise HTTPException(400,"Each query belongs to one page.")
    with history.transaction() as db:
        if plan:
            latest = db.execute("SELECT max(version) FROM content_plans WHERE project=? AND plan=?",
                                (project,plan)).fetchone()[0]
            if not latest or str(latest)!=str(base):
                raise HTTPException(409,"Plan changed. Reload before editing.")
        else:
            plan,latest = uuid4().hex,0
        db.execute("INSERT INTO content_plans VALUES (?,?,?,?,?,?,?,?)",
            (project,plan,latest+1,name.strip(),dataset,scope,json.dumps(pages,ensure_ascii=False),
             datetime.now(timezone.utc).isoformat()))
    return plan


def favorites(history,project,source):
    with history.transaction() as db:
        return {r["item"]:r["phrase"] for r in db.execute(
            "SELECT item,phrase FROM topic_favorites WHERE project=? AND source=?",(project,source))}


def favorite(history,project,source,item,phrase,keep):
    with history.transaction() as db:
        if keep:
            db.execute("INSERT OR IGNORE INTO topic_favorites VALUES (?,?,?,?)",(project,source,item,phrase))
        else:
            db.execute("DELETE FROM topic_favorites WHERE project=? AND source=? AND item=?",(project,source,item))
