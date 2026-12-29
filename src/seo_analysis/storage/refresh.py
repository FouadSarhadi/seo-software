"""Persist opt-in source refresh settings and bounded, non-secret run receipts."""
from datetime import date, timedelta
from hashlib import sha256
import json
from uuid import uuid4

from filelock import FileLock, Timeout


class RefreshStore:
    def __init__(self, history):
        self.history = history

    def project_lock(self, project):
        key = sha256(project.encode()).hexdigest()[:32]
        return FileLock(self.history.path.parent / f".refresh-{key}.lock",timeout=0,thread_local=False)

    def recover(self):
        """A missing OS lock distinguishes abandoned runs from another Sherlock process."""
        if not self.history.path.exists():
            return
        with self.history.transaction() as db:
            projects = [r[0] for r in db.execute(
                "SELECT DISTINCT project FROM studio_refresh_runs WHERE state='running'")]
        for project in projects:
            try:
                with self.project_lock(project):
                    self.interrupt(project)
            except Timeout:
                continue

    def interrupt(self, project):
        with self.history.transaction() as db:
            db.execute("""UPDATE studio_refresh_runs SET state='interrupted',
                message='Sherlock closed during the update. Resume to reuse completed days.'
                WHERE project=? AND state='running'""",(project,))

    @staticmethod
    def _binding(db,project,service,prop):
        row = db.execute("SELECT property_id FROM google_connections WHERE project=? AND service=?",
                         (project,service)).fetchone()
        if not row or row[0]!=prop:
            raise ValueError("Connection changed. Check the property again.")

    def configure(self, project, service, prop, cadence, today, attempt=""):
        if cadence not in (0,1,7):
            raise ValueError("Choose daily, weekly or off.")
        with self.history.transaction() as db:
            self._binding(db,project,service,prop)
            if not cadence:
                db.execute("DELETE FROM studio_refresh WHERE project=? AND service=?",(project,service))
                return
            last = db.execute("""SELECT s.settings FROM studio_refresh_runs s
                JOIN runs r ON r.id=s.result AND r.project=s.project
                WHERE s.id=? AND s.project=? AND s.service=? AND s.property_id=?
                AND s.state='ready' AND r.archived=0 AND r.status='succeeded'""",
                (attempt,project,service,prop)).fetchone()
            if not last:
                raise ValueError("Complete a manual sync for this property before enabling refresh.")
            prefs = json.loads(last[0])
            # Only GA4 needs the original reporting scope. The rolling period is computed on demand.
            settings = {k:prefs[k] for k in ("origin","channel","stream") if k in prefs}
            db.execute("""INSERT OR REPLACE INTO studio_refresh
                (project,service,property_id,settings,cadence,next_day) VALUES (?,?,?,?,?,?)""",
                (project,service,prop,json.dumps(settings),cadence,(today+timedelta(days=cadence)).isoformat()))

    def due(self, today):
        if not self.history.path.exists():
            return []
        with self.history.transaction() as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM studio_refresh WHERE next_day<=? ORDER BY next_day,project,service",
                (today.isoformat(),))]

    def begin(self, project, service, settings, reason, now, scheduled=None):
        with self.history.transaction() as db:
            self._binding(db,project,service,settings["binding"])
            if scheduled:
                # The settings may have been edited between reading the queue and obtaining the lock.
                updated = db.execute("""UPDATE studio_refresh SET next_day=?
                    WHERE project=? AND service=? AND property_id=? AND cadence=? AND next_day=? AND settings=?""",
                    ((now.date()+timedelta(days=scheduled["cadence"])).isoformat(),project,service,
                     settings["binding"],scheduled["cadence"],scheduled["next_day"],scheduled["settings"]))
                if not updated.rowcount:
                    raise ValueError("The scheduled refresh has changed.")
            days = (date.fromisoformat(settings["end"])-date.fromisoformat(settings["start"])).days+1
            job = dict(id=uuid4().hex, project=project,service=service,binding=settings["binding"],
                       settings=settings,started=now.isoformat(),state="running",reason=reason,
                       completed=0,reused=0,total=days*(4 if service=="gsc" else 1))
            db.execute("""INSERT INTO studio_refresh_runs
                (id,project,service,property_id,settings,started,state,reason,total)
                VALUES (:id,:project,:service,:binding,:settings,:started,:state,:reason,:total)""",
                job | {"settings":json.dumps(settings)})
            # Trimming receipts never removes source snapshots or daily observations.
            db.execute("""DELETE FROM studio_refresh_runs WHERE project=? AND service=? AND id IN (
                SELECT id FROM studio_refresh_runs WHERE project=? AND service=? AND state<>'running'
                ORDER BY started DESC,rowid DESC LIMIT -1 OFFSET 29)""",(project,service,project,service))
            return job

    def finish(self, job):
        with self.history.transaction() as db:
            db.execute("""UPDATE studio_refresh_runs SET finished=:finished, state=:state,
                completed=:completed, reused=:reused, result=:result, message=:message
                WHERE id=:id AND project=:project AND state='running'""",
                {"result":None,"message":None} | job)

    def activity(self, project, service):
        with self.history.transaction() as db:
            plan = db.execute("""SELECT * FROM studio_refresh WHERE project=? AND service=?""",
                              (project,service)).fetchone()
            rows = db.execute("""SELECT s.*, r.id AS available FROM studio_refresh_runs s
                JOIN google_connections g ON g.project=s.project AND g.service=s.service AND g.property_id=s.property_id
                LEFT JOIN runs r ON r.id=s.result AND r.project=s.project AND r.archived=0
                WHERE s.project=? AND s.service=? ORDER BY s.started DESC,s.rowid DESC""",(project,service))
            attempts = [dict(r) | {"settings":json.loads(r["settings"])} for r in rows]
        last = next((r for r in attempts if r["state"]=="ready" and r["available"]),None)
        return dict(schedule=dict(plan) | {"settings":json.loads(plan["settings"])} if plan else None,
                    attempts=attempts[:5], latest=attempts[0] if attempts else None, success=last)

    def retry_fields(self, project, service, attempt):
        recent = self.activity(project,service)["latest"]
        if not recent or recent["id"]!=attempt or recent["state"] not in (
                "failed","interrupted","stopped","partial"):
            raise ValueError("Choose the latest incomplete update for this project and property.")
        # A retry normally reuses successful daily requests. Failed or partial days are never cached.
        return {k:v for k,v in recent["settings"].items() if k!="refresh"}
