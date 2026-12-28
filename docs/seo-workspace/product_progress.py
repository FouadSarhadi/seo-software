"""Compute reviewed points from the versioned outcome inventory without scoring unknowns."""
import csv
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent


def measure():
    text = (BASE/"PRODUCT_COVERAGE.md").read_text("utf8")
    weights = {key:int(weight) for key,weight in re.findall(
        r"^\| ([A-Z]+[0-9]+) \| ([0-9]+) \|",text,re.M)}
    with (BASE/"PRODUCT_EVIDENCE.csv").open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    if len(weights)!=24 or sum(weights.values())!=100 or len(rows)!=24 or {r["ID"] for r in rows}!=set(weights):
        raise ValueError("Inventory changed or incomplete")
    for row in rows:
        if not (BASE.parents[1]/row["Proof"]).is_file() or not row["Open condition"]:
            raise ValueError(row["ID"])
    for column in ("Baseline","Current"):
        points = reviewed = 0
        for row in rows:
            if not row[column]:
                continue
            credit = int(row[column])
            if credit not in (0,10,30,55,75,90,100):
                raise ValueError(row["ID"])
            weight = weights[row["ID"]]
            reviewed += weight
            points += weight*credit
        print(f"{column}: {points/100:.2f} known points, {reviewed}/100 weight reviewed, {100-reviewed} pending")


if __name__=="__main__":
    measure()
