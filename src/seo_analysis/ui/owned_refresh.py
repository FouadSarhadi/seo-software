"""User-initiated Google updates and opt-in recurring refresh while Sherlock is open."""
from datetime import date, datetime, timedelta, timezone
import json
import logging
import sqlite3
from threading import Event, Lock, Thread
from urllib.parse import urlsplit

from filelock import Timeout

from seo_analysis.core.network import HttpOrigin
from seo_analysis.research.owned import contains
from seo_analysis.storage.refresh import RefreshStore
from seo_analysis.ui.owned_sync import collect, reporting_end


class UpdateBusy(ValueError):
    """The project is already being collected here or by a second local process."""


def utc_now():
    return datetime.now(timezone.utc)


def settings_for(service, fields, now):
    """Allow only public project scope. Never persist tokens, OAuth files or the submitted form."""
    if service not in ("gsc","ga4") or not fields.get("binding"):
        raise ValueError("Choose a connected Google service and property.")
    try:
        start, end = (date.fromisoformat(fields.get(k,"")) for k in ("start","end"))
    except (ValueError,TypeError):
        raise ValueError("Choose a start and end date.") from None
    if not 0 <= (end-start).days < 90 or end > now.date():
        raise ValueError("Choose 1–90 days ending no later than today.")
    settings = dict(start=start.isoformat(),end=end.isoformat(),binding=fields["binding"])
    if fields.get("refresh"):
        settings["refresh"]="1"
    if service=="ga4":
        origin = fields.get("origin","").strip()
        if origin:
            HttpOrigin.from_url(origin)
            if urlsplit(origin).path not in ("","/") or "?" in origin or "#" in origin or len(origin)>2048:
                raise ValueError("Use a landing origin without a path, query or fragment.")
        stream = fields.get("stream","").strip()
        if stream and (not stream.isascii() or not stream.isdecimal() or len(stream)>30):
            raise ValueError("Use the numeric GA4 web stream ID.")
        channel = fields.get("channel","google")
        if channel not in ("google","organic","all"):
            raise ValueError("Choose a valid session scope.")
        settings.update(origin=origin,stream=stream,channel=channel)
    return settings


