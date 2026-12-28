"""Acceptance refreshes must preserve manually recorded reference evidence."""
import csv
from pathlib import Path
import runpy
import shutil

import pytest


def test_witness_refresh(tmp_path):
    root = Path(__file__).resolve().parents[1]
    path = root / "docs/seo-workspace"
    target = tmp_path / "docs/seo-workspace"
    target.mkdir(parents=True)
    for name in ("inventory.js", "acceptance.py", "SR_SCREEN_MATRIX.csv", "W0_WITNESSES.csv"):
        shutil.copy(path/name, target/name)
    with (target/"SR_SCREEN_MATRIX.csv").open(encoding="utf-8-sig") as stream:
        for item in csv.DictReader(stream):
            for file in (tmp_path/"tests"/item["Test file"], tmp_path/"src/seo_analysis/ui"/item["Template"]):
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
    build=runpy.run_path(str(target/"acceptance.py"))["build"]
    register=target/"W0_WITNESSES.csv"

    def read():
        with register.open(encoding="utf-8-sig",newline="") as stream:
            return list(csv.DictReader(stream))

    def write(rows):
        with register.open("w",encoding="utf-8-sig",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    rows=read()
    rows[0].update(Status="Verified",Before="Page",Action="Click",After="Details",Back="Page")
    write(rows)
    build()
    assert read()==rows
    rows[0]["Back"]=""
    write(rows)
    with pytest.raises(ValueError, match="Incomplete"):
        build()
    assert read()==rows
    rows[0]["Control"]="Different action"
    write(rows)
    with pytest.raises(ValueError, match="Changed atlas"):
        build()


def test_product_evidence():
    report = Path(__file__).resolve().parents[1] / "docs/seo-workspace/product_progress.py"
    runpy.run_path(str(report))["measure"]()
