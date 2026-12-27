"""Generate review queues for all atlas states without shipping private HTML."""
import csv
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent
REHEARSED = {20,21,23,26,15,16,39,*range(9,15),24,25,1,*range(27,39),2,3,4,5,6,7,8,17,18,19,22,40,41,42,43}


def build():
    atlas = json.loads((ROOT/"inventory.js").read_text("utf8").split("=",1)[1].strip().rstrip(";"))
    with (ROOT/"SR_SCREEN_MATRIX.csv").open(encoding="utf-8-sig") as file:
        matrix = list(csv.DictReader(file))
    assert len(matrix)==len(atlas["screens"])==43
    actions = {a["id"]:a for a in atlas["actions"]}
    families = {}
    tasks = []
    queue = []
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
                queue.append([f"{i:02}-{n:02}",i,row["State"],label,"Blocked: reference outcome needed","","","",""])
    assert len(queue)==144 and len(families)==25
    print(f"{len(tasks)} states, {len(queue)} open labels, score {mean(map(mean,families.values())):.3f}")
    for name, headings, data in [
        ("W0_CASES",["ID","State","Owner","Fixture or blocker","Reference","Zones","Check","Discrepancy"],tasks),
        ("W0_WITNESSES",["Key","ID","State","Control","Status","Before","Action","After","Back"],queue)]:
        with (ROOT/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headings)
            for record in data:
                writer.writerow(["'"+v if isinstance(v,str) and v.startswith(("=","+","-","@")) else v for v in record])


if __name__=="__main__":
    build()
