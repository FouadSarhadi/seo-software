"""Evaluate the existing discovery rules on a separate analyst-labelled graph."""
import csv
from pathlib import Path
import sys
from time import perf_counter

from seo_analysis.research.discovery import key, replay


def benchmark(path):
    sets = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for i, row in enumerate(csv.DictReader(stream),2):
            seed = row["seed"]
            rows, labels = sets.setdefault(seed,([],{}))
            label = int(row["useful"])
            term = key(row["child"])
            if label not in (0,1) or labels.setdefault(term,label)!=label:
                raise ValueError(f"Inconsistent labels at row {i}")
            rows.append(dict(parent=row["parent"],child=row["child"],state="observed",
                             surface="related",row=i))
    for seed,(rows,labels) in sets.items():
        relevant = {k for k,v in labels.items() if v and k!=key(seed)}
        for relevance in ("broad","focused"):
            compare_depths(seed,rows,relevant,relevance)


def compare_depths(seed,rows,relevant,relevance):
    baseline = set()
    for depth in (1,3):
        start = perf_counter()
        result = replay(rows,seed,mode="auto",goal=20,budget=10,depth=depth,relevance=relevance)
        ms = (perf_counter()-start)*1000
        found = [key(i["term"]) for i in result["ideas"] if i["counted"]][:20]
        useful = relevant.intersection(found)
        expanded = [key(parent) for parent,_ in result["trail"][1:]]
        extra = len(useful-baseline)
        print(seed,relevance,depth, f"precision={len(useful)}/{len(found)}",
              f"missed={len(relevant-useful)}/{len(relevant)}",
              f"off-topic expansions={sum(k not in relevant for k in expanded)}/{len(expanded)}",
              f"additional useful per extra lookup={extra}/{len(expanded)}" if depth>1 else "baseline",
              f"replay={ms:.2f}ms")
        if depth==1:
            baseline = useful


if __name__=="__main__":
    benchmark(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("sample-labels.csv"))
