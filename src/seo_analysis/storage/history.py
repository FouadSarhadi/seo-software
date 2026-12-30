"""SQLite index over authoritative, per-run manifests and observation files."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from uuid import UUID

from filelock import FileLock, Timeout

from seo_analysis.core.artifacts import atomic_text, write_json
from seo_analysis.core.network import HttpOrigin

MIGRATIONS = [
    (
        "CREATE TABLE projects (name TEXT PRIMARY KEY)",
        """CREATE TABLE targets (project TEXT REFERENCES projects(name), name TEXT,
               kind TEXT NOT NULL, url TEXT NOT NULL, PRIMARY KEY(project, name))""",
        """CREATE TABLE runs (id TEXT PRIMARY KEY, tool TEXT NOT NULL, status TEXT NOT NULL,
               project TEXT REFERENCES projects(name), target TEXT, started TEXT NOT NULL, finished TEXT,
               coverage TEXT NOT NULL, manifest TEXT NOT NULL, FOREIGN KEY(project, target) REFERENCES targets(project, name))""",
        "CREATE INDEX runs_by_date ON runs(started DESC)",
        "CREATE INDEX runs_by_project ON runs(project, started DESC)",
        """CREATE TABLE artifacts (run_id TEXT REFERENCES runs(id), path TEXT,
               bytes INTEGER NOT NULL, PRIMARY KEY(run_id, path))""",
        """CREATE TABLE evidence (run_id TEXT REFERENCES runs(id), id TEXT, url TEXT NOT NULL,
               observed_at TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY(run_id, id))""",
    ),
    (
        """CREATE TABLE google_connections (
               project TEXT NOT NULL, service TEXT NOT NULL, property_id TEXT NOT NULL,
               property_name TEXT NOT NULL, PRIMARY KEY(project, service))""",
    ),
    ("ALTER TABLE runs ADD COLUMN archived INTEGER NOT NULL DEFAULT 0",),
    (
        """CREATE TABLE audit_workflows (
               id TEXT PRIMARY KEY, project TEXT NOT NULL, target TEXT NOT NULL, name TEXT NOT NULL,
               page_limit INTEGER NOT NULL CHECK(page_limit BETWEEN 1 AND 500),
               link_crawl INTEGER NOT NULL CHECK(link_crawl IN (0, 1)), UNIQUE(project, name),
               FOREIGN KEY(project, target) REFERENCES targets(project, name))""",
    ),
    ("CREATE TABLE pending_removals (path TEXT PRIMARY KEY)",),
    (
        """CREATE TABLE finding_reviews (
               project TEXT NOT NULL, rule TEXT NOT NULL, page_key TEXT NOT NULL,
               status TEXT NOT NULL CHECK(status IN ('open','reviewed','ignored')),
               note TEXT NOT NULL DEFAULT '', fingerprint TEXT NOT NULL,
               evidence_id TEXT, run_id TEXT, updated_at TEXT NOT NULL,
               PRIMARY KEY (project, rule, page_key))""",
    ),
    (
        """CREATE TABLE brief_items (
               project TEXT NOT NULL, query TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
               source_run TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
               PRIMARY KEY (project, query))""",
    ),
    (
        """CREATE TABLE brief_sources (
               project TEXT NOT NULL, query TEXT NOT NULL, run_id TEXT NOT NULL,
               row_ref TEXT NOT NULL DEFAULT '', added_at TEXT NOT NULL,
               PRIMARY KEY (project, query, run_id, row_ref))""",
        # Existing items keep their note and gain the source they were collected from.
        """INSERT OR IGNORE INTO brief_sources (project, query, run_id, row_ref, added_at)
           SELECT project, query, source_run, '', updated_at FROM brief_items
           WHERE source_run IS NOT NULL AND source_run <> ''""",
    ),
    (
        # One task per deciding entity: repeating a submission updates it instead of duplicating.
        """CREATE TABLE tasks (
               id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, rule TEXT NOT NULL,
               page_key TEXT NOT NULL, action TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
               note TEXT NOT NULL DEFAULT '', criterion TEXT NOT NULL DEFAULT '',
               baseline_run TEXT, baseline_fingerprint TEXT NOT NULL DEFAULT '',
               progress TEXT NOT NULL DEFAULT 'accepted', verification TEXT NOT NULL DEFAULT 'unassessed',
               verified_run TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
               UNIQUE (project, rule, page_key))""",
        """CREATE TABLE task_events (
               id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL, kind TEXT NOT NULL,
               detail TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)""",
    ),
    (
        # A manual priority is the operator's own ordering, kept apart from computed severity.
        """CREATE TABLE finding_priority (
               project TEXT NOT NULL, rule TEXT NOT NULL, page_key TEXT NOT NULL,
               priority INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL,
               PRIMARY KEY (project, rule, page_key))""",
    ),
    (
        """CREATE TABLE keyword_lists (
               project TEXT REFERENCES projects(name) ON DELETE CASCADE, name TEXT, market TEXT NOT NULL,
               PRIMARY KEY(project, name))""",
        """CREATE TABLE keyword_members (
               project TEXT, list TEXT, term TEXT, tags TEXT NOT NULL, source_run TEXT NOT NULL,
               source_ref TEXT NOT NULL, PRIMARY KEY(project, list, term),
               FOREIGN KEY(project, list) REFERENCES keyword_lists(project, name) ON DELETE CASCADE)""",
        """CREATE TABLE tracking_campaigns (
               project TEXT REFERENCES projects(name) ON DELETE CASCADE, name TEXT, host TEXT NOT NULL,
               engine TEXT NOT NULL, market TEXT NOT NULL, language TEXT NOT NULL, device TEXT NOT NULL,
               collector TEXT NOT NULL, start TEXT NOT NULL, PRIMARY KEY(project, name))""",
        """CREATE TABLE tracked_keywords (
               project TEXT, campaign TEXT, term TEXT, active_from TEXT NOT NULL,
               PRIMARY KEY(project, campaign, term),
               FOREIGN KEY(project, campaign) REFERENCES tracking_campaigns(project, name) ON DELETE CASCADE)""",
    ),
    (
        """CREATE TABLE editorial_versions (
               project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
               document TEXT NOT NULL, version INTEGER NOT NULL, saved TEXT NOT NULL,
               target TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, evidence TEXT NOT NULL,
               PRIMARY KEY(project, document, version))""",
    ),
    (
        """CREATE TABLE report_views (
            id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            report TEXT NOT NULL, name TEXT NOT NULL, params TEXT NOT NULL, interval_days INTEGER NOT NULL,
            due TEXT NOT NULL, last_file TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
            UNIQUE(project,report,name))""",
    ),
    (
        """CREATE TABLE content_plans (
            project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            plan TEXT NOT NULL, version INTEGER NOT NULL, name TEXT NOT NULL,
            dataset TEXT NOT NULL, scope TEXT NOT NULL, pages TEXT NOT NULL, saved TEXT NOT NULL,
            PRIMARY KEY(project,plan,version))""",
        """CREATE TABLE topic_favorites (
            project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            source TEXT NOT NULL, item TEXT NOT NULL, phrase TEXT NOT NULL,
            PRIMARY KEY(project,source,item))""",
    ),
    ("ALTER TABLE tasks ADD COLUMN review_context TEXT NOT NULL DEFAULT ''",),
    (
        """CREATE TABLE studio_refresh (
            project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            service TEXT NOT NULL, property_id TEXT NOT NULL, settings TEXT NOT NULL,
            cadence INTEGER NOT NULL CHECK(cadence IN (1,7)), next_day TEXT NOT NULL,
            PRIMARY KEY(project,service),
            FOREIGN KEY(project,service) REFERENCES google_connections(project,service) ON DELETE CASCADE)""",
        """CREATE TRIGGER studio_refresh_rebind AFTER UPDATE ON google_connections
            BEGIN DELETE FROM studio_refresh WHERE project=OLD.project AND service=OLD.service; END""",
        """CREATE TABLE studio_refresh_runs (
            id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            service TEXT NOT NULL, property_id TEXT NOT NULL, settings TEXT NOT NULL,
            started TEXT NOT NULL, finished TEXT, state TEXT NOT NULL, reason TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0, reused INTEGER NOT NULL DEFAULT 0,
            total INTEGER NOT NULL, result TEXT, message TEXT)""",
        "CREATE INDEX studio_refresh_project ON studio_refresh_runs(project,service,started DESC)",
    ),
    (
        """CREATE TABLE expanded_audit_workflows (
               id TEXT PRIMARY KEY, project TEXT NOT NULL, target TEXT NOT NULL, name TEXT NOT NULL,
               page_limit INTEGER NOT NULL CHECK(page_limit >= 1),
               link_crawl INTEGER NOT NULL CHECK(link_crawl IN (0, 1)), UNIQUE(project, name),
               FOREIGN KEY(project, target) REFERENCES targets(project, name))""",
        """INSERT INTO expanded_audit_workflows
           SELECT id, project, target, name, page_limit, link_crawl FROM audit_workflows""",
        "DROP TABLE audit_workflows",
        "ALTER TABLE expanded_audit_workflows RENAME TO audit_workflows",
    ),
    (
        """CREATE TABLE business_preferences (
            project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            phrase TEXT NOT NULL, preference TEXT NOT NULL,
            PRIMARY KEY (project, phrase))""",
    ),
]


def workspace_access_error(error: BaseException) -> bool:
    if isinstance(error, PermissionError):
        return True
    code = getattr(error, "sqlite_errorcode", 0) & 0xff
    return isinstance(error, sqlite3.OperationalError) and code in (sqlite3.SQLITE_READONLY, sqlite3.SQLITE_CANTOPEN)


class History:
    def __init__(self, workspace):
        self.workspace = workspace
        self.path = workspace.data_dir / "history.sqlite3"

    def run_storage_lock(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return FileLock(str(self.path.parent / ".run-storage.lock"), timeout=20)

    def check_writable(self):
        with self.transaction() as db:
            # SQLite can read an existing schema even when it cannot write to it.
            db.execute("UPDATE projects SET name = name WHERE 0")
        self.workspace.runs_dir.mkdir(exist_ok=True)
        for directory in (self.workspace.data_dir, self.workspace.runs_dir):
            with TemporaryDirectory(prefix=".write-check-", dir=directory):
                pass

    def check_reset_complete(self):
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM pending_removals WHERE path IN ('decisions.jsonl', 'sheets-publications')").fetchone():
                raise ValueError("Finish pending cleanup under History → Manage saved data first.")

    @contextmanager
    def transaction(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=20)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise ValueError("History was created by a newer application.")
            for number, migration in enumerate(MIGRATIONS[version:], version + 1):
                for statement in migration:
                    db.execute(statement)
                db.execute(f"PRAGMA user_version={number}")
            yield db
            db.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError("Name already in use or referenced project/target does not exist.") from exc
        finally:
            db.close()

    def add_project(self, name, *, website="", search_defaults=None):
        if not name.strip():
            raise ValueError("Project name is empty.")
        if website:
            HttpOrigin.from_url(website)
        with self.transaction() as db:
            db.execute("INSERT INTO projects VALUES (?)", (name,))
            if website:
                db.execute("INSERT INTO targets VALUES (?, 'Website', 'website', ?)", (name, website))

            if search_defaults:
                self.store_search_defaults(db,name,search_defaults)

    @staticmethod
    def store_search_defaults(db,project,settings):
        market,language = settings[:2]
        if not (market.isascii() and market.isalpha() and len(market)==2
                and language.isascii() and language.isalpha() and 2<=len(language)<=3):
            raise ValueError("Use a two-letter market and a language code.")
        db.execute("""CREATE TABLE IF NOT EXISTS studio_search_defaults (
            project TEXT PRIMARY KEY REFERENCES projects(name) ON DELETE CASCADE ON UPDATE CASCADE,
            market TEXT NOT NULL, language TEXT NOT NULL, device TEXT NOT NULL)""")
        db.execute("INSERT OR REPLACE INTO studio_search_defaults VALUES (?,?,?,?)",
                   (project,market.upper(),language.lower(),"all"))

    def search_defaults(self,project):
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='studio_search_defaults'").fetchone():
                row=db.execute("SELECT project,market,language FROM studio_search_defaults WHERE project=?",(project,)).fetchone()
                if row:
                    return dict(row)
        return {}

    def add_target(self, project, name, kind, url):
        if not name.strip() or kind not in ("website", "sitemap"):
            raise ValueError("Use a target name and a website or sitemap URL.")
        HttpOrigin.from_url(url)
        with self.transaction() as db:
            db.execute("INSERT INTO targets VALUES (?, ?, ?, ?)", (project, name, kind, url))

    def projects(self):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("SELECT name FROM projects ORDER BY name")]

    def targets(self, project):
        with self.transaction() as db:
            return [dict(r) for r in db.execute("SELECT * FROM targets WHERE project=? ORDER BY name", (project,))]

    def selection(self, project, target):
        if project is None:
            if target is not None:
                raise ValueError("Select --project when using --target.")
            return
        with self.transaction() as db:
            if not db.execute("SELECT 1 FROM projects WHERE name=?", (project,)).fetchone():
                raise ValueError("Unknown project.")
            if target is not None:
                row = db.execute("SELECT * FROM targets WHERE project=? AND name=?", (project, target)).fetchone()
                if row is None:
                    raise ValueError("Unknown target in this project.")
                return dict(row)

    def audit_workflows(self, project=None):
        with self.transaction() as db:
            return [dict(row) for row in db.execute("""SELECT w.*, t.url FROM audit_workflows w
                JOIN targets t ON t.project=w.project AND t.name=w.target
                WHERE (? IS NULL OR w.project=?) ORDER BY w.project, w.name""", (project, project))]

    def audit_workflow(self, workflow_id):
        with self.transaction() as db:
            row = db.execute("""SELECT w.*, t.url, t.kind FROM audit_workflows w
                JOIN targets t ON t.project=w.project AND t.name=w.target WHERE w.id=?""", (workflow_id,)).fetchone()
            if row is None:
                raise ValueError("Unknown audit workflow.")
            return dict(row)

    def save_audit_workflow(self, workflow_id, project, target, name, page_limit, link_crawl, *, editing=False):
        name = name.strip()
        if not name:
            raise ValueError("Enter a workflow name.")
        if not 1 <= page_limit <= 2**63 - 1:
            raise ValueError("Enter a positive whole number of pages.")
        with self.transaction() as db:
            if not db.execute("SELECT 1 FROM targets WHERE project=? AND name=?", (project, target)).fetchone():
                raise ValueError("Choose a saved target from this project.")
            if editing:
                changed = db.execute("""UPDATE audit_workflows SET target=?, name=?, page_limit=?, link_crawl=?
                    WHERE id=? AND project=?""", (target, name, page_limit, link_crawl, workflow_id, project)).rowcount
                if not changed:
                    raise ValueError("Unknown audit workflow.")
            else:
                db.execute("INSERT INTO audit_workflows VALUES (?, ?, ?, ?, ?, ?)",
                           (workflow_id, project, target, name, page_limit, link_crawl))

    def google_connection(self, project, service):
        with self.transaction() as db:
            selected = db.execute("SELECT property_id, property_name FROM google_connections WHERE project=? AND service=?",
                                  (project or "", service)).fetchone()
            return dict(selected) if selected else None

    def set_google_connection(self, project, service, property_id, property_name):
        with self.transaction() as db:
            db.execute("""INSERT INTO google_connections VALUES (?, ?, ?, ?)
                          ON CONFLICT(project, service) DO UPDATE SET property_id=excluded.property_id,
                          property_name=excluded.property_name""",
                       (project or "", service, property_id, property_name))

    def remove_google_connection(self, project, service):
        with self.transaction() as db:
            db.execute("DELETE FROM google_connections WHERE project=? AND service=?", (project or "", service))

    def save_task(self, project, rule, page_key, *, action, title="", note="", criterion="",
                  baseline_run="", baseline_fingerprint="", progress="accepted", link_event=None, review_context=None):
        """Accept a suggestion as a task. Repeating the submission updates the same row.

        An empty note never overwrites a recorded one, so two operators editing concurrently
        cannot lose each other's wording.
        """
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            if link_event is not None:
                prior = db.execute("SELECT * FROM tasks WHERE project=? AND rule=? AND page_key=?",
                                   (project,rule,page_key)).fetchone()
                if prior and prior["progress"] == progress and (not note or prior["note"] == note):
                    return dict(prior)
            db.execute("""INSERT INTO tasks (project, rule, page_key, action, title, note, criterion,
                          baseline_run, baseline_fingerprint, progress, verification, created_at, updated_at, review_context)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unassessed', ?, ?, ?)
                          ON CONFLICT(project, rule, page_key) DO UPDATE SET action=excluded.action,
                          title=excluded.title,
                          note=CASE WHEN excluded.note <> '' THEN excluded.note ELSE tasks.note END,
                          criterion=CASE WHEN excluded.criterion <> '' THEN excluded.criterion
                                         ELSE tasks.criterion END,
                          updated_at=excluded.updated_at""",
                       (project, rule, page_key, action, title, note, criterion, baseline_run,
                        baseline_fingerprint, progress, now, now, json.dumps(review_context) if review_context else ''))
            if link_event is not None:
                db.execute("UPDATE tasks SET progress=? WHERE project=? AND rule=? AND page_key=?",
                           (progress,project,rule,page_key))
            row = db.execute("SELECT * FROM tasks WHERE project=? AND rule=? AND page_key=?",
                             (project, rule, page_key)).fetchone()
            db.execute("""INSERT INTO task_events (task_id, kind, detail, created_at) VALUES (?, ?, ?, ?)""",
                       (row["id"], "link" if link_event else "accepted", link_event or f"{action} · {progress}", now))
            return dict(row)

    def tasks(self, project):
        with self.transaction() as db:
            rows = db.execute("SELECT * FROM tasks WHERE project=? ORDER BY updated_at DESC", (project,))
            return [dict(row) for row in rows]

    def task(self, project, rule, page_key):
        with self.transaction() as db:
            row = db.execute("SELECT * FROM tasks WHERE project=? AND rule=? AND page_key=?",
                             (project, rule, page_key)).fetchone()
            return dict(row) if row else None

    def task_events(self, task_id):
        with self.transaction() as db:
            rows = db.execute("SELECT * FROM task_events WHERE task_id=? ORDER BY id", (task_id,))
            return [dict(row) for row in rows]

    def set_task_progress(self, project, rule, page_key, progress, detail=""):
        """Operator progress only. Technical verification is recorded separately and never implied."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("UPDATE tasks SET progress=?, updated_at=? WHERE project=? AND rule=? AND page_key=?",
                       (progress, now, project, rule, page_key))
            row = db.execute("SELECT id FROM tasks WHERE project=? AND rule=? AND page_key=?",
                             (project, rule, page_key)).fetchone()
            if row:
                db.execute("""INSERT INTO task_events (task_id, kind, detail, created_at)
                              VALUES (?, 'progress', ?, ?)""", (row["id"], detail or progress, now))

    def set_task_verification(self, project, rule, page_key, verification, verified_run="", detail=""):
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("""UPDATE tasks SET verification=?, verified_run=?, updated_at=?
                          WHERE project=? AND rule=? AND page_key=?""",
                       (verification, verified_run, now, project, rule, page_key))
            row = db.execute("SELECT id FROM tasks WHERE project=? AND rule=? AND page_key=?",
                             (project, rule, page_key)).fetchone()
            if row:
                db.execute("""INSERT INTO task_events (task_id, kind, detail, created_at)
                              VALUES (?, 'verification', ?, ?)""",
                           (row["id"], detail or verification, now))

    def set_finding_priority(self, project, rule, page_key, priority):
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("""INSERT INTO finding_priority (project, rule, page_key, priority, updated_at)
                          VALUES (?, ?, ?, ?, ?)
                          ON CONFLICT(project, rule, page_key) DO UPDATE SET priority=excluded.priority,
                          updated_at=excluded.updated_at""", (project, rule, page_key, priority, now))

    def finding_priorities(self, project):
        with self.transaction() as db:
            rows = db.execute("SELECT rule, page_key, priority FROM finding_priority WHERE project=?",
                              (project,))
            return {(row["rule"], row["page_key"]): row["priority"] for row in rows}

    def save_finding_review(self, project, rule, page_key, *, status, note, fingerprint, evidence_id="", run_id=""):
        """Record one decision per project, rule and page. A repeated save updates the same row."""
        if status not in ("open", "reviewed", "ignored"):
            raise ValueError("Unknown review status.")
        updated = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("""INSERT INTO finding_reviews
                          (project, rule, page_key, status, note, fingerprint, evidence_id, run_id, updated_at)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                          ON CONFLICT(project, rule, page_key) DO UPDATE SET status=excluded.status,
                          note=excluded.note, fingerprint=excluded.fingerprint,
                          evidence_id=excluded.evidence_id, run_id=excluded.run_id, updated_at=excluded.updated_at""",
                       (project, rule, page_key, status, note, fingerprint, evidence_id, run_id, updated))
            row = db.execute("""SELECT * FROM finding_reviews WHERE project=? AND rule=? AND page_key=?""",
                             (project, rule, page_key)).fetchone()
            return dict(row)

    def finding_reviews(self, project=None):
        with self.transaction() as db:
            rows = db.execute("""SELECT * FROM finding_reviews WHERE (? IS NULL OR project=?)
                                 ORDER BY updated_at DESC, rule, page_key""", (project, project))
            return [dict(row) for row in rows]

    def finding_review(self, project, rule, page_key):
        with self.transaction() as db:
            row = db.execute("""SELECT * FROM finding_reviews WHERE project=? AND rule=? AND page_key=?""",
                             (project, rule, page_key)).fetchone()
            return dict(row) if row else None

    def add_brief_item(self, project, query, *, note="", source_run=""):
        """Collect one query into the project's brief. Adding the same query again updates it."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("""INSERT INTO brief_items (project, query, note, source_run, created_at, updated_at)
                          VALUES (?, ?, ?, ?, ?, ?)
                          ON CONFLICT(project, query) DO UPDATE SET note=excluded.note,
                          source_run=excluded.source_run, updated_at=excluded.updated_at""",
                       (project, query, note, source_run, now, now))
            row = db.execute("SELECT * FROM brief_items WHERE project=? AND query=?", (project, query)).fetchone()
            return dict(row)

    def collect_brief_item(self, project, query, *, note="", source_run="", row_ref=""):
        """Collect a query: create it once, record where it came from, never overwrite an edited note."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("""INSERT INTO brief_items (project, query, note, source_run, created_at, updated_at)
                          VALUES (?, ?, ?, ?, ?, ?)
                          ON CONFLICT(project, query) DO UPDATE SET updated_at=excluded.updated_at""",
                       (project, query, note, source_run, now, now))
            if source_run:
                db.execute("""INSERT OR IGNORE INTO brief_sources (project, query, run_id, row_ref, added_at)
                              VALUES (?, ?, ?, ?, ?)""", (project, query, source_run, row_ref or "", now))
            row = db.execute("SELECT * FROM brief_items WHERE project=? AND query=?", (project, query)).fetchone()
            return dict(row)

    def set_brief_note(self, project, query, note):
        """Edit the human decision, leaving the collected sources untouched."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as db:
            db.execute("UPDATE brief_items SET note=?, updated_at=? WHERE project=? AND query=?",
                       (note, now, project, query))

    def brief_sources(self, project, query=None):
        with self.transaction() as db:
            rows = db.execute("""SELECT * FROM brief_sources WHERE project=? AND (? IS NULL OR query=?)
                                 ORDER BY added_at, run_id, row_ref""", (project, query, query))
            return [dict(row) for row in rows]

    def remove_brief_source(self, project, query, run_id, row_ref=""):
        with self.transaction() as db:
            db.execute("""DELETE FROM brief_sources WHERE project=? AND query=? AND run_id=? AND row_ref=?""",
                       (project, query, run_id, row_ref or ""))

    def brief_items(self, project):
        with self.transaction() as db:
            rows = db.execute("""SELECT * FROM brief_items WHERE project=?
                                 ORDER BY updated_at DESC, query""", (project,))
            return [dict(row) for row in rows]

    def latest_audit(self, project, target=None):
        """The newest finished audit for this project and target, ignoring unrelated runs."""
        with self.transaction() as db:
            row = db.execute("""SELECT manifest FROM runs WHERE project=? AND tool=? AND finished IS NOT NULL
                                AND (? IS NULL OR target IS ?)
                                ORDER BY started DESC, id LIMIT 1""",
                             (project, "seo.audit", target, target)).fetchone()
            return json.loads(row["manifest"]) if row else None

    def remove_brief_item(self, project, query):
        with self.transaction() as db:
            db.execute("DELETE FROM brief_sources WHERE project=? AND query=?", (project, query))
            db.execute("DELETE FROM brief_items WHERE project=? AND query=?", (project, query))

    def index(self, directory, *, recover=False):
        with self.transaction() as db:
            record = json.loads((directory / "run.json").read_text(encoding="utf-8"))
            if record["run_id"] != directory.name:
                raise ValueError("Manifest ID and run directory differ.")
            rid = directory.name
            if db.execute("SELECT 1 FROM pending_removals WHERE path=?", ("runs/" + rid,)).fetchone():
                raise ValueError("This run was deleted and its saved files are pending cleanup.")
            if recover and record["project"] is not None:
                db.execute("INSERT OR IGNORE INTO projects VALUES (?)", (record["project"],))
                if record["saved_target"] is not None:
                    inputs = record["parameters"]
                    db.execute("INSERT OR IGNORE INTO targets VALUES (?, ?, ?, ?)",
                               (record["project"], record["saved_target"], inputs["kind"], inputs["sitemap"]))
            db.execute("""INSERT INTO runs (id, tool, status, project, target, started, finished, coverage, manifest)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                          ON CONFLICT(id) DO UPDATE SET status=excluded.status,
                          finished=excluded.finished, coverage=excluded.coverage, manifest=excluded.manifest""",
                       (rid, record["tool_id"], record["status"], record["project"], record["saved_target"],
                        record["started_at"], record["finished_at"], json.dumps(record["counts"]), json.dumps(record)))
            db.execute("DELETE FROM artifacts WHERE run_id=?", (rid,))
            db.execute("DELETE FROM evidence WHERE run_id=?", (rid,))
            for name in record["artifacts"]:
                if Path(name).name != name or not (directory / name).is_file():
                    raise ValueError("Invalid artifact name in run manifest.")
                file = directory / name
                db.execute("INSERT INTO artifacts VALUES (?, ?, ?)", (rid, name, file.stat().st_size))
            for file in sorted((directory / "observations").glob("page-*.json")):
                item = json.loads(file.read_text(encoding="utf-8"))
                db.execute("INSERT INTO evidence VALUES (?, ?, ?, ?, ?)",
                           (rid, item["evidence_id"], item["url"], item["observed_at"], "observations/" + file.name))

    def provider_runs(self, project, bundle_tool, discovery_tool):
        """Read only active project manifests, without loading every run's evidence."""
        with self.transaction() as db:
            rows = db.execute("""SELECT id, tool, manifest FROM runs
                                 WHERE project=? AND archived=0 AND status='succeeded' AND tool IN (?,?)
                                 ORDER BY started DESC, id""", (project, bundle_tool, discovery_tool))
            return [json.loads(row["manifest"]) | {"id": row["id"], "tool": row["tool"]} for row in rows]

    def list_runs(self, project=None, *, limit=-1, offset=0, archived=None):
        with self.transaction() as db:
            rows = db.execute("""SELECT id, tool, status, project, target, started, finished, coverage FROM runs
                                 WHERE (? IS NULL OR project=?) AND (? IS NULL OR archived=?)
                                 ORDER BY started DESC, id LIMIT ? OFFSET ?""", (project, project, archived, archived, limit, offset))
            return [dict(row) | {"coverage": json.loads(row["coverage"])} for row in rows]

    def set_archived(self, run_id, archived):
        with self.transaction() as db:
            if not db.execute("UPDATE runs SET archived=? WHERE id=?", (archived, run_id)).rowcount:
                raise ValueError("Unknown run ID.")

    def runs_with_artifact(self, name):
        with self.transaction() as db:
            rows = db.execute("""SELECT manifest, archived FROM runs WHERE finished IS NOT NULL
                                 AND EXISTS (SELECT 1 FROM artifacts WHERE run_id=runs.id AND path=?)
                                 ORDER BY started DESC, id""", (name,))
            return [json.loads(row["manifest"]) | {"archived": bool(row["archived"])} for row in rows]

    def show(self, run_id):
        if UUID(run_id).hex != run_id:
            raise ValueError("Invalid run ID.")
        with self.transaction() as db:
            row = db.execute("SELECT manifest FROM runs WHERE id=?", (run_id,)).fetchone()
            if row is None:
                raise ValueError("Unknown run ID.")
            artifacts = [dict(r) for r in db.execute("SELECT path, bytes FROM artifacts WHERE run_id=? ORDER BY path", (run_id,))]
            evidence = [dict(r) for r in db.execute("SELECT id,url,observed_at,path FROM evidence WHERE run_id=? ORDER BY id", (run_id,))]
            directory = self.workspace.runs_dir / run_id
            manifest = json.loads(row["manifest"])
            return dict(manifest=manifest, directory=str(directory), artifacts=artifacts, evidence=evidence)

    def reindex(self):
        with self.run_storage_lock():
            return self._reindex()

    def _reindex(self):
        from seo_analysis.app.runner import timestamp
        stats = {"indexed": 0, "active": 0, "recovered": 0, "errors": []}
        with self.transaction() as db:
            pending = {row["path"] for row in db.execute("SELECT path FROM pending_removals")}
        for path in sorted(self.workspace.runs_dir.glob("*/run.json")):
            directory = path.parent
            if "runs/" + directory.name in pending:
                continue
            try:
                with FileLock(str(directory / ".active.lock"), timeout=0):
                    manifest = json.loads(path.read_text(encoding="utf-8"))
                    if manifest["status"] == "running":
                        observations = sorted((directory / "observations").glob("page-*.json"))
                        if observations:
                            with atomic_text(directory / "snapshot.jsonl") as stream:
                                for item in observations:
                                    row = json.loads(item.read_text(encoding="utf-8"))
                                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                        manifest.update(status="partial" if observations else "failed", finished_at=timestamp(),
                                        counts={"observed": len(observations)}, artifacts=sorted(
                                            f.name for f in directory.iterdir() if f.is_file() and f != path and not f.name.startswith(".")))
                        manifest["warnings"].append("Process ended before finalization. Coverage is incomplete.")
                        write_json(path, manifest)
                        stats["recovered"] += 1
                    self.index(directory, recover=True)
                    stats["indexed"] += 1
            except Timeout:
                stats["active"] += 1
            except (OSError, ValueError, KeyError) as exc:
                stats["errors"].append(f"{directory.name}: {exc}")
        return stats
