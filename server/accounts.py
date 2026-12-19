"""Local-only alias accounts on synthetic books. No billing or external identity provider."""

import hashlib
import hmac
import secrets
import threading
import time
from contextlib import contextmanager
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field, SecretStr

from . import generation, local_model, store

router = APIRouter(prefix="/api/local")
COOKIE = "sb_local"
_slots = threading.BoundedSemaphore(2)


class Credentials(store.Model):
    alias: str = Field(pattern=r"^[a-zA-Z0-9_]{3,28}$")
    password: SecretStr = Field(min_length=12, max_length=128)


class Workspace(store.Model):
    name: str = Field(min_length=1, max_length=60)
    currency: Literal["SAR", "AED", "USD", "EUR"] = "SAR"


class Invite(store.Model):
    business: int
    alias: str
    role: Literal["viewer", "editor", "remove"]


class Action(store.Model):
    member: int
    change: Literal["none", "pro", "business", "suspend", "enable"]


def now():
    return int(time.time())


def hash_password(password, salt):
    with _slots:
        return hashlib.scrypt(
            password.encode(), salt=salt, n=32768, r=8, p=2, maxmem=67108864
        )


def digest(req):
    return hashlib.sha256(req.cookies.get(COOKIE, "").encode()).digest()


def current(c, req, required=True):
    row = c.execute(
        "SELECT m.* FROM sessions s JOIN members m ON m.id=s.member WHERE digest=? AND expires>? AND suspended=0",
        (digest(req), now()),
    ).fetchone()
    if required and not row:
        raise HTTPException(401)
    return row


def status(m):
    remaining = m["trial"] - now() if m["trial"] else None
    active = m["tier"] != "none" or bool(remaining and remaining > 0)
    return {
        "alias": m["alias"],
        "tier": m["tier"],
        "active": active,
        "remaining": remaining,
        "admin": bool(m["admin"]),
        "warning": 24
        if remaining and 0 < remaining <= 86400
        else 48
        if remaining and 0 < remaining <= 172800
        else None,
    }


def guard(c, req, b):
    if b in (1, 2, 3, 4):
        return
    m = current(c, req)
    access = c.execute(
        """SELECT a.role,owner.trial,owner.tier,owner.suspended FROM access a
        JOIN access o ON a.business=o.business AND o.role='owner'
        JOIN members owner ON owner.id=o.member WHERE a.business=? AND a.member=?""",
        (b, m["id"]),
    ).fetchone()
    if (
        not access
        or access["suspended"]
        or (access["role"] != "owner" and access["tier"] != "business")
    ):
        raise HTTPException(404)
    if req.method not in ("GET", "HEAD") and (
        not status_for_owner(access) or access["role"] == "viewer"
    ):
        raise HTTPException(403)
    if req.url.path.endswith("/reset"):
        raise HTTPException(403)


@contextmanager
def authorized(req, b):
    """Recheck access inside the same transaction as the protected operation."""
    with store.connect() as c:
        c.execute("BEGIN" if req.method == "GET" else "BEGIN IMMEDIATE")
        guard(c, req, b)
        yield c


def status_for_owner(m):
    return m["tier"] != "none" or (m["trial"] or 0) > now()


def issue(c, req, res, member):
    token = secrets.token_urlsafe(32)
    c.execute("DELETE FROM sessions WHERE expires<=? OR digest=?", (now(), digest(req)))
    c.execute(
        "INSERT INTO sessions VALUES(?,?,?)",
        (hashlib.sha256(token.encode()).digest(), member, now() + 28800),
    )
    res.set_cookie(
        COOKIE, token, httponly=True, samesite="strict", max_age=28800, path="/api"
    )


def create_workspace(c, member, data):
    b = c.execute(
        "UPDATE settings SET next_id=next_id+1 RETURNING next_id-1"
    ).fetchone()[0]
    c.execute(
        "INSERT INTO business(id,name,ar,currency) VALUES(?,?,?,?)",
        (b, data.name, data.name, data.currency),
    )
    c.execute("INSERT INTO access VALUES(?,?,'owner')", (b, member))
    return b


def register(c, data, admin=False):
    salt = secrets.token_bytes(16)
    verifier = hash_password(data.password.get_secret_value(), salt)
    uid = c.execute(
        "INSERT INTO members(alias,salt,verifier,created,admin) VALUES(?,?,?,?,?)",
        (data.alias.lower(), salt, verifier, now(), admin),
    ).lastrowid
    return uid


@router.post("/register")
def signup(data: Credentials, req: Request, res: Response):
    with store.connect() as c:
        uid = register(c, data)
        issue(c, req, res, uid)
    return True


@router.post("/login")
def login(data: Credentials, req: Request, res: Response):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        m = c.execute(
            "SELECT * FROM members WHERE alias=?", (data.alias.lower(),)
        ).fetchone()
        if m and now() < m["locked_until"]:
            raise HTTPException(429)
        hashed = hash_password(
            data.password.get_secret_value(), m["salt"] if m else bytes(16)
        )
        if m and not m["suspended"] and hmac.compare_digest(hashed, m["verifier"]):
            c.execute(
                "UPDATE members SET failed=0,locked_until=0 WHERE id=?", (m["id"],)
            )
            issue(c, req, res, m["id"])
            return True
        if m:
            count = m["failed"] + 1
            c.execute(
                "UPDATE members SET failed=?,locked_until=? WHERE id=?",
                (count % 5, now() + 300 if count >= 5 else 0, m["id"]),
            )
    raise HTTPException(401)


