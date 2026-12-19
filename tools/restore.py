"""Verify a local backup and optionally launch an independent copy."""

import os
import subprocess
import sys
from datetime import datetime

from server.store import ROOT
from tools.recovery import copy_database


def main():
    folder = ROOT / "data/backups"
    paths = sorted(
        (
            p
            for p in folder.glob("*.sqlite3")
            if p.resolve().parent == folder.resolve() and p.is_file()
        ),
        reverse=True,
    )
    if not paths:
        raise SystemExit("No local backup found. Use Backup SirBusiness first.")
    for i, path in enumerate(paths, 1):
        print(i, path.name)
    n = input("Select a backup number to restore to a NEW copy. Enter to cancel. ")
    if not n.isdecimal() or not 1 <= int(n) <= len(paths):
        return
    dest = ROOT / "data" / datetime.now().strftime("restored-%Y%m%d-%H%M%S.sqlite3")
    count = copy_database(paths[int(n) - 1], dest)
    print("Restored and verified", count, "entries at", dest)
    if input("Type OPEN to inspect on port 18766. Close with Ctrl+C. ") == "OPEN":
        subprocess.run(
            [sys.executable, "run.py", "open"],
            cwd=ROOT,
            env={
                **os.environ,
                "SIRBUSINESS_PORT": "18766",
                "SIRBUSINESS_DEMO_DB": str(dest),
            },
            check=True,
        )


if __name__ == "__main__":
    main()
