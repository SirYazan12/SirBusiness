"""Google model verification and atomic Windows credential replacement."""

import hmac
import json
import re
from contextlib import suppress

import httpx

from server import cloud_limit
from server import credentials as c


def verify(key, client, ticket=None):
    if c.MODEL not in c.REVIEWED:
        return "model"
    if not re.fullmatch(r"[A-Za-z0-9_.-]{20,256}", key):
        return "format"
    try:
        res = client.get(c.URL + c.MODEL, headers={"x-goog-api-key": key})
        if res.status_code == 429:
            cloud_limit.settle(
                ticket, delay=cloud_limit.retry_seconds(res.headers.get("retry-after"))
            )
            return "quota"
        if res.status_code in (400, 401, 403):
            return "denied"
        if res.status_code == 404:
            return "model"
        if res.status_code != 200:
            return "network"
        info = res.json()
        if info.get("name") == "models/" + c.MODEL and "generateContent" in info.get(
            "supportedGenerationMethods", []
        ):
            return "ready"
        return "model"
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return "network"


def validate(key, client):
    return verify(key, client) == "ready"


def save(value, client, *, limit=cloud_limit.capacity):
    former = c.vault()
    key = value.strip() or c.ENV_KEY or former
    if not key:
        return "empty"
    if c.ENV_KEY and not hmac.compare_digest(c.ENV_KEY, key):
        return "environment"
    if not re.fullmatch(r"[A-Za-z0-9_.-]{20,256}", key):
        return "format"
    ticket = None
    if limit is cloud_limit.capacity:
        ticket = cloud_limit.meter(c.MODEL, reserve=True)[-1]
        if not ticket:
            return "quota"
    elif not limit(reserve=True, model=c.MODEL)[0]:
        return "quota"
    status = verify(key, client, ticket)
    if status != "ready":
        return status
    pending = c.RECEIPT.with_suffix(".pending")
    c.RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    try:
        pending.write_text(json.dumps(c.receipt(key)), encoding="utf8")
        if not c.ENV_KEY and former != key:
            c.vault("write", key)
            if not hmac.compare_digest(c.vault(), key):
                raise OSError
        pending.replace(c.RECEIPT)
    except OSError:
        if not c.ENV_KEY and former != key:
            with suppress(OSError):
                c.vault("write", former) if former else c.vault("delete")
        return "storage"
    finally:
        pending.unlink(missing_ok=True)
    return "saved"
