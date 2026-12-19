"""V1.3 offline references, model boundaries and quota accounting."""

import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from server import analysis_tools, credentials, gemini, store
from server import cloud_limit as limits
from server.app import app, port, snapshot
from server.conversation import llm, safe_advice
from server.generation import Advice, Selection


class Quotas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "usage.db"

    def meter(self, **kwargs):
        return limits.meter(limits.FLASH, path=self.path, **kwargs)

    def test_atomic_and_isolated(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            tickets = list(
                pool.map(lambda _: self.meter(reserve=True, now=2)[4], range(25))
            )
        self.assertEqual(sum(bool(t) for t in tickets), 15)
        self.assertEqual(self.meter(now=3)[:2], (0, 485))
        self.assertEqual(
            limits.capacity(model=limits.HYDROGEN, path=self.path, now=3), (5, 20)
        )
        self.assertEqual(self.meter(now=62)[:2], (15, 485))

    def test_upgrade_and_rolling_day(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE requests(stamp INTEGER NOT NULL)")
            db.execute("INSERT INTO requests VALUES(100)")
        self.assertEqual(self.meter(now=110)[:3], (14, 499, 250000))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany(
                "insert into requests values(?,?,0)",
                [(200 + i * 61, limits.FLASH) for i in range(499)],
            )
        self.assertIsNone(self.meter(now=40000, reserve=True)[-1])
        self.assertEqual(self.meter(now=86500)[:2], (1, 1))

    def test_tokens_and_cooldown(self):
        ticket = self.meter(now=100, reserve=True, tokens=249999)[-1]
        self.assertIsNone(self.meter(now=101, reserve=True, tokens=2)[-1])
        limits.settle(ticket, 800, path=self.path)
        self.assertEqual(self.meter(now=102)[2], 249200)
        self.assertEqual(self.meter(now=160)[2], 250000)
        with patch.object(limits.time, "time", return_value=165):
            limits.settle(ticket, delay=90, path=self.path)
        self.assertEqual(self.meter(now=205)[3], 50)
        self.assertEqual(self.meter(now=255)[0], 15)
        self.assertEqual(limits.retry_seconds("12"), 12)
        self.assertEqual(limits.retry_seconds("bad"), 60)


class Conversation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.addClassCleanup(setattr, store, "DB", store.DB)
        store.DB = Path(tmp.name) / "demo.sqlite3"
        store.init()
        cls.client = TestClient(
            app, base_url=f"http://127.0.0.1:{port}", headers={"X-SirBusiness": "demo"}
        )
        cls.addClassCleanup(cls.client.close)

    def turn(self, text, prior="", b=1, thread="v13-check-thread"):
        res = self.client.post(
            f"/api/{b}/conversation?period=2026-11",
            json={
                "text": text,
                "thread": thread,
                "context": prior,
                "provider": "cloud",
                "consent": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        return json.loads(res.text.splitlines()[-1])

    def route(self, tool):
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {
                            "parts": [
                                {
                                    "functionCall": {
                                        "name": "read_financial_tools",
                                        "args": {
                                            "tools": [tool],
                                            "metric": "all",
                                            "edit": "none",
                                            "explain": True,
                                            "check": "",
                                        },
                                    }
                                }
                            ]
                        },
                    }
                ]
            },
        )

    def setUp(self):
        self.requests = []
        self.tool = "scenario"
        self.fault = None

        def handle(r):
            body = json.loads(r.content)
            self.requests.append(body)
            if "tools" in body:
                return self.route(self.tool)
            if self.fault:
                return httpx.Response(self.fault, headers={"Retry-After": "42"})
            advice = {
                "interpretation": "Cash timing can affect your plans.",
                "tradeoff": "Collections may arrive late.",
                "action": "Compare invoice dates with payments.",
            }
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {"parts": [{"text": json.dumps(advice)}]},
                        }
                    ]
                },
            )

        self.cloud = gemini.Gemini(httpx.MockTransport(handle))
        for p in (
            patch.object(gemini, "cloud", self.cloud),
            patch.object(
                credentials, "configured", return_value=("ready", "dummy-unusable")
            ),
        ):
            p.start()
            self.addCleanup(p.stop)

    def test_chain_and_reset(self):
        with store.connect() as db:
            before = store.ledger(db, 1)
        a = self.turn(
            "Increase prices by 10%, reduce total expenses by 5%, and maintain sales volume."
        )
        self.assertEqual(a["scenario"]["profit"], 4654035)
        b = self.turn(
            "Then reduce sales volume by 8%, while keeping the adjusted prices and total expenses unchanged.",
            a["context"],
        )
        self.assertEqual(b["scenario"]["expenses"], 6445845)
        self.assertEqual(b["scenario"]["profit"], 3766045)
        self.assertEqual(b["impact"], 460345)
        self.tool = "reset"
        end = self.turn("Compare to the original and reset", b["context"])
        self.assertEqual(
            (end["before"], end["actual"], end["active"]), (3766045, 3305700, {})
        )
        with store.connect() as db:
            self.assertEqual(store.ledger(db, 1), before)

    def test_context_and_narrative(self):
        self.tool = "overview"
        first = self.turn("Review operating performance")
        self.assertEqual(first["adviceProvider"], "gemini")
        self.assertTrue(first["interpretation"] and first["tradeoff"])
        self.assertEqual(first["comparison"]["profit"]["delta"], 578800)
        self.tool = "explain"
        next_turn = self.turn("Why that step?", first["context"])
        self.assertEqual(next_turn["tool"], "overview")
        prior = json.loads(self.requests[2]["contents"][0]["parts"][0]["text"])["prior"]
        self.assertEqual(prior["recommendation"], first["advice"])
        self.assertNotIn("question", prior)
        for options in [{"b": 2}, {"thread": "another-test-thread"}]:
            self.assertEqual(
                self.turn("Why?", first["context"], **options)["clarify"], "expired"
            )
        self.assertEqual(len(self.requests), 4)

    def test_quota_fallback(self):
        self.tool = "profit"
        self.fault = 429
        first = self.turn("Explain my profit")
        self.assertEqual(first["narrativeFailure"], "quota")
        self.assertNotIn("adviceProvider", first)
        self.assertEqual(first["values"]["profit"], 3305700)
        self.assertGreater(self.cloud.status()["cooldown"], 0)
        with patch.object(
            llm,
            "infer",
            side_effect=[
                Selection(tools=["profit"], metric="profit", edit="none"),
                Advice(action="Check supplier prices."),
            ],
        ):
            self.assertEqual(self.turn("Profit")["provider"], "8b")
        self.assertEqual(len(self.requests), 2)

    def test_modified_demo_private(self):
        with store.connect() as db:
            db.execute("update ledger set notes='fictional edit' where business=2")
        with patch.object(
            llm,
            "infer",
            side_effect=[
                Selection(tools=["profit"], metric="profit", edit="none"),
                Advice(action="Check supplier prices."),
            ],
        ):
            self.assertEqual(self.turn("Profit", b=2)["fallback"], "private")
        self.assertFalse(self.requests)

    def test_reference_targets(self):
        for tool, q, amount in [
            ("reserveGoal", "Maintain six months of reserves", 40710600),
            ("marginGoal", "Target margin of 40%", 4036320),
            ("costGoal", "Save 15% on expenses", 1017765),
        ]:
            self.tool = tool
            result = self.turn(q)["objective"]
            self.assertEqual(result["gap" if tool == "costGoal" else "target"], amount)

    def test_postfix_stress(self):
        with store.connect() as db:
            for b in (1, 2, 3):
                _, s = snapshot(db, b, "2026-11")
                value = analysis_tools.project(
                    s,
                    "Stress test a 20% revenue drop for three months with unchanged expenses",
                    True,
                )
                self.assertEqual(
                    value["values"]["cash"],
                    s["cash"] + 3 * ((s["revenue"] * 8 + 5) // 10 - s["expenses"]),
                )

    def test_local_context_boundary(self):
        with patch.object(
            llm,
            "infer",
            side_effect=[
                Selection(tools=["profit"], metric="profit", edit="none"),
                Advice(action="Check local details."),
                Selection(tools=["cash"], metric="cash", edit="none"),
                Advice(action="Check invoices first."),
            ],
        ):
            res = self.client.post(
                "/api/1/conversation?period=2026-11",
                json={
                    "text": "Net profit",
                    "thread": "v13-check-thread",
                    "provider": "local",
                },
            )
            previous = json.loads(res.text.splitlines()[-1])
            follow = self.turn("cash", previous["context"])
        self.assertEqual(follow["fallback"], "private")
        self.assertFalse(self.requests)

    def test_narrative_recovery(self):
        self.tool = "profit"
        self.fault = 429
        one = self.turn("Explain profit")
        self.cloud.until = 0
        self.fault = None
        two = self.turn("Explain it again", one["context"])
        self.assertEqual(two["adviceProvider"], "gemini")
        self.assertIsNone(self.cloud.last)
        self.assertEqual(self.cloud.count, 4)

    def test_correction_and_goal(self):
        self.tool = "goal"
        a = self.turn("Reach a target of 50000")
        self.tool = "profit"
        b = self.turn("Change that target to 42000", a["context"])
        self.assertEqual(b["gap"], 894300)
        self.tool = "scenario"
        first = self.turn("Increase price by 12%")
        second = self.turn("Instead increase price by 7%", first["context"])
        self.assertEqual(second["active"], {"price": "7"})
        self.assertLess(len(second["context"]), 4096)

    def test_v14_forecast(self):
        self.tool = "forecast"
        for question in (
            "Three-month forecast with three scenarios",
            "Three scenarios for the next three months",
            "توقع لي الأرباح للأشهر الثلاثة القادمة",
            "توقع لمدة ثلاثة شهور",
            "توقعات ٣ أشهر",
        ):
            with self.subTest(question=question):
                r = self.turn(question)
                self.assertEqual(set(r["projection"]), {"low", "base", "high"})
                for series in r["projection"].values():
                    self.assertEqual(
                        [row["period"] for row in series],
                        ["2026-12", "2027-01", "2027-02"],
                    )
                self.assertEqual(r["values"]["profit"], 3231333)
        self.tool = "explain"
        self.assertEqual(
            self.turn("Explain this forecast", r["context"])["projection"],
            r["projection"],
        )
        self.assertEqual(analysis_tools.duration("توقع اثني عشر شهرا"), 12)
        self.assertEqual(analysis_tools.duration("three scenarios for six months"), 6)

    def test_v14_planning(self):
        self.tool = "goal"
        a = self.turn("Reach a target of 50000")
        self.assertEqual(a["checkpoints"], [423575, 847150, 1270725, 1694300])
        self.tool = "scenario"
        b = self.turn(
            "Increase prices by 10%, reduce total expenses by 5%, and maintain sales volume.",
            a["context"],
        )
        self.tool = "branch"
        c = self.turn("Can I afford a new branch?", b["context"])
        self.tool = "stress"
        d = self.turn(
            "Stress test a 30% revenue drop for six months with unchanged expenses",
            c["context"],
        )
        self.assertEqual(len(d["projection"]["stress"]), 6)
        self.assertEqual(d["values"]["cash"], 43211860)
        self.tool = "explain"
        e = self.turn("Explain that", d["context"])
        self.assertEqual(d["projection"], e["projection"])
        self.tool = "improve"
        r = self.turn("What should I improve first?", e["context"])
        plan = r["planningContext"]
        self.assertEqual(plan["actualGap"], 1694300)
        self.assertEqual(plan["scenarioGap"], 345965)
        self.assertEqual(plan["expansion"]["afterReserve"], c["runway"]["remaining"])
        self.assertEqual(plan["stress"]["months"], 6)
        self.assertLess(len(r["context"]), 4096)
        self.assertIn(
            "planningContext", self.requests[-1]["contents"][0]["parts"][0]["text"]
        )

    def test_v14_filter(self):
        self.assertFalse(
            safe_advice("Find unit volume by dividing the gap by profit margin.", "en")
        )
        self.assertTrue(safe_advice("من المحتمل أن يتأخر التحصيل", "ar"))
        for phrase in (
            "ارتفاع الربح حتمي",
            "الربح محتم هذا الشهر",
            "الربح الحتمي لهذا الشهر",
            "سيزيد الربح ١٠٪",
            "<b>راجع التحصيل</b>",
        ):
            self.assertFalse(safe_advice(phrase, "ar"))
        with patch.object(
            self.cloud,
            "infer",
            side_effect=[
                Selection(tools=["overview"], metric="all", edit="none"),
                Advice(
                    action="Profit is 999 SAR",
                    interpretation="Collections can affect liquidity.",
                ),
            ],
        ):
            r = self.turn("Review operating performance")
        self.assertEqual(r["filteredFields"], ["action"])
        self.assertNotIn("advice", r)
        self.assertEqual(r["adviceProvider"], "gemini")
        self.assertEqual(r["interpretation"], "Collections can affect liquidity.")
        self.assertNotIn("999 SAR", json.dumps(r))

    def test_goal_validation(self):
        self.tool = "marginGoal"
        for q in (
            "Target margin of 100.5%",
            "Target margin -3%",
            "Target margin 30.456%",
        ):
            self.assertEqual(self.turn(q)["clarify"], "goal")
