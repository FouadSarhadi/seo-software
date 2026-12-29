"""Select project-scoped evidence for Search Discovery and Keyword Magic."""
import json

from fastapi import HTTPException
from seo_analysis.research.discovery import key


def for_seed(options, seed, detail, artifact):
    """Only a parent block can answer a seed. A mere child mention is insufficient."""
    wanted = key(seed)
    matching = {}
    for rid, meta in options.items():
        try:
            records = json.loads(artifact(detail(rid),"discovery.json").read_text("utf8"))["rows"]
            if any(key(row["parent"])==wanted for row in records):
                matching[rid] = meta
        except (HTTPException, OSError, ValueError, KeyError, TypeError):
            # A missing source must not stop a different valid project snapshot opening.
            continue
    return matching
