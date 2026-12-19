import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import accounts, store
from server.app import app, port


class Accounts(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.old = store.DB
        store.DB = Path(self.folder.name) / "fake.sqlite3"
        store.init()
        self.a, self.b = [
            TestClient(
                app,
                base_url=f"http://127.0.0.1:{port}",
                headers={"X-SirBusiness": "demo"},
            )
            for _ in range(2)
        ]
        self.cred = {"alias": "test_owner", "password": secrets.token_urlsafe(24)}
        self.other = {"alias": "other", "password": secrets.token_urlsafe(24)}
        self.biz = {"name": "Sample", "currency": "AED"}
        self.entry = {
            "day": "2026-11-20",
            "kind": "sale",
            "category": "sales",
            "title": "Fictional invoice",
            "amount": "80.25",
        }
        self.assertEqual(
            self.a.post("/api/local/register", json=self.cred).status_code, 200
        )

    def tearDown(self):
        self.a.close()
        self.b.close()
        store.DB = self.old
        self.folder.cleanup()

    def start(self):
        self.assertEqual(self.a.post("/api/local/trial").status_code, 200)
        self.assertEqual(self.a.post("/api/local/business", json=self.biz).json(), 5)
        self.assertEqual(
            self.a.post("/api/5/entries", json=self.entry).status_code, 200
        )

    def test_expire(self):
        self.assertEqual(
            self.a.post("/api/local/business", json=self.biz).status_code, 403
        )
        self.start()
        self.assertEqual(self.a.post("/api/local/trial").status_code, 403)
        self.assertEqual(
            self.a.post("/api/local/business", json=self.biz).status_code, 403
        )
        self.assertEqual(self.a.post("/api/5/reset").status_code, 403)
        with store.connect() as c:
            m = c.execute("SELECT * FROM members").fetchone()
            for hours in [48, 24]:
                with patch(
                    "server.accounts.now", return_value=m["trial"] - hours * 3600
                ):
                    self.assertEqual(accounts.status(m)["warning"], hours)
            c.execute("UPDATE members SET trial=1")
        self.assertEqual(
            self.a.post("/api/5/entries", json=self.entry).status_code, 403
        )
        self.assertEqual(
            self.a.get("/api/5?period=2026-11").json()["summary"]["profit"], 8025
        )
        self.assertEqual(
            self.a.get("/api/5/export?period=2026-11&fmt=csv").status_code, 200
        )
        self.assertTrue(self.a.post("/api/local/delete", json=self.cred).json())
        with store.connect() as c:
            self.assertEqual(
                c.execute("SELECT count(*) FROM ledger WHERE business=5").fetchone()[0],
                0,
            )

    def test_access(self):
        self.start()
        self.b.post("/api/local/register", json=self.other)
        for path in ["?period=2026", "/plans", "/export?period=2026&fmt=csv"]:
            self.assertEqual(self.b.get("/api/5" + path).status_code, 404)
        self.assertEqual(
            self.b.post(
                "/api/5/assistant?period=2026", json={"text": "profit"}
            ).status_code,
            404,
        )
        self.assertEqual(self.b.get("/api/local/admin").status_code, 403)
        with store.connect() as c:
            c.execute("UPDATE members SET tier='business' WHERE id=1")
        for role, status in [("viewer", 403), ("editor", 200), ("remove", 404)]:
            self.assertEqual(
                self.a.post(
                    "/api/local/invite",
                    json={"business": 5, "alias": "other", "role": role},
                ).status_code,
                200,
            )
            self.assertEqual(
                self.b.post(
                    "/api/5/entries", json=self.entry | {"title": role}
                ).status_code,
                status,
            )

    def test_admin(self):
        with store.connect() as c:
            accounts.register(c, accounts.Credentials(**self.other), True)
        self.b.post("/api/local/login", json=self.other)
        self.assertEqual(
            self.b.post(
                "/api/local/admin", json={"member": 1, "change": "business"}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.b.get("/api/local/admin").json()["events"][0]["event"], "business"
        )
        self.assertEqual(self.a.post("/api/local/business", json=self.biz).json(), 5)
        self.assertEqual(self.a.post("/api/local/business", json=self.biz).json(), 6)
        self.assertEqual(self.b.get("/api/5?period=2026").status_code, 404)
        self.b.post("/api/local/admin", json={"member": 1, "change": "suspend"})
        self.assertIsNone(self.a.get("/api").json()["account"])

    def test_concurrent_trial(self):
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(2) as pool:
            codes = list(
                pool.map(
                    lambda _: self.a.post("/api/local/trial").status_code, range(2)
                )
            )
        self.assertEqual(sorted(codes), [200, 403])

    def test_revoke_during_request(self):
        self.start()
        original = accounts.guard
        calls = []

        def revoke(c, req, b):
            original(c, req, b)
            calls.append(b)
            if len(calls) == 1:
                with store.connect() as db:
                    db.execute("DELETE FROM sessions")

        with patch("server.accounts.guard", side_effect=revoke):
            self.assertEqual(
                self.a.post(
                    "/api/5/entries", json=self.entry | {"title": "revoked"}
                ).status_code,
                401,
            )
        with store.connect() as c:
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM ledger WHERE business=5").fetchone()[0],
                1,
            )

    def test_model_control(self):
        from server.local_model import router

        with store.connect() as c:
            accounts.register(c, accounts.Credentials(**self.other), True)
        self.b.post("/api/local/login", json=self.other)
        try:
            self.assertEqual(
                self.b.post(
                    "/api/local/admin/model?enabled=false&timeout=12"
                ).status_code,
                200,
            )
            self.assertFalse(self.b.get("/api/local/admin").json()["model"]["enabled"])
            self.assertEqual(
                self.a.post(
                    "/api/1/assistant?period=2026-11", json={"text": "Net profit"}
                ).json()["provider"],
                "rules",
            )
        finally:
            self.b.post("/api/local/admin/model?enabled=true&timeout=30")
        self.assertTrue(router.enabled)

    def test_login(self):
        self.a.post("/api/local/logout")
        self.assertIsNone(self.a.get("/api").json()["account"])
        self.assertEqual(
            self.a.post(
                "/api/local/login",
                json=self.cred | {"password": self.other["password"]},
            ).status_code,
            401,
        )
        self.assertEqual(
            self.a.post("/api/local/login", json=self.cred).status_code, 200
        )
        self.assertEqual(
            self.a.post(
                "/api/local/business", json=self.biz | {"currency": "XYZ"}
            ).status_code,
            422,
        )
        with patch("server.accounts.now", return_value=accounts.now() + 29000):
            self.assertIsNone(self.a.get("/api").json()["account"])
