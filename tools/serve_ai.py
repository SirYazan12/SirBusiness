"""Developer-only project inference service on 127.0.0.1, managed by a stop file."""

import time

from tools.ollama_runtime import HOME, start, stop

if __name__ == "__main__":
    process = start()
    if process:
        marker = HOME / "dev.stop"
        marker.unlink(missing_ok=True)
        try:
            while not marker.exists() and process.poll() is None:
                time.sleep(0.25)
        finally:
            stop(process)
