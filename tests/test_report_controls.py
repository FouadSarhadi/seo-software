from io import BytesIO
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.imports import ExportInput
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace


def test_catalog_export_scope_and_order(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Demo")
    history.add_project("Other")
    file = tmp_path/"terms.csv"
    file.write_text("Keyword,Volume\nred,50\nred guide,50\nblue,60\n", encoding="utf8")
    run = ToolRunner(ws).run(tools.IMPORT,ExportInput(str(file),"keywords","Local fixture",
        "2026-01-01",locale="fa-IR"),project="Demo",log=lambda _:None)
    with TestClient(create_studio(ws),base_url="http://127.0.0.1:8766") as c:
        base = "/seo/keyword-magic-tool?"
        args = dict(project="Demo",catalog=run.run_id,ordering="term",direction="asc",
                    col=["topic","volume"],include="red")
        url = base+urlencode(args,doseq=True)
        page = BeautifulSoup(c.get(url).text,"html.parser")
        assert [x.text for x in page.select("[data-basket] th")]==[
            "Select","Keyword","Topic","Reported volume","SF","Updated"]
        picks = [r["value"] for r in page.select("[name=row]")]
        assert len(picks)==2
        export = url+"&export=xlsx&subset=selected"
        assert c.get(export).status_code==400
        assert c.get(export+"&pick=unknown&pick="+picks[0]).status_code==400
        assert c.get(export.replace("Demo","Other")).status_code==404
        assert c.get(url.replace("ordering=term","ordering=bad")).status_code==400
        response = c.get(export+"&pick="+picks[1])
        sheet = list(load_workbook(BytesIO(response.content)).active.values)
        assert len(sheet)==2 and sheet[1][:4]==("red guide","red",50,run.run_id)
        assert c.get(export.replace("include=red","include=blue")+"&pick="+picks[1]).status_code==400
