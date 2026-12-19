"""Private project runtime. Never pulls a model or changes a machine setting."""

import hashlib
import os
import subprocess
import time

import httpx

from server.store import ROOT

AI = ROOT / "data/ai"
HOME = AI / "ollama-home"
EXE = AI / "ollama-0.40.22/ollama.exe"
BASE = "http://127.0.0.1:18768"
WEIGHTS = {
    "4b": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
    "8b": "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785",
}


def start():
    if not EXE.is_file() or os.getenv("SIRBUSINESS_AI", "1") == "0":
        return None
    with EXE.open("rb") as binary:
        if (
            hashlib.file_digest(binary, "sha256").hexdigest()
            != "617acbf666264a4cce56b068280261f3e21eda9cc8983dee124c3a2791c6d00f"
        ):
            return None
    HOME.mkdir(exist_ok=True)
    with httpx.Client(trust_env=False, timeout=1) as client:
        try:
            client.get(BASE + "/api/version")
            return None
        except httpx.RequestError:
            pass
    env = {
        **{k: v for k, v in os.environ.items() if k.upper() != "GEMINI_API_KEY"},
        "OLLAMA_HOST": BASE,
        "OLLAMA_MODELS": str(HOME / "models"),
        "USERPROFILE": str(HOME),
        "HOME": str(HOME),
        "OLLAMA_NO_CLOUD": "1",
        "OLLAMA_NOPRUNE": "1",
        "OLLAMA_KEEP_ALIVE": "5m",
        "OLLAMA_MAX_LOADED_MODELS": "1",
        "OLLAMA_NUM_PARALLEL": "1",
        "OLLAMA_CONTEXT_LENGTH": "2048",
        "OLLAMA_ORIGINS": "http://127.0.0.1:18768",
        "OLLAMA_DEBUG": "false",
        "TEMP": str(HOME),
        "TMP": str(HOME),
    }
    return subprocess.Popen(
        [str(EXE), "serve"],
        cwd=HOME,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def stop(process):
    if process and process.poll() is None:
        try:
            with httpx.Client(base_url=BASE, trust_env=False, timeout=3) as client:
                for model in client.get("/api/ps").json()["models"]:
                    if model["name"].startswith("sir-qwen3:"):
                        client.post(
                            "/api/generate",
                            json={"model": model["name"], "keep_alive": 0},
                        )
        except (httpx.HTTPError, KeyError, ValueError):
            pass
        process.terminate()
        process.wait(timeout=5)


def register(size):
    name = "sir-qwen3:" + size
    digest = WEIGHTS[size]
    filename = "Qwen3-" + size.upper() + "-Q4_K_M.gguf"
    source = AI / filename
    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError("Invalid model digest")
    with httpx.Client(base_url=BASE, trust_env=False, timeout=120) as client:
        for _ in range(30):
            try:
                if client.get("/api/version").json()["version"] != "0.40.22":
                    raise ValueError("Unexpected runtime version")
                break
            except httpx.RequestError:
                time.sleep(0.3)
        else:
            raise RuntimeError("Local inference service unavailable")
        dest = HOME / "models" / "blobs" / ("sha256-" + digest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            os.link(source, dest)
        if not dest.samefile(source):
            raise ValueError("Unexpected blob")
        res = client.post(
            "/api/create",
            json={
                "model": name,
                "files": {filename: "sha256:" + digest},
                "stream": False,
            },
        )
        print(res.status_code, res.text[:240])
        res.raise_for_status()
        (HOME / (size + ".ready")).write_text(digest, encoding="ascii")
        return name


if __name__ == "__main__":
    import sys

    process = start()
    try:
        name = register(sys.argv[1])
        with httpx.Client(base_url=BASE, trust_env=False, timeout=100) as client:
            r = client.post(
                "/api/chat",
                json={
                    "model": name,
                    "think": False,
                    "messages": [
                        {
                            "role": "user",
                            "content": "اختصر في جملة واحدة الفرق بين الربح والنقد",
                        }
                    ],
                    "stream": False,
                    "options": {"num_predict": 60, "temperature": 0, "num_ctx": 2048},
                },
            )
            result = r.json()
            print(
                r.status_code,
                result.get("error"),
                result.get("message", {}).get("content"),
                result.get("eval_count"),
                result.get("eval_duration"),
            )
            print(
                [
                    (m["name"], m.get("size"), m.get("size_vram"))
                    for m in client.get("/api/ps").json()["models"]
                ]
            )
    finally:
        stop(process)
