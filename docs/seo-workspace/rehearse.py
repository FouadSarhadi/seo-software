"""Run from the SR root after installing the browser extra, Node and Edge."""
import os
import sys
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

import playwright
import uvicorn

from seo_analysis.research.observation_bundle import ObservationBundle
from seo_analysis.storage.history import History
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace


def verify_downloads():
    import csv
    from openpyxl import load_workbook
    for report in ("dashboard","keyword-magic-tool"):
        base = Path(".pytest_cache/sr-review")/report
        with base.with_suffix(".csv").open(encoding="utf-8-sig") as file:
            csv_rows = list(csv.reader(file))
        with base.with_name(report+"-all.csv").open(encoding="utf-8-sig") as file:
            everything = list(csv.reader(file))
        book = load_workbook(base.with_suffix(".xlsx"))
        excel_rows = list(book.active.values)
        assert len(everything)==56 and csv_rows==[everything[i] for i in (0,1,26)]
        assert len(excel_rows)==3
        for csv_row, excel_row in zip(csv_rows,excel_rows,strict=True):
            for value, actual in zip(csv_row,excel_row,strict=True):
                if actual is None:
                    assert value=="", (report,value,actual)
                else:
                    assert (float(value)==actual if isinstance(actual,(int,float)) else value==actual), (report,value,actual)
        print(report,"55 filtered rows, selected CSV and Excel values reconciled")


def simulate_owned_updates(history):
    """The pilot process is disposable. Replace both session creation and the network call."""
    from contextlib import contextmanager
    from seo_analysis.connectors.google import GoogleConnection
    from seo_analysis.connectors import search_console

    @contextmanager
    def session(connection):
        assert connection.project=="Refresh" and connection.service=="gsc"
        yield "sc-domain:example.test", object()

    def reply(_,method,url,*,json):
        day = json["startDate"]
        assert day==json["endDate"] and day in ("2026-03-01","2026-03-02")
        values = dict(date=day,page="https://example.test/guide",query="car")
        return {"rows":[dict(keys=[values[k] for k in json["dimensions"]],clicks=8,impressions=40,position=3)]}

    GoogleConnection.session=session
    search_console.google_json=reply
    history.add_project("Refresh",website="https://example.test")
    history.set_google_connection("Refresh","gsc","sc-domain:example.test","Fixture")


def main():
    if os.environ.get("CI") and "--archive" in sys.argv:
        raise SystemExit("Private reference captures are local only.")
    with TemporaryDirectory() as d, socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
        ws=studio_workspace(Path(d))
        history=History(ws)
        history.add_project("Demo")
        if "--review" in sys.argv or "--pilot" in sys.argv:
            from seo_analysis.ui.dashboard import save
            from seo_analysis.core import tools
            from seo_analysis.app.runner import ToolRunner
            from seo_analysis.research.imports import ExportInput
            history.add_project("Other")
            history.add_project("Writing")
            save_bundle(history,"Writing",ObservationBundle.model_validate_json(
                Path(__file__).with_name("example-editorial.json").read_bytes()))
            history.add_project("Links",website="https://example.test")
            for file_name,day in [("example-links.csv","01"),("w5-links.csv","04")]:
                imported=ToolRunner(ws).run(tools.IMPORT,ExportInput(str(Path(__file__).with_name(file_name)),
                    "backlinks","Fixture","2026-01-"+day),project="Links",log=lambda _:None)
                assert imported.status=="succeeded"
            from seo_analysis.storage.keyword_store import KeywordStore
            KeywordStore(history).create_campaign("Other",dict(name="Monitor",host="example.test",
                engine="Google",language="fa",device="mobile",market="IR",collector="Fixture",start="2026-01-01"))
            for name in ("search", "reference"):
                save_bundle(history,"Other",ObservationBundle.model_validate_json(
                    Path(__file__).with_name(f"w3-{name}.json").read_bytes()))
            ToolRunner(ws).run(tools.IMPORT,ExportInput(str(Path(__file__).with_name("w3-catalog.csv")),
                "keywords","Example","2026-01-03",locale="fa-IR"),project="Other",log=lambda _:None)
            pages = "Date,Page,Clicks,Impressions,Position\n" + "".join(
                f"2026-01-01,https://example.test/guide/{i:02},1,2,3\n" for i in range(55))
            daily = "Date,Clicks,Impressions,Position\n" + "".join(
                f"2026-01-{i:02},{50+i*5 if i%2 else 45+i*4},200,3\n" for i in range(1,21) if i!=9)
            save(history,"Demo",dict(property="sc-domain:example.test",start="2026-01-01",end="2026-01-20"),
                 [daily.encode(),pages.encode()])
            file = Path(d)/"terms.csv"
            file.write_text("Keyword,Volume\n"+"".join(
                f"\u062e\u0631\u06cc\u062f car {i:02},{100-i}\n" for i in range(55)),encoding="utf8")
            result = ToolRunner(ws).run(tools.IMPORT,ExportInput(str(file),"keywords","Local fixture",
                "2026-01-01",locale="fa-IR"),project="Demo",log=lambda _:None)
            assert result.status=="succeeded"
        source=Path("docs/seo-workspace/example-competition.json")
        save_bundle(history,"Demo",ObservationBundle.model_validate_json(source.read_bytes()))
        if "--pilot" in sys.argv:
            simulate_owned_updates(history)
        if "--practice" in sys.argv:
            from seo_analysis.ui.studio import practice_app
            app = practice_app(Path(d)/"practice",Path(__file__).parent,port)
        else:
            app = create_studio(ws,port)
        server=uvicorn.Server(uvicorn.Config(app,log_level="error"))
        thread=Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                sleep(.1)
            if not server.started:
                raise RuntimeError("Sherlock did not start.")
            driver=Path(playwright.__file__).parent/"driver/package"
            subprocess.run(["node",str(Path(__file__).with_suffix(".cjs")),str(driver),str(port),*sys.argv[1:]],
                           check=True,timeout=420,env=dict(os.environ,TEMP=d,TMP=d))
            if "--review" in sys.argv:
                verify_downloads()
        finally:
            server.should_exit=True
            thread.join(5)


if __name__=="__main__":
    main()
