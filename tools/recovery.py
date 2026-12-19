"""Online SQLite copy and validation. Refuses to replace an existing file."""

import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

from server import store


def copy_database(source, dest):
    if source.resolve() == dest.resolve() or not source.is_file():
        raise ValueError("Invalid source or destination")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src:
        if (
            src.execute("pragma user_version").fetchone()[0] != 2
            or src.execute(
                "select count(*) from business where id between 1 and 4"
            ).fetchone()[0]
            != 4
        ):
            raise ValueError("Expected SirBusiness demo v2")
        dest.touch(exist_ok=False)
        with closing(sqlite3.connect(dest)) as dst:
            src.backup(dst)
            if (
                dst.execute("pragma integrity_check").fetchall() != [("ok",)]
                or dst.execute("pragma foreign_key_check").fetchall()
            ):
                raise ValueError("Integrity check failed")
            return dst.execute("select count(*) from ledger").fetchone()[0]


if __name__ == "__main__":
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if len(sys.argv) == 1:
        source, dest = store.DB, store.ROOT / f"data/backups/{stamp}.sqlite3"
    elif len(sys.argv) == 3 and sys.argv[1] == "restore":
        source, dest = (
            Path(sys.argv[2]).resolve(),
            store.ROOT / f"data/restored-{stamp}.sqlite3",
        )
    else:
        raise SystemExit("Usage: python -m tools.recovery [restore BACKUP]")
    count = copy_database(source, dest)
    print("Verified", count, "entries at", dest)
