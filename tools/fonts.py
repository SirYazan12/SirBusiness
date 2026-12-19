"""Acquire licensed web fonts for fully local serving."""

import base64
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

for family, subset in [("inter", "latin"), ("ibm-plex-sans-arabic", "arabic")]:
    meta = json.load(
        urllib.request.urlopen(
            "https://registry.npmjs.org/@fontsource%2f" + family + "/latest", timeout=15
        )
    )
    blob = urllib.request.urlopen(meta["dist"]["tarball"], timeout=20).read()
    assert (
        "sha512-" + base64.b64encode(hashlib.sha512(blob).digest()).decode()
        == meta["dist"]["integrity"]
    )
    with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
        for w in [400, 500, 600, 700]:
            Path(f"web/{family}-{w}.woff2").write_bytes(
                tar.extractfile(
                    f"package/files/{family}-{subset}-{w}-normal.woff2"
                ).read()
            )
        Path(f"web/{family}-LICENSE.txt").write_bytes(
            tar.extractfile("package/LICENSE").read()
        )
    print(family, meta["version"])
