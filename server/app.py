import asyncio
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import (
    accounts,
    analysis_tools,
    assistant,
    context,
    conversation,
    exchange,
    finance,
    gemini,
    generation,
    monitor,
    planner_api,
    store,
)


@asynccontextmanager
async def lifespan(app):
    store.init()
    yield
    assistant.router.stop()


app = FastAPI(
    title="SirBusiness Demo",
    version="1.4.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)
port = int(os.getenv("SIRBUSINESS_PORT", "8765"))


@app.middleware("http")
async def local(req: Request, call_next):
    host = req.headers.get("host", "")
    if (
        host not in (f"127.0.0.1:{port}", f"localhost:{port}")
        or req.headers.get("origin", f"http://{host}") != f"http://{host}"
    ):
        return JSONResponse({}, 403)
    if req.method not in ("GET", "HEAD") and req.headers.get("x-sirbusiness") != "demo":
        return JSONResponse({}, 403)
    if not re.fullmatch("[0-9]{1,10}", req.headers.get("content-length", "0")):
        return JSONResponse({}, 400)
    if (
        req.headers.get("transfer-encoding")
        or int(req.headers.get("content-length", "0")) > 1500000
    ):
        return JSONResponse({}, 413)
    response = await call_next(req)
    response.headers.update(
        {
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
        }
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation(req, err):
    return JSONResponse({"detail": "invalid"}, 422)


@app.exception_handler(sqlite3.IntegrityError)
async def duplicate(req, err):
    return JSONResponse({"detail": "duplicate"}, 409)


@app.get("/")
def home():
    return FileResponse(store.ROOT / "web/index.html")


app.include_router(accounts.router)


@app.get("/sw.js")
def worker():
    return FileResponse(store.ROOT / "web/sw.js", media_type="text/javascript")


@app.post("/api/demo/stress")
def stress():
    # Add a separate month only on a deliberate request. Never replace records.
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute(
            "SELECT 1 FROM ledger WHERE business=4 AND day BETWEEN '2026-09-01' AND '2026-11-30' LIMIT 1"
        ).fetchone():
            raise HTTPException(409)
        for month, sales in [(9, 16000), (10, 12500), (11, 7900)]:
            day = f"2026-{month:02}-01"
            for kind, category, en, ar, amount, paid, fixed in [
                (
                    "sale",
                    "services",
                    "Client contracts",
                    "عقود العملاء",
                    sales,
                    month != 11,
                    False,
                ),
                (
                    "cost",
                    "supplies",
                    "Project materials",
                    "مواد المشاريع",
                    3900,
                    True,
                    False,
                ),
                (
                    "expense",
                    "rent",
                    "Office lease",
                    "إيجار المكتب",
                    4000,
                    month != 11,
                    True,
                ),
                (
                    "expense",
                    "payroll",
                    "Team salaries",
                    "رواتب الفريق",
                    6500,
                    True,
                    True,
                ),
                (
                    "expense",
                    "marketing",
                    "Launch campaign",
                    "حملة الإطلاق",
                    5000 if month == 11 else 500,
                    True,
                    False,
                ),
            ]:
                store.insert(
                    c,
                    4,
                    store.Entry(
                        day=day,
                        paid=day if paid else None,
                        kind=kind,
                        category=category,
                        title=en,
                        amount=amount,
                        fixed=fixed,
                    ),
                    ar,
                )
        c.execute(
            "INSERT OR IGNORE INTO targets VALUES(4,'2026-11','expenses',1600000)"
        )
    return True


@app.get("/api")
def businesses(req: Request):
    with store.connect() as c:
        c.execute("BEGIN")
        return {**accounts.directory(c, req), "version": app.version}


def scope(b: int, req: Request):
    with store.connect() as c:
        accounts.guard(c, req, b)
    return b


def snapshot(c, b, period):
    if not re.fullmatch(r"[0-9]{4}(-([0-9]{2}|Q[1-4]))?", period):
        raise HTTPException(422)
    rows = store.ledger(c, b)
    targets = dict(
        c.execute(
            "SELECT metric,cents FROM targets WHERE business=? AND period=?",
            (b, period),
        )
    )
    try:
        s = finance.review(rows, period, targets)
    except ValueError:
        raise HTTPException(422)
    end = finance.period(period)[1]
    s["trend"] = finance.calculate(rows, finance.shift(end, -12), end)["series"]
    monitor.monitor(rows, period, s)
    s["count"] = sum(s["start"] <= r["day"] <= s["end"] for r in rows)
    s["hasData"] = any(r["day"] <= s["end"] for r in rows)
    return rows, s


@app.get("/api/{b}")
def state(req: Request, period: str, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        rows, s = snapshot(c, b, period)
        return {
            "summary": s,
            "entries": [
                r for r in reversed(rows) if s["start"] <= r["day"] <= s["end"]
            ],
        }


@app.get("/api/{b}/journal")
def journal(req: Request, period: str, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        rows, s = snapshot(c, b, period)
        return sorted(
            [
                {
                    "day": day,
                    "id": r["id"],
                    "title": r["title"],
                    "arabic": r["arabic"],
                    "dr": dr,
                    "cr": cr,
                    "amount": amount,
                }
                for r in rows
                for day, dr, cr, amount, _ in finance.postings(r)
                if s["start"] <= day <= s["end"]
            ],
            key=lambda x: x["day"],
        )


@app.post("/api/{b}/entries")
def create(
    req: Request,
    e: store.Entry,
    repeat: int = Query(1, ge=1, le=12),
    b: int = Depends(scope),
):
    with accounts.authorized(req, b) as c:
        for i in range(repeat):
            d = finance.repeat_month(e.day, i)
            paid = finance.repeat_month(e.paid, i) if e.paid else None
            if d.year > 2099 or (paid and paid.year > 2099):
                raise HTTPException(422)
            store.insert(c, b, e.model_copy(update={"day": d, "paid": paid}))
    return True


@app.put("/api/{b}/entries/{id}")
def edit(req: Request, id: int, e: store.Entry, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        if not c.execute(
            "UPDATE ledger SET day=?,paid=?,kind=?,category=?,title=?,cents=?,fixed=?,notes=?,arabic=CASE WHEN title=? OR arabic=? THEN arabic ELSE '' END WHERE business=? AND id=?",
            (*e.fields(), e.title, e.title, b, id),
        ).rowcount:
            raise HTTPException(404)
    return True


@app.delete("/api/{b}/entries/{id}")
def remove(req: Request, id: int, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        if not c.execute(
            "DELETE FROM ledger WHERE business=? AND id=?", (b, id)
        ).rowcount:
            raise HTTPException(404)
    return True


@app.post("/api/{b}/reset")
def reset(req: Request, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        store.reset(c, b)
    return True


app.mount("/web", StaticFiles(directory=store.ROOT / "web"), name="web")


@app.put("/api/{b}/target")
def set_target(req: Request, g: monitor.Goal, period: str, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        snapshot(c, b, period)
        c.execute(
            "INSERT OR REPLACE INTO targets VALUES(?,?,?,?)",
            (b, period, g.metric, int(g.amount * 100)),
        )
    return True


@app.post("/api/{b}/conversation")
async def chat(req: Request, q: context.Turn, period: str, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        if not c.in_transaction:
            c.execute("BEGIN")
        _, summary = snapshot(c, b, period)
        dates = sorted(analysis_tools.named(q.text, period))
        try:
            memory = context.verify(
                conversation.scope(accounts.digest(req), b, period, q) + "chat",
                q.context,
            )
        except (ValueError, TypeError):
            memory = {}
        target = dates[-1] if dates else memory.get("period")
        if (
            not q.document
            and target
            and target <= summary["end"][:7]
            and len(dates) <= 2
        ):
            _, summary = snapshot(c, b, target)
            if len(dates) == 2:
                _, older = snapshot(c, b, dates[0])
                summary.update(
                    previous={k: older[k] for k in summary["previous"]},
                    previousStart=older["start"],
                    previousEnd=older["end"],
                )
        plans = [
            r[0]
            for r in c.execute(
                "SELECT assumptions FROM scenarios WHERE business=? LIMIT 2", (b,)
            )
        ]

        if q.provider != "local" and q.consent:
            summary["private"] = bool(plans) or not store.pristine(c, b)

    async def output():
        try:
            yield b'{"stage":"routing"}\n'
            async for item in conversation.respond(
                q, summary, plans, accounts.digest(req), b, period
            ):
                if await req.is_disconnected():
                    return
                with store.connect() as c:
                    accounts.guard(c, req, b)
                yield (
                    json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n"
                ).encode()
        except (HTTPException, ValueError, ArithmeticError, sqlite3.Error):
            yield b'{"stage":"error"}\n'

    return StreamingResponse(output(), media_type="application/x-ndjson")


@app.post("/api/{b}/assistant")
async def ask(
    req: Request, q: assistant.Question, period: str, b: int = Depends(scope)
):
    cancel = threading.Event()
    start = time.perf_counter()
    task = asyncio.create_task(asyncio.to_thread(assistant.choose, q, cancel))
    try:
        while not task.done():
            if await req.is_disconnected():
                cancel.set()
                raise HTTPException(499)
            await asyncio.wait([task], timeout=0.12)
        selection = await task
    finally:
        cancel.set()
    with accounts.authorized(req, b) as c:
        _, s = snapshot(c, b, period)
        plans = [
            r[0]
            for r in c.execute(
                "SELECT assumptions FROM scenarios WHERE business=? LIMIT 2", (b,)
            )
        ]
        result = assistant.answer(q, s, selection, plans)
    return {**result, "ms": round(1000 * (time.perf_counter() - start))}


@app.get("/api/local/model/status")
def model_status():
    return {
        **{
            k: v
            for k, v in assistant.router.status().items()
            if k in ("model", "enabled", "available", "loaded", "last")
        },
        "chat": generation.llm.status(),
        "cloud": gemini.cloud.status(),
    }


@app.post("/api/local/admin/model")
def configure_model(
    req: Request,
    enabled: bool,
    timeout: int = Query(30, ge=1, le=60),
    choice: Literal["4b", "8b", "e5"] | None = None,
    window: Literal["2048", "4096"] = "2048",
):
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        actor = accounts.admin(c, req)
        c.execute(
            "INSERT INTO admin_log(stamp,actor,event,subject) VALUES(?,?,?,?)",
            (
                accounts.now(),
                actor["id"],
                "aiEnabled" if enabled else "aiDisabled",
                timeout,
            ),
        )
        if choice:
            if choice != "e5" and choice not in generation.llm.status()["models"]:
                raise HTTPException(422)
            generation.llm.choice = choice
        generation.llm.context = int(window)
        generation.llm.cooldown = 0
        r = assistant.router
        r.enabled = enabled
        r.timeout = timeout
        if not enabled:
            with r.lock:
                r.stop()
    return True


app.include_router(planner_api.routes(scope, snapshot))
app.include_router(exchange.routes(scope, snapshot))


@app.get("/portfolio")
def portfolio():
    return FileResponse(store.ROOT / "web/portfolio.html")


@app.get("/preview/{name}")
def preview_image(name: str):
    if name not in ("dashboard", "arabic", "dark", "simulation", "assistant", "studio"):
        raise HTTPException(404)
    return FileResponse(store.ROOT / "screens" / f"v14-{name}.png")


@app.post("/api/{b}/forecast")
def forecast(req: Request, p: monitor.Projection, period: str, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        rows, s = snapshot(c, b, period)
    return monitor.forecast(rows, period, s, p)


@app.delete("/api/{b}/target")
def delete_target(req: Request, metric: str, period: str, b: int = Depends(scope)):
    with accounts.authorized(req, b) as c:
        c.execute(
            "DELETE FROM targets WHERE business=? AND period=? AND metric=?",
            (b, period, metric),
        )
    return True
