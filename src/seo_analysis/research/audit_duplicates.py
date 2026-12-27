"""Exact duplicates on complete, direct HTML observations."""
from collections import defaultdict


def usable(page):
    return (page.status==200 and page.fetch_state=="ok" and not page.redirect_to
            and not page.redirect_count and not any(r.startswith("crawl.") for r in page.rules))


def duplicate_groups(pages, later=None):
    """Recheck the original members, independent of any newly discovered URLs."""
    checked = {p.url:p for p in pages if usable(p)}
    follow = {p.url:p for p in later if usable(p)} if later is not None else None
    for field,label in (("title","Title"),("meta","Meta description"),("content_hash","Extracted text")):
        def value(page):
            raw = getattr(page,field)
            if field=="content_hash":
                return raw if page.words and page.words>0 else ""
            return " ".join(raw.split()).casefold()

        groups = defaultdict(list)
        for page in checked.values():
            key = value(page)
            if key:
                groups[key].append(page)
        for key,members in groups.items():
            if len(members)<2:
                continue
            status = "Observed"
            if follow is not None:
                values = [value(follow[p.url]) for p in members if p.url in follow]
                known = [v for v in values if v]
                if len(set(known))<len(known):
                    status = "Still duplicated"
                elif len(known)<len(members):
                    status = "Unassessed"
                else:
                    status = "Now distinct"
            yield dict(field=field,label=label,value=key,status=status,members=members)


def overlap_population(audit):
    return {p.url for p in audit.pages if usable(p) and p.words and p.words>0
            and p.content_hash and p.indexability!="noindex"}
