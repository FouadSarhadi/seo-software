"""Common report identity and presentation rules for pinned observations."""
from dataclasses import dataclass
from hashlib import sha256
import json

from fastapi import HTTPException


@dataclass(frozen=True)
class ReportContext:
    report: str
    project: str
    source: str
    target: str = ""
    requested_market: str = ""
    effective_market: str = ""
    language: str = ""
    device: str = ""
    period: str = ""
    comparison: str = ""
    filters: str = ""

    @property
    def key(self):
        # Presentation state is private to this report, project and snapshot.
        identity = json.dumps([self.report, self.project, self.source])
        return sha256(identity.encode()).hexdigest()


def ordered_columns(args, available):
    fields = [k for k in args.getlist("col") if k in available]
    return list(dict.fromkeys(fields)) or list(available)


def selected_rows(rows, field, requested):
    ids = set(requested)
    matched = [r for r in rows if str(r[field]) in ids]
    if not ids or len(matched) != len(ids):
        raise HTTPException(400, "Select rows from the current filtered snapshot.")
    return matched


def sort_keywords(rows, order, direction):
    from seo_analysis.research.owned_keywords import COLUMNS
    if order not in ("term", "volume", "topic", "row", "intent", "difficulty", "cpc_usd", *COLUMNS) or direction not in ("asc", "desc"):
        raise HTTPException(400, "Unknown keyword sort.")
    if (order, direction) != ("volume", "desc"):
        rows.sort(key=lambda r: r["row"])
        rows.sort(key=lambda r: r[order] if r[order] is not None else 0,
                  reverse=direction=="desc")
        rows.sort(key=lambda r: r[order] is None)
