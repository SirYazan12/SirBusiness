import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter

from server import store
from server.app import snapshot


def measure():
    with tempfile.TemporaryDirectory() as td:
        old = store.DB
        try:
            store.DB = Path(td) / "measure.db"
            store.init()
            results = []
            with store.connect() as c:
                for _ in range(50):
                    t = perf_counter()
                    rows, _s = snapshot(c, 1, "2026-11")
                    results.append((perf_counter() - t) * 1000)
                print(
                    f"{len(rows)} ledger rows, 50 snapshots, median {median(results):.2f} ms, p95 {sorted(results)[47]:.2f} ms"
                )
        finally:
            store.DB = old


if __name__ == "__main__":
    measure()
