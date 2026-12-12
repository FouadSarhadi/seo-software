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