class OwnedRefresh:
    """One running collection per project. Missed intervals collapse into one current window."""

    def __init__(self, history, clock=utc_now) -> None:
        self.history = history
        self.store = RefreshStore(history)
        self.clock = clock
        self.jobs: dict[str,dict] = {}
        self.guard = Lock()
        self.stopping = Event()
        self.workers: set[Thread] = set()
        self.poller: Thread | None = None

    def start(self):
        self.stopping.clear()
        self.store.recover()
        self.poller = Thread(target=self.loop,daemon=True,name="source-refresh")
        self.poller.start()

    def stop(self):
        self.stopping.set()
        if self.poller:
            self.poller.join(timeout=5)
        with self.guard:
            for job in self.jobs.values():
                if job["state"]=="running":
                    job["stop"]=True
            workers = list(self.workers)
        for worker in workers:
            worker.join(timeout=5)

    def loop(self):
        while not self.stopping.is_set():
            try:
                self.tick()
            except (OSError, sqlite3.Error):
                logging.getLogger(__name__).warning("Could not read the Sherlock refresh queue. Will retry.")
            if self.stopping.wait(60):
                return

    def validate_site(self, project, service, prop, settings):
        targets = self.history.targets(project)
        if service=="gsc":
            matched = any(contains(prop,t["url"]) for t in targets)
        else:
            origin = settings.get("origin")
            matched = bool(origin and any(HttpOrigin.from_url(origin).allows(t["url"]) for t in targets))
        if not matched:
            raise ValueError("Recurring updates require a matching project website and property or GA4 origin.")

    def status(self, project, service):
        activity = self.store.activity(project,service)
        last = activity["success"]
        if last:
            try:
                self.validate_site(project,service,last["property_id"],last["settings"])
            except ValueError as exc:
                activity["blocked"] = str(exc)
        return activity

    def configure(self, project, service, prop, cadence, attempt):
        if service not in ("gsc","ga4"):
            raise ValueError("Unknown source.")
        if cadence:
            success = self.store.activity(project,service)["success"]
            if not success or success["id"]!=attempt:
                raise ValueError("Use the last completed update for this property.")
            self.validate_site(project,service,prop,success["settings"])
        self.store.configure(project,service,prop,cadence,self.clock().date(),attempt)

    def tick(self):
        now = self.clock()
        for plan in self.store.due(now.date()):
            # Pace the catch-up after startup. User requests take priority.
            with self.guard:
                if self.stopping.is_set() or any(j["state"]=="running" for j in self.jobs.values()):
                    return
            project,service,prop = plan["project"],plan["service"],plan["property_id"]
            end = reporting_end(now)
            fields = json.loads(plan["settings"]) | dict(binding=prop,
                        start=(end-timedelta(days=55)).isoformat(),end=end.isoformat())
            try:
                self.validate_site(project,service,prop,fields)
            except ValueError:
                self.store.configure(project,service,prop,0,now.date())
                continue
            try:
                self.submit(project,service,fields,scheduled=plan)
                return
            except ValueError:
                continue

    def cancel(self, project, service, attempt):
        with self.guard:
            job = self.jobs.get(project)
            if not job or job["state"]!="running" or job["service"]!=service or job["id"]!=attempt:
                raise UpdateBusy("That update is no longer active. Reopen this project.")
            job["stop"] = True

    def submit(self, project, service, fields, *, scheduled=None):
        now = self.clock()
        with self.guard:
            if self.stopping.is_set() or self.jobs.get(project,{}).get("state")=="running":
                raise UpdateBusy("An update is already running. Check this project's progress.")
            lock = self.store.project_lock(project)
            try:
                lock.acquire()
            except Timeout:
                raise UpdateBusy("This project is updating in another Sherlock window.") from None
            try:
                self.store.interrupt(project)
                reason = "scheduled" if scheduled else "manual"
                if fields.get("retry"):
                    fields = self.store.retry_fields(project,service,fields["retry"])
                    reason = "retry"
                settings = settings_for(service,fields,now)
                job = self.store.begin(project,service,settings,reason,now,scheduled)
                self.jobs[project] = job
                def run():
                    try:
                        self.work(job)
                    finally:
                        lock.release()
                        with self.guard:
                            self.workers.discard(worker)
                worker = Thread(target=run,daemon=True,name="owned-source")
                self.workers.add(worker)
                try:
                    worker.start()
                except RuntimeError:
                    self.workers.discard(worker)
                    job.update(state="failed",finished=self.clock().isoformat(),
                               message="The worker could not start. Reopen Sherlock and retry.")
                    self.store.finish(job)
                    raise
                return job
            except BaseException:
                lock.release()
                raise

    def work(self, job):
        try:
            result = collect(self.history,job["project"],job["service"],job["settings"],job)
            params = self.history.show(result)["manifest"]["parameters"]
            if params.get("partial"):
                changes = dict(state="partial",result=result,
                               message="Limited coverage. Inspect this result or retry missing days.")
            else:
                changes = dict(state="ready",result=result)
        except Exception as exc:
            # Raw connector exceptions may contain a private path or remote response. Persist only guidance.
            message = "Update interrupted. Check the connection and retry to reuse completed days."
            if job.get("stop"):
                message = "Stopped after the current request. Resume to reuse completed days."
            elif isinstance(exc,ValueError):
                if str(exc).startswith(("Property changed","Connection changed")):
                    message = "Property changed during collection. Reopen the project and check its connection."
                elif str(exc).startswith("No measurements"):
                    message = "No measurements returned. Check the selected dates and property."
                elif str(exc).startswith("GA4 reporting time"):
                    message = "GA4 reporting time zone changed. Check the property before retrying."
            changes = dict(state="stopped" if job.get("stop") else "failed",message=message)
        changes["finished"] = self.clock().isoformat()
        try:
            self.store.finish(job | changes)
        finally:
            job.update(changes)
