"""Report-local bookmarks and opt-in CSV jobs. Only local reader functions run."""
from datetime import datetime, timedelta, timezone
import json
from threading import Event, Lock, Thread
from uuid import uuid4

from fastapi import HTTPException


def utcnow():
    return datetime.now(timezone.utc)


class Exports:
    def __init__(self, history, reader):
        self.history = history
        self.reader = reader
        self.root = history.workspace.export_dir / "scheduled"
        self.stop_event = Event()
        self.lock = Lock()

    def start(self):
        self.stop_event.clear()
        self.worker = Thread(target=self.loop,daemon=True)
        self.worker.start()

    def stop(self):
        self.stop_event.set()
        self.worker.join(timeout=5)

    def loop(self):
        while not self.stop_event.wait(30):
            self.tick()

    def views(self, project, report):
        with self.history.transaction() as db:
            return [dict(row) | {"params":json.loads(row["params"])} for row in db.execute(
                "SELECT * FROM report_views WHERE project=? AND report=? ORDER BY name",(project,report))]

    def save(self, project, report, name, params, days):
        if not name.strip() or len(name)>80 or days not in (0,1,7):
            raise ValueError("Choose a view name and valid interval.")
        with self.history.transaction() as db:
            db.execute("""INSERT INTO report_views(id,project,report,name,params,interval_days,due)
                       VALUES (?,?,?,?,?,?,?)""",(uuid4().hex,project,report,name.strip(),
                       json.dumps(params),days,utcnow().isoformat() if days else ""))

    def remove(self, project, report, key):
        with self.history.transaction() as db:
            db.execute("DELETE FROM report_views WHERE id=? AND project=? AND report=?",(key,project,report))

    def tick(self, now=None):
        now = now or utcnow()
        with self.lock:
            with self.history.transaction() as db:
                jobs = [dict(r) for r in db.execute(
                    "SELECT * FROM report_views WHERE interval_days>0 AND due<=?",(now.isoformat(),))]
            for job in jobs:
                try:
                    csv = self.reader(job["project"],job["report"],json.loads(job["params"]))
                    self.root.mkdir(parents=True,exist_ok=True)
                    if self.root.is_symlink() or self.root.is_junction():
                        raise ValueError("Invalid export directory.")
                    filename = job["id"]+"-"+now.strftime("%Y%m%dT%H%M%S%fZ")+".csv"
                    with (self.root/filename).open("xb") as file:
                        file.write(csv)
                    error = ""
                except (ValueError,OSError,HTTPException,KeyError):
                    filename = job["last_file"]
                    error = "Export failed. Check source availability and folder permissions."
                with self.history.transaction() as db:
                    db.execute("UPDATE report_views SET last_file=?,error=?,due=? WHERE id=?",
                               (filename,error,(now+timedelta(days=job["interval_days"])).isoformat(),job["id"]))
