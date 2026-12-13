"""Run from the SR root after installing the browser extra, Node and Edge."""
import os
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


def main():
    with TemporaryDirectory() as d, socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
        ws=studio_workspace(Path(d))
        history=History(ws)
        history.add_project("Demo")
        source=Path("docs/seo-workspace/example-competition.json")
        save_bundle(history,"Demo",ObservationBundle.model_validate_json(source.read_bytes()))
        server=uvicorn.Server(uvicorn.Config(create_studio(ws,port),log_level="error"))
        thread=Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                sleep(.1)
            if not server.started:
                raise RuntimeError("Studio did not start.")
            driver=Path(playwright.__file__).parent/"driver/package"
            subprocess.run(["node",str(Path(__file__).with_suffix(".cjs")),str(driver),str(port)],
                           check=True,timeout=240,env=dict(os.environ,TEMP=d,TMP=d))
        finally:
            server.should_exit=True
            thread.join(5)


if __name__=="__main__":
    main()
