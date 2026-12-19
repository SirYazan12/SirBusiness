"""Single-workstation demo controls. Shutdown via a local file, never by port killing."""

import os
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from server import store
from server.app import app, port

url = f"http://127.0.0.1:{port}/"
stop = store.DB.with_suffix(".stop")


def running():
    try:
        with urllib.request.urlopen(url + "api", timeout=1) as r:
            return b"businesses" in r.read()
    except OSError:
        return False


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if action == "reset":
        if (
            input(
                "Reset all four fictional demos and saved assumptions? Type RESET to confirm: "
            )
            == "RESET"
        ):
            store.init()
            with store.connect() as c:
                for b in range(1, 5):
                    store.reset(c, b)
            print("Demo data reset. Refresh the browser.")
    elif action == "stop":
        if running():
            stop.touch()
            print("Requested SirBusiness shutdown.")
        else:
            print("No SirBusiness demo detected.")
    elif running():
        if action == "open" and not os.getenv("SIRBUSINESS_NO_BROWSER"):
            webbrowser.open(url)
        print("Already running", url)
    else:
        stop.unlink(missing_ok=True)
        server = uvicorn.Server(
            uvicorn.Config(
                app, host="127.0.0.1", port=port, access_log=False, proxy_headers=False
            )
        )

        def monitor():
            while not server.started:
                time.sleep(0.1)
            if action == "open" and not os.getenv("SIRBUSINESS_NO_BROWSER"):
                webbrowser.open(url)
            while not stop.exists():
                time.sleep(0.3)
            server.should_exit = True

        threading.Thread(target=monitor, daemon=True).start()
        from tools import ollama_runtime

        process = None
        if port == 8765:
            try:
                process = ollama_runtime.start()
            except OSError:
                print("Local generation unavailable. E5 fallback is ready.")
        try:
            server.run()
        finally:
            ollama_runtime.stop(process)
