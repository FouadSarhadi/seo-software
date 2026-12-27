"""Generate review queues for all atlas states without shipping private HTML."""
import csv
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent
REHEARSED = {20,21,23,26,15,16,39,*range(9,15),24,25,1,*range(27,39),2,3,4,5,6,7,8,17,18,19,22,40,41,42,43}


def triage(key, label):
    """Prioritize inspection. Labels alone never establish what an action does."""
    if label in {"Submit", "Delete", "Actions", "Row action (repeated)", "Share"}:
        return "P0", "Action or transfer", "Check scope, confirmation, permission and undo using a test project."
    if label in {"Select option", "Numeric value or page selector", "None", "Top", "Source"}:
        return "P0", "Scope", "Record choices, defaults, retained filters and changes to counts."
    if key in {"02-21","37-15","39-05"} or key.startswith("11-"):
        return "P2", "Entry or guidance", "Verify whether this navigates, opens help or requires access."
    if key.startswith(("04-", "09-", "40-")) or key in {"24-03", "25-03","25-22","25-36","25-38"}:
        return "P1", "Destination", "Check target, scope, preserved selection and Back."
    if key.startswith("21-") and 12 <= int(key[-2:]) <= 22:
        return "P1", "Topic", "Check parent, child, result count and retained filters."
    if label in {"Yes","No"}:
        return "P0", "Decision", "Identify the prompt, side effects and persistence before acting."
    return "P1", "Metric or segment", "Check definition, denominator, detail view and unavailable state."


def previous_witnesses(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    saved = {row["Key"]:row for row in rows}
    if len(saved)!=len(rows):
        raise ValueError("Duplicate witness keys. Resolve before refreshing.")
    return saved


def build():
    atlas = json.loads((ROOT/"inventory.js").read_text("utf8").split("=",1)[1].strip().rstrip(";"))
    with (ROOT/"SR_SCREEN_MATRIX.csv").open(encoding="utf-8-sig") as file:
        matrix = list(csv.DictReader(file))
    assert len(matrix)==len(atlas["screens"])==43
    actions = {a["id"]:a for a in atlas["actions"]}
    families = {}
    tasks = []
    queue = []
    previous = previous_witnesses(ROOT/"W0_WITNESSES.csv")
    remaining = set(previous)
    for screen, row in zip(atlas["screens"],matrix,strict=True):
        i = screen["id"]
        assert int(row["ID"])==i and screen["title"]==row["State"]
        assert (ROOT.parent.parent/"tests"/row["Test file"]).is_file()
        assert (ROOT.parent.parent/"src/seo_analysis/ui"/row["Template"]).is_file()
        score = sum(int(row[k+" /4"])*v/4 for k,v in zip(
            ["Layout","Task","Controls","Data"],[25,30,20,25],strict=True))
        assert score==float(row["Score /100"])
        families.setdefault(row["Family"],[]).append(score)
        fixture = ("rehearse.py --review" if i in REHEARSED else
                   "Blocked: no paired browser fixture. Start from "+row["Test file"])
        tasks.append([i,row["State"],row["Wave"]+" / "+row["Template"],fixture,
                      row["Reference evidence"]," | ".join(screen["zones"]),row["Atlas check"],
                      row["Remaining work"]])
        for n,(label,action) in enumerate(screen["controls"],1):
            assert action in actions
            if action=="inspect-control":
                key = f"{i:02}-{n:02}"
                saved = previous.get(key,{})
                remaining.discard(key)
                if saved and saved["Control"] not in (label,"'"+label):
                    raise ValueError(f"Changed atlas control at {key}. Reconcile evidence first.")
                evidence = [saved.get(k,"") for k in ("Before","Action","After","Back")]
                status = saved.get("Status","Blocked: reference outcome needed")
                if status=="Verified" and not all(v.strip() for v in evidence):
                    raise ValueError(f"Incomplete reference evidence at {key}")
                queue.append([key,i,row["State"],label,status,*evidence,*triage(key,label)])
    if remaining:
        raise ValueError(f"Unmatched witness keys: {sorted(remaining)}")
    assert len(queue)==sum(int(row['Unknown']) for row in matrix) and len(families)==25
    open_labels = sum(r[4]!="Verified" for r in queue)
    print(f"{len(tasks)} states, {open_labels} open labels, score {mean(map(mean,families.values())):.3f}")
    for name, headings, data in [
        ("W0_CASES",["ID","State","Owner","Fixture or blocker","Reference","Zones","Check","Discrepancy"],tasks),
        ("W0_WITNESSES",["Key","ID","State","Control","Status","Before","Action","After","Back","Priority","Review area","Verification"],queue)]:
        with (ROOT/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headings)
            for record in data:
                writer.writerow(["'"+v if isinstance(v,str) and v.startswith(("=","+","-","@")) else v for v in record])


if __name__=="__main__":
    build()
