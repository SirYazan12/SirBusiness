"""Per-model rolling limits. Store counters and timestamps only."""

import math
import sqlite3
import time
from contextlib import closing
from email.utils import parsedate_to_datetime

from .store import ROOT

HYDROGEN = "gemini-4-hydrogen"
FLASH = "gemini-3.5-flash-lite"
LIMITS = {HYDROGEN: (5, 20, 250000), FLASH: (15, 500, 250000)}
PATH = ROOT / "data/ai/free-requests.sqlite3"


def retry_seconds(value):
    try:
        seconds = (
            int(value)
            if value.isdecimal()
            else math.ceil(parsedate_to_datetime(value).timestamp() - time.time())
        )
    except (TypeError, ValueError, OverflowError, AttributeError, OSError):
        return 60
    return max(1, min(seconds, 86400))


def meter(model, *, reserve=False, tokens=0, path=None, now=None):
    """Reserve atomically before I/O. Migrated unlabelled rows age out in 24 h."""
    stamp = time.time() if now is None else now
    minute, day, tpm = LIMITS.get(model, (0, 0, 0))
    try:
        with closing(sqlite3.connect(path or PATH, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS requests(stamp INTEGER NOT NULL)")
            if "model" not in {r[1] for r in db.execute("pragma table_info(requests)")}:
                db.execute("ALTER TABLE requests ADD COLUMN model TEXT")
                db.execute("ALTER TABLE requests ADD COLUMN tokens INTEGER DEFAULT 0")
            db.execute(
                "CREATE TABLE IF NOT EXISTS pauses(model TEXT PRIMARY KEY, until REAL)"
            )
            db.execute("DELETE FROM requests WHERE stamp<=?", (stamp - 86400,))
            used, recent, spent = db.execute(
                """SELECT count(*),count(case when stamp>? then 1 end),
                coalesce(sum(case when stamp>? then tokens end),0)
                FROM requests WHERE model=? OR model IS NULL""",
                (stamp - 60, stamp - 60, model),
            ).fetchone()
            until = db.execute(
                "select until from pauses where model=?", (model,)
            ).fetchone()
            wait = max(0, int(until[0] - stamp + 0.999)) if until else 0
            left = max(0, day - used)
            available = max(0, min(minute - recent, left))
            budget = max(0, tpm - spent)
            if wait or tokens < 0 or not budget or budget < tokens:
                available = 0
            ticket = None
            if reserve and available:
                row = db.execute(
                    "insert into requests(stamp,model,tokens) values (?,?,?)",
                    (stamp, model, tokens),
                )
                ticket = (row.lastrowid, stamp, model)
            return available, left, budget, wait, ticket
    except sqlite3.Error:
        return 0, 0, 0, 0, None


def settle(ticket, measured=None, delay=0, path=None):
    if not ticket:
        return
    try:
        with closing(sqlite3.connect(path or PATH, timeout=2)) as db, db:
            if type(measured) is int and 0 <= measured < 2**31:
                db.execute(
                    "update requests set tokens=? where rowid=? and stamp=? and model=?",
                    (measured, *ticket),
                )
            if delay:
                db.execute(
                    "insert into pauses values (?,?) on conflict(model) do update set until=max(until,excluded.until)",
                    (ticket[2], time.time() + delay),
                )
    except sqlite3.Error:
        pass  # keep the conservative reservation


def capacity(*, model=FLASH, **kwargs):
    return meter(model, **kwargs)[:2]
