"""Page-level JSON-LD observations from captured HTML."""
from seo_analysis.research.audit_duplicates import usable

CATEGORIES = ("Syntax error","Types found","No type","No blocks","Unassessed")


def observation(page):
    items = page.schema
    states = {b.get("state") for b in items}
    if not usable(page) or not page.schema_complete or states - {"types observed","no typed entity","invalid JSON-LD"}:
        status = "Unassessed"
    elif "invalid JSON-LD" in states:
        status = "Syntax error"
    elif "types observed" in states:
        status = "Types found"
    else:
        status = "No type" if items else "No blocks"
    return dict(page=page,status=status,types=sorted({t for b in items for t in b.get("types",[])}))


def recheck_schema(before,after):
    current = {p.url:p for p in after}
    for page in before:
        if observation(page)["status"]!="Syntax error":
            continue
        new = current.get(page.url)
        status = observation(new)["status"] if new else "Unassessed"
        yield page.url,{"Syntax error":"Still invalid","No blocks":"No blocks remain",
                        "Types found":"Parses with types","No type":"Parses without types"}.get(status,"Unassessed")
