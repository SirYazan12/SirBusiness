"""Build an isolated fictional admin for UI tests. No HTTP setup route."""

import os
import re
import sys

from server import accounts, store

if __name__ == "__main__":
    if (
        os.getenv("SIRBUSINESS_PORT") != "18765"
        or not re.fullmatch(
            r"data/ui-[\da-fA-F-]{36}\.sqlite3", os.getenv("SIRBUSINESS_DEMO_DB", "")
        )
        or store.DB.resolve().parent != (store.ROOT / "data").resolve()
        or not store.DB.is_file()
    ):
        raise SystemExit("Expected isolated UI fixture")
    with store.connect() as conn:
        accounts.register(
            conn,
            accounts.Credentials(
                alias="fixture_admin", password=sys.stdin.read().strip()
            ),
            True,
        )
