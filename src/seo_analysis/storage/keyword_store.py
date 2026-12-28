"""Persistent project keyword lists and tracking campaign memberships."""
import csv
from datetime import date
from io import StringIO
import re
from urllib.parse import urlsplit

from seo_analysis.analysis.fa_text import normalize
from seo_analysis.core.network import HttpOrigin


def text(value, label, limit=120):
    value = value.strip()
    if not value or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError(f"Enter a {label} of up to {limit} characters.")
    return value


def market(value):
    value = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}|WORLDWIDE", value):
        raise ValueError("Enter a two-letter market code or WORLDWIDE.")
    return value


def csv_terms(value, *, header=False):
    """Read one term and optional comma-separated tags per row."""
    try:
        rows = list(csv.reader(StringIO(value), strict=True))
    except csv.Error as exc:
        raise ValueError("Invalid keyword CSV.") from exc
    rows = [row for row in rows if row and any(cell.strip() for cell in row)]
    if header and rows and rows[0][0].strip().casefold() in {"keyword", "query", "term"}:
        rows = rows[1:]
    if not rows or len(rows) > 250:
        raise ValueError("Supply between 1 and 250 keywords.")
    return [(text(row[0], "keyword", 512), ", ".join(dict.fromkeys(
        text(tag, "tag", 60) for tag in row[1:] if tag.strip()))) for row in rows]


class KeywordStore:
    def __init__(self, history):
        self.history = history

    def lists(self, project, *, summaries=False):
        with self.history.transaction() as db:
            if summaries:
                return [dict(r) for r in db.execute("""
                    SELECT l.name, l.market, COUNT(m.term) AS total,
                           COUNT(NULLIF(m.tags,'')) AS tagged, COUNT(NULLIF(m.source_run,'')) AS sourced
                    FROM keyword_lists l LEFT JOIN keyword_members m
                      ON l.project=m.project AND l.name=m.list
                    WHERE l.project=? GROUP BY l.name,l.market ORDER BY l.name
                """, (project,))]
            return [dict(r) for r in db.execute(
                "SELECT name, market FROM keyword_lists WHERE project=? ORDER BY name", (project,))]

    @staticmethod
    def _list_market(db, project, name):
        row = db.execute("SELECT market FROM keyword_lists WHERE project=? AND name=?", (project, name)).fetchone()
        if row is None:
            raise ValueError("Unknown keyword list in this project.")
        return row["market"]

    def create_list(self, project, name, location, terms=(), *, source_run="", source_refs=None):
        name = text(name, "list name")
        with self.history.transaction() as db:
            if db.execute("SELECT 1 FROM keyword_lists WHERE project=? AND name=?", (project,name)).fetchone():
                raise ValueError("This list name is already in use in this project.")
            db.execute("INSERT INTO keyword_lists VALUES (?, ?, ?)", (project, name, market(location)))
            return self._insert(db, project, name, terms, source_run, source_refs or {})

    def members(self, project, name):
        with self.history.transaction() as db:
            self._list_market(db, project, name)
            return [dict(r) for r in db.execute("""
                SELECT term, tags, source_run, source_ref FROM keyword_members
                WHERE project=? AND list=? ORDER BY term
            """, (project, name))]

    def add(self, project, name, terms, *, source_run="", source_refs=None, location=None):
        source_refs = source_refs or {}
        with self.history.transaction() as db:
            list_market = self._list_market(db, project, name)
            if location is not None and list_market != location:
                raise ValueError("Choose a list with the same market as the observation.")
            return self._insert(db, project, name, terms, source_run, source_refs)

    @staticmethod
    def _insert(db, project, name, terms, source_run, source_refs):
        before = db.total_changes
        db.executemany("""INSERT INTO keyword_members VALUES (?, ?, ?, ?, ?, ?)
                          ON CONFLICT(project, list, term) DO NOTHING""",
                       [(project, name, text(term, "keyword", 512), tags, source_run, source_refs.get(term, ""))
                        for term, tags in terms])
        return db.total_changes - before

    def transfer(self, project, source, destination, terms, action):
        if source == destination:
            raise ValueError("Choose a different destination list.")
        with self.history.transaction() as db:
            source_market = self._list_market(db, project, source)
            if action != "remove" and self._list_market(db, project, destination) != source_market:
                raise ValueError("Use lists with the same market for move and copy.")
            changed = 0
            for term in dict.fromkeys(terms):
                if action in {"copy", "move"}:
                    inserted = db.execute("""INSERT INTO keyword_members
                        SELECT project, ?, term, tags, source_run, source_ref FROM keyword_members
                        WHERE project=? AND list=? AND term=? ON CONFLICT(project, list, term) DO NOTHING""",
                               (destination, project, source, term))
                    if not inserted.rowcount:
                        continue  # Keep source tags and provenance on a destination conflict.
                    changed += 1
                if action in {"remove", "move"}:
                    db.execute("DELETE FROM keyword_members WHERE project=? AND list=? AND term=?", (project, source, term))
            return changed

    def campaigns(self, project):
        with self.history.transaction() as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM tracking_campaigns WHERE project=? ORDER BY name", (project,))]

    def create_campaign(self, project, fields):
        raw = text(fields.get("host", ""), "target host", 255)
        origin = HttpOrigin.from_url("https://" + raw)
        parts = urlsplit("https://" + raw)
        if parts.path or parts.query or parts.fragment or parts.port is not None or parts.username is not None:
            raise ValueError("Use an exact hostname without a path, port or credentials.")
        day = date.fromisoformat(fields.get("start", "")).isoformat()
        device = fields.get("device")
        if device not in {"desktop", "mobile", "tablet"}:
            raise ValueError("Choose a tracked device.")
        values = (project, text(fields.get("name", ""), "campaign name"), origin.host.rstrip("."),
                  text(fields.get("engine", ""), "engine").casefold(), market(fields.get("market", "")),
                  text(fields.get("language", ""), "language").casefold(), device,
                  text(fields.get("collector", ""), "collector", 512), day)
        with self.history.transaction() as db:
            db.execute("INSERT INTO tracking_campaigns VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", values)

    def track(self, project, source, campaign, terms, active_from):
        with self.history.transaction() as db:
            config = db.execute("SELECT market, start FROM tracking_campaigns WHERE project=? AND name=?",
                                (project, campaign)).fetchone()
            source_market = self._list_market(db, project, source)
            if config is None or config["market"] != source_market:
                raise ValueError("Choose a campaign in the list's market.")
            day = date.fromisoformat(active_from or config["start"]).isoformat()
            if day < config["start"]:
                raise ValueError("Choose a date on or after the campaign start.")
            for term in terms:
                db.execute("""INSERT INTO tracked_keywords
                    SELECT project, ?, term, ? FROM keyword_members WHERE project=? AND list=? AND term=?
                    ON CONFLICT(project, campaign, term) DO NOTHING""", (campaign, day, project, source, term))
            total = db.execute("SELECT count(*) FROM tracked_keywords WHERE project=? AND campaign=?",
                               (project, campaign)).fetchone()[0]
            if total > 250:
                raise ValueError("A campaign can contain at most 250 tracked terms.")

    def tracked(self, project, campaign):
        with self.history.transaction() as db:
            return [dict(r) for r in db.execute(
                "SELECT term, active_from FROM tracked_keywords WHERE project=? AND campaign=? ORDER BY term",
                (project, campaign))]


def keyword_key(value):
    return " ".join(normalize(value).split())