@router.post("/logout")
def logout(req: Request, res: Response):
    with store.connect() as c:
        c.execute("DELETE FROM sessions WHERE digest=?", (digest(req),))
    res.delete_cookie(COOKIE, path="/api")
    return True


@router.post("/trial")
def trial(req: Request):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        m = current(c, req)
        if not c.execute(
            "UPDATE members SET trial=?+86400*(SELECT trial_days FROM settings) WHERE id=? AND trial IS NULL AND tier='none'",
            (now(), m["id"]),
        ).rowcount:
            raise HTTPException(403)
    return True


@router.post("/business")
def create(data: Workspace, req: Request):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        m = current(c, req)
        if not status_for_owner(m):
            raise HTTPException(403)
        count = c.execute(
            "SELECT count(*) FROM access WHERE member=? AND role='owner'", (m["id"],)
        ).fetchone()[0]
        if m["tier"] != "business" and count:
            raise HTTPException(403)
        return create_workspace(c, m["id"], data)


@router.post("/invite")
def invite(data: Invite, req: Request):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        m = current(c, req)
        if (
            m["tier"] != "business"
            or not c.execute(
                "SELECT 1 FROM access WHERE member=? AND business=? AND role='owner'",
                (m["id"], data.business),
            ).fetchone()
        ):
            raise HTTPException(403)
        target = c.execute(
            "SELECT id FROM members WHERE alias=? AND admin=0", (data.alias.lower(),)
        ).fetchone()
        if not target or target[0] == m["id"]:
            raise HTTPException(422)
        c.execute(
            "DELETE FROM access WHERE member=? AND business=?",
            (target[0], data.business),
        )
        if data.role != "remove":
            c.execute(
                "INSERT INTO access VALUES(?,?,?)",
                (data.business, target[0], data.role),
            )
    return True


@router.post("/delete")
def delete(data: Credentials, req: Request, res: Response):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        m = current(c, req)
        if (
            m["admin"]
            or m["alias"] != data.alias.lower()
            or not hmac.compare_digest(
                hash_password(data.password.get_secret_value(), m["salt"]),
                m["verifier"],
            )
        ):
            raise HTTPException(403)
        for row in c.execute(
            "SELECT business FROM access WHERE member=? AND role='owner'", (m["id"],)
        ).fetchall():
            for table in ("targets", "ledger", "scenarios"):
                c.execute(f"DELETE FROM {table} WHERE business=?", (row[0],))
            c.execute("DELETE FROM business WHERE id=?", (row[0],))
        c.execute("DELETE FROM members WHERE id=?", (m["id"],))
    res.delete_cookie(COOKIE, path="/api")
    return True


def directory(c, req):
    m = current(c, req, False)
    items = [
        dict(r) for r in c.execute("SELECT * FROM business WHERE id BETWEEN 1 AND 4")
    ]
    if m:
        items.extend(
            dict(r)
            for r in c.execute(
                """SELECT b.*,a.role FROM business b JOIN access a ON a.business=b.id
            JOIN access o ON o.business=b.id AND o.role='owner' JOIN members owner ON owner.id=o.member
            WHERE a.member=? AND owner.suspended=0 AND (a.role='owner' OR owner.tier='business')""",
                (m["id"],),
            )
        )
    return {
        "businesses": items,
        "account": status(m) if m else None,
        "categories": store.CATEGORIES,
    }


def admin(c, req):
    m = current(c, req)
    if not m["admin"]:
        raise HTTPException(403)
    return m


@router.get("/admin")
def summary(req: Request):
    with store.connect() as c:
        c.execute("BEGIN")
        admin(c, req)
        return {
            "members": [
                dict(r)
                for r in c.execute(
                    "SELECT id,alias,tier,suspended,trial>? AS activeTrial FROM members WHERE admin=0",
                    (now(),),
                )
            ],
            "events": [
                dict(r)
                for r in c.execute("SELECT * FROM admin_log ORDER BY id DESC LIMIT 30")
            ],
            "health": c.execute("PRAGMA quick_check").fetchone()[0],
            "businessCount": c.execute(
                "SELECT COUNT(*) FROM business WHERE id>4"
            ).fetchone()[0],
            "trialDays": c.execute("SELECT trial_days FROM settings").fetchone()[0],
            "backupCount": sum(
                1 for _ in (store.ROOT / "data/backups").glob("*.sqlite3")
            )
            if store.DB.resolve() == (store.ROOT / "data/demo.sqlite3").resolve()
            else None,
            "model": local_model.router.status(),
            "chat": generation.llm.status(),
            "spend": 0,
        }


@router.post("/admin")
def control(data: Action, req: Request):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        m = admin(c, req)
        if not c.execute(
            "SELECT 1 FROM members WHERE id=? AND admin=0", (data.member,)
        ).fetchone():
            raise HTTPException(404)
        if data.change in ("enable", "suspend"):
            c.execute(
                "UPDATE members SET suspended=? WHERE id=?",
                (data.change == "suspend", data.member),
            )
            c.execute("DELETE FROM sessions WHERE member=?", (data.member,))
        else:
            c.execute(
                "UPDATE members SET tier=? WHERE id=?", (data.change, data.member)
            )
        c.execute(
            "INSERT INTO admin_log(stamp,actor,event,subject) VALUES(?,?,?,?)",
            (now(), m["id"], data.change, data.member),
        )
    return True
