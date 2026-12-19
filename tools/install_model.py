"""Explicit optional download of public, pinned E5 files. No telemetry or account."""

import hashlib
from urllib.request import urlopen

from server.semantic import WEIGHTS
from server.store import ROOT


def install():
    root = ROOT / "data/ai"
    root.mkdir(exist_ok=True, parents=True)
    for name, digest in WEIGHTS.items():
        path = root / name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                continue
            raise ValueError("Unexpected local file. Review before replacing.")
        url = (
            "https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/"
            + name
        )
        with urlopen(url, timeout=120) as response:
            data = response.read(120000001)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Checksum failed")
        with path.open("xb") as f:
            f.write(data)


if __name__ == "__main__":
    install()
