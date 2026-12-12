"""Check roadmap coverage and journey dependencies against the versioned atlas."""
import json
from pathlib import Path
import re


def verify_plan(doc, atlas):
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    rows = [[c.strip() for c in line.strip("|").split("|")]
            for line in doc.splitlines() if line.startswith("|")]
    delivery = rows[rows.index(["Stage", "Build and reuse", "Required data and exit check"]) + 2:]
    stages = [r[0] for r in delivery[:9] if re.fullmatch(r"4B[1-4]|[5-9]", r[0])]
    require(stages == ["4B1", "4B2", "4B3", "4B4", "5", "6", "7", "8", "9"], "Delivery sequence")
    actions = []
    for row in rows[rows.index(["Contract IDs", "Stage", "Acceptance example"]) + 2:]:
        if len(row) != 3:
            break
        require(row[1] in stages and row[2], f"Invalid action gate {row[0]}")
        actions.extend(row[0].split(","))
    require(sorted(actions) == sorted(a["id"] for a in atlas["actions"]), "Action coverage")
    families = {f["id"]: f for f in atlas["families"]}
    owners = {}
    for row in rows:
        key = row[0]
        if not re.fullmatch(r"family\d+|projects", key):
            continue
        require(key in families and key not in owners, f"Unknown or duplicate family {key}")
        _, refs, stage, behavior = row
        ids = [] if refs == "-" else list(map(int, refs.split(",")))
        require(sorted(ids) == sorted(families[key]["screens"]), f"Screen mismatch in {key}")
        require(stage in stages and behavior, f"Missing stage or behavior for {key}")
        owners[key] = stage
    require(owners.keys() == families.keys(), f"Missing families {families.keys() - owners.keys()}")
    menu = [atlas["familyByMenu"][item] for _, items in atlas["navVariants"][0] for item in items]
    require(len(menu) == len(owners) and set(menu) == set(owners), "Sidebar coverage")
    gates = {row[1]: row[0] for row in rows if len(row) == 3 and row[1].startswith("Atlas ")}
    names = {"saved-list": "Atlas keyword journey", "gap": "Atlas competitor journey",
             "audit-open": "Atlas audit journey"}
    for journey in atlas["journeys"]:
        gate = gates[names[journey["steps"][0][1]]]
        for src, action, dst, _ in journey["steps"]:
            for node in (src, dst):
                if node in owners:
                    require(stages.index(owners[node]) <= stages.index(gate), f"{action} needs {node} before {gate}")
    print(f"{len(owners)} destinations, {len(actions)} actions, {len(atlas['screens'])} screen assignments, "
          f"{len(atlas['journeys'])} atlas journey gates checked")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    raw = (root / "inventory.js").read_text(encoding="utf-8-sig")
    verify_plan((root / "roadmap.md").read_text(encoding="utf-8"),
                json.loads(raw.split("=", 1)[1].strip().removesuffix(";")))
