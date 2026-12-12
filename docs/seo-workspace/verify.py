"""Validate the Phase 1 specification; optionally reconcile the private HTML archive."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(items, name):
    values = list(items)
    require(len(values) == len(set(values)), f"Duplicate {name}")
    return set(values)


def verify(directory, archive=None):
    raw = (directory / "inventory.js").read_text(encoding="utf-8-sig").strip()
    prefix = "const SEO_INVENTORY = "
    require(raw.startswith(prefix) and raw.endswith(";"), "Invalid inventory declaration")
    data = json.loads(raw[len(prefix):-1])
    families = data["families"]
    screens = data["screens"]
    actions = data["actions"]
    family_ids = unique((f["id"] for f in families), "report family")
    action_ids = unique((a["id"] for a in actions), "action contract")
    screen_ids = unique((s["id"] for s in screens), "capture ID")
    require(screen_ids == set(range(1, 44)), "Expected the 42 baseline captures and Projects")
    unique((s["capture"] for s in screens), "capture path")
    assigned = unique((i for f in families for i in f["screens"]), "screen assignment")
    require(assigned == screen_ids, "Every capture must have exactly one report family")
    for f in families:
        require(set(f["actions"]) <= action_ids, f"Unknown action on {f['label']}")
        for path in f["sources"]:
            require((directory.parents[1] / path).is_file(), f"Missing DS source {path}")
    for a in actions:
        require(all(a.get(k) for k in ("trigger", "inputs", "owner", "output", "check")),
                f"Incomplete contract {a['id']}")
    variants = data["navVariants"]
    menu = {item for groups in variants for _, items in groups for item in items}
    require({data["familyByMenu"][n] for n in menu} == family_ids, "Sidebar coverage mismatch")
    for s in screens:
        require(len(s["zones"]) == 3 and all(s["zones"]), f"Missing layout zones in {s['title']}")
        require(s["grade"] and s["witness"] and s["test"], f"Incomplete evidence in {s['title']}")
        require(1 <= s["navVariant"] <= len(variants), "Invalid source sidebar")
        unique((label for label, _ in s["controls"]), "control label in one screen")
        require(all(a in action_ids for _, a in s["controls"]), "Unknown control binding")
        require(re.fullmatch("[0-9a-f]{64}", s["sha256"]), "Invalid archive digest")
    destinations = family_ids | set(data["details"])
    for journey in data["journeys"]:
        previous = None
        for source, action, target, expected in journey["steps"]:
            require(source in destinations and target in destinations and action in action_ids,
                    f"Broken transition in {journey['title']}")
            require(previous in (None, source) and expected, f"Disconnected step in {journey['title']}")
            previous = target
    require({int(k) for k in data["wires"]} == {22, 40, 42}, "Three primary wireframes required")
    for metric in data["metrics"]:
        require(all(metric.get(k) for k in ("metric", "grain", "source", "method", "acceptance")),
                "Incomplete metric contract")
    require(len(data["metrics"]) == 14, "Metric inventory drift")
    if archive:
        expected = {s["capture"] for s in screens}
        files = {p.relative_to(archive).as_posix() for p in (archive / "seo").rglob("*.html")
                 if not any(x.lower().endswith("_files") for x in p.relative_to(archive).parts[:-1])}
        require(files == expected, "Archive membership differs from the frozen inventory")
        for s in screens:
            raw_page = (archive / s["capture"]).read_bytes()
            require(hashlib.sha256(raw_page).hexdigest() == s["sha256"], f"Changed capture {s['title']}")
            if s["title"] == "Backlinks · best":
                url = re.search(rb"saved from url=\(\d+\)(\S+?)\s*-->", raw_page[:4096])
                require(url is not None, "Missing saved URL")
                params = parse_qs(urlsplit(url.group(1).decode()).query)
                expected_filters = {"ba_mt": "active", "ba_rel": "follow", "ba_lp": "content",
                                    "perdomain": "1", "ba_mf": "1"}
                require(all(params.get(k) == [v] for k, v in expected_filters.items())
                        and json.loads(params["ba_adv"][0]) == [["+","type","","text"]],
                        "Best preset filter evidence changed")
    controls = [a for s in screens for _, a in s["controls"]]
    print(f"{len(screens)} captures; {len(menu)} navigation destinations; {len(variants)} sidebar variants")
    print(f"{len(controls)} per-state control labels; {controls.count('inspect-control')} need further binding evidence")
    print(f"{len(actions)} action contracts; {sum(len(j['steps']) for j in data['journeys'])} connected journey steps")
    if archive:
        print("Archive membership, 43 SHA-256 digests and six Best filter parameters verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Optional local semrush archive root containing seo/")
    args = parser.parse_args()
    verify(Path(__file__).resolve().parent, args.archive)
