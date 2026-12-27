"""Bounded breadth-first replay of search observations."""
from collections import defaultdict, deque
import csv
from io import StringIO

from seo_analysis.storage.keyword_store import keyword_key

SURFACES = ("related", "paa", "autocomplete", "refinement")
STATES = ("observed", "empty", "failed", "unsupported", "missing")


def key(term):
    return keyword_key(term).casefold()


def parse(text):
    reader = csv.DictReader(StringIO(text.lstrip("\ufeff")), strict=True)
    if not {"parent", "child"} <= set(reader.fieldnames or []):
        raise ValueError("CSV needs parent and child headers.")
    rows, states = [], {}
    for n, record in enumerate(reader, 2):
        parent, child = record["parent"], record["child"]
        surface = record.get("surface") or "related"
        state = record.get("state") or "observed"
        if (None in record or not parent or child is None or not key(parent) or
                max(len(parent), len(child)) > 256 or surface not in SURFACES or state not in STATES
                or bool(key(child)) != (state == "observed") or n > 5001):
            raise ValueError(f"Invalid observation at row {n}. Limit 5,000 rows.")
        if states.setdefault((parent, surface), state) != state:
            raise ValueError(f"Conflicting block states at row {n}.")
        rows.append(dict(parent=parent, child=child, surface=surface, state=state, row=n))
    if not rows:
        raise ValueError("Provide at least one observation.")
    return rows


def replay(rows, seed, *, depth=3, goal=30, budget=16, surface="related", mode="guided",
           include="", exclude="", keep=(), prune=(), expand=(), existing=(), fold_parents=True, relevance="broad"):
    if not key(seed) or len(seed) > 256 or surface not in (*SURFACES, "all") or mode not in ("guided","auto"):
        raise ValueError("Choose a seed, surface and exploration mode.")
    if not (1 <= depth <= 6 and 1 <= goal <= 500 and 1 <= budget <= 200):
        raise ValueError("Use depth 1-6, goal 1-500 and budget 1-200.")
    if relevance not in ("broad","focused"):
        raise ValueError("Choose broad or focused relevance.")

    def words_for(value):
        parts = key(value).split()
        if relevance == "focused":
            return {word for part in parts if (word := part.strip(".,?!:;()[]\u061f\u060c\u061b"))}
        return set(parts)

    seed_words = words_for(seed)
    if not seed_words:
        raise ValueError("Enter a seed with at least one word.")
    # Original saved explorations indexed parent blocks by exact spelling.
    def block_id(term):
        return key(term) if fold_parents else term

    blocks, parents = defaultdict(list), defaultdict(list)
    for row in rows:
        if surface in ("all", row["surface"]):
            blocks[block_id(row["parent"])].append(row)
            if row["child"]:
                parents[key(row["child"])].append(row)
    root = key(seed)
    seen = {root, *map(key, existing)}
    queue = deque([(seed, 0)])
    visited, ideas, trail = set(), {}, []
    required = words_for(include)
    excluded = words_for(exclude)
    accepted = 0
    # Round-robin siblings from different parents before descending another level.
    scheduled = {root}
    next_level = defaultdict(deque)
    while (queue or next_level) and len(visited) < budget and accepted < goal:
        if not queue:
            groups = deque(next_level.values())
            next_level.clear()
            while groups:
                group = groups.popleft()
                queue.append(group.popleft())
                if group:
                    groups.append(group)
        parent, level = queue.popleft()
        if key(parent) in visited:
            continue
        visited.add(key(parent))
        block = blocks.get(block_id(parent), [])
        trail.append((parent, ", ".join(dict.fromkeys(r["state"] for r in block)) or "uncollected"))
        for row in block:
            if not row["child"]:
                continue
            term, n = row["child"], str(row["row"])
            k = key(term)
            words = words_for(term)
            shared = words & seed_words
            local = words & words_for(parent)
            if k in seen:
                status, why = "Existing", "Seed or previously saved term"
            elif n in prune or words & excluded:
                status, why = "Excluded", "Branch removed or excluded word"
            elif n in keep:
                status, why = "Included", "Analyst approved"
            elif relevance == "focused" and seed_words - words:
                status, why = "Review", "Missing seed words: " + ", ".join(sorted(seed_words - words))
            elif shared and local and required <= words:
                status, why = "Included", "Shared words: " + ", ".join(sorted(shared | local))
            else:
                status, why = "Review", "Check seed intent and parent relevance"
            idea = ideas.setdefault(k, dict(term=term, status=status, why=why, level=level+1,
                                             edges=[], parents=parents[k], row=n, counted=False))
            idea["edges"].append((row, status, why))
            if status == "Review" and idea["status"] == "Excluded":
                idea.update(status=status, why=why, row=n)
            if status == "Included" and not idea["counted"]:
                if accepted >= goal:
                    idea.update(status="Deferred", why="Goal reached")
                    continue
                idea.update(status=status, why=why, counted=True, term=term, row=n, level=level+1)
                accepted += 1
            if status == "Included" and k not in scheduled and level+1 < depth and (mode == "auto" or n in expand):
                scheduled.add(k)
                next_level[parent].append((term, level+1))
    reason = "Goal reached" if accepted >= goal else "Lookup cap" if queue or next_level else "No more eligible branches within depth"
    for idea in ideas.values():
        idea["coverage"] = ", ".join(dict.fromkeys(r["state"] for r in blocks.get(block_id(idea["term"]), []))) or "uncollected"
    spellings = {parent:list(dict.fromkeys(r["parent"] for r in blocks.get(block_id(parent), [])))
                 for parent, _ in trail}
    return dict(ideas=list(ideas.values()), trail=trail, spellings=spellings, accepted=accepted, reason=reason)
