"""Local-only intent routing. Only a constrained tool ID can leave the model."""

import atexit
import json
import os
import queue
import subprocess
import sys
import threading
import time

from .store import ROOT

PATH = ROOT / "data/ai/model_qint8_avx512_vnni.onnx"
MODEL = "Multilingual E5 small · INT8"
TOOLS = [
    "overview",
    "profit",
    "sales",
    "cost",
    "cash",
    "compare",
    "budget",
    "improve",
    "hire",
    "priceChange",
    "volumeChange",
    "branch",
    "breakEven",
    "ratios",
    "alerts",
    "health",
    "statements",
    "transactions",
    "forecast",
    "pricing",
    "investment",
    "feasibility",
    "unknown",
]


def worker():
    from .semantic import Encoder

    encoder = Encoder()
    for line in sys.stdin.buffer:
        q = json.loads(line)
        print(
            json.dumps(
                {**encoder.predict(q["text"], q["previous"]), "pid": os.getpid()}
            ),
            flush=True,
        )


class Router:
    def __init__(self):
        self.lock = threading.Lock()
        self.child = None
        self.enabled = os.getenv("SIRBUSINESS_AI", "1") != "0"
        self.timeout = 30
        self.success = self.fail = self.tokens = 0
        self.seconds = 0
        self.last = None
        self.cooldown = 0
        self.active = None
        self.gpu = None

    def stop(self):
        child = self.child
        self.child = None
        if child:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=5)
            child.stdin.close()
            child.stdout.close()

    def status(self):
        return {
            "model": MODEL,
            "enabled": self.enabled,
            "available": PATH.is_file()
            and PATH.stat().st_size == 118346824
            and (PATH.parent / "tokenizer.json").is_file(),
            "loaded": self.child is not None and self.child.poll() is None,
            "success": self.success,
            "failures": self.fail,
            "meanMs": round(self.seconds * 1000 / self.success)
            if self.success
            else None,
            "last": self.last,
            "timeout": self.timeout,
            "tokens": self.tokens if self.success else None,
            "context": 160,
            "output": 1,
            "gpuCapable": self.gpu,
            "concurrency": 1,
        }

    def predict(self, text, previous, cancel=None):
        if not self.enabled:
            return None, "disabled"
        if not self.status()["available"]:
            return None, "missing"
        if time.monotonic() < self.cooldown:
            return None, "cooldown"
        if not self.lock.acquire(timeout=0.3):
            return None, "busy"
        start = time.monotonic()
        try:
            if not self.child or self.child.poll() is not None:
                self.stop()
                self.child = subprocess.Popen(
                    [sys.executable, "-m", "server.local_model"],
                    cwd=ROOT,
                    env={
                        k: v
                        for k, v in os.environ.items()
                        if k.upper() != "GEMINI_API_KEY"
                    },
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            child = self.child
            child.stdin.write(
                (json.dumps({"text": text, "previous": previous}) + "\n").encode()
            )
            child.stdin.flush()
            output = queue.Queue()
            threading.Thread(
                target=lambda: output.put(child.stdout.readline()), daemon=True
            ).start()
            while True:
                if cancel and cancel.is_set():
                    self.stop()
                    return None, "cancelled"
                if time.monotonic() - start > self.timeout:
                    raise TimeoutError
                try:
                    result = json.loads(output.get(timeout=0.1))
                    break
                except queue.Empty:
                    continue
            if result["tool"] not in TOOLS:
                raise ValueError
            self.success += 1
            self.seconds += time.monotonic() - start
            self.tokens += (result.get("usage") or {}).get("total_tokens", 0)
            self.pid = result["pid"]
            self.gpu = result["gpuCapable"]
            self.last = None
            return result["tool"], None
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            subprocess.SubprocessError,
        ) as exc:
            self.fail += 1
            self.stop()
            self.last = "timeout" if isinstance(exc, TimeoutError) else "runtime"
            self.cooldown = time.monotonic() + 30
            return None, self.last
        finally:
            self.lock.release()


router = Router()
if __name__ == "__main__":
    worker()
else:
    atexit.register(router.stop)
