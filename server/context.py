"""Tamper-evident, short-lived continuations. No shared chat history."""

import base64
import hmac
import json
import re
import secrets
import time
from decimal import Decimal
from typing import Literal

from pydantic import Field

from .assistant import Question, normalize
from .finance import ratio

KEY = secrets.token_bytes(32)


class Turn(Question):
    provider: Literal["local", "auto", "cloud"] = "local"
    consent: bool = False
    language: Literal["ar", "en"] = "en"
    context: str = Field(default="", max_length=4096)
    document: str = Field(default="", max_length=4096)
    thread: str = Field(pattern=r"^[a-zA-Z0-9-]{12,64}$")


def sign(scope, content):
    data = json.dumps(
        [int(time.time()), content], ensure_ascii=False, separators=(",", ":")
    ).encode()
    if len(data) > 3000 and "question" in content:
        return sign(scope, {k: v for k, v in content.items() if k != "question"})
    return base64.urlsafe_b64encode(
        hmac.digest(KEY, scope.encode() + data, "sha256") + data
    ).decode()


def verify(scope, token):
    if not token:
        return {}
    raw = base64.b64decode(token, altchars=b"-_", validate=True)
    mac, data = raw[:32], raw[32:]
    if not hmac.compare_digest(mac, hmac.digest(KEY, scope.encode() + data, "sha256")):
        raise ValueError
    stamp, content = json.loads(data)
    if time.time() - stamp > 3600:
        raise ValueError
    return content


def facts(result):
    if result.get("truncated"):
        return {}
    if "values" in result:
        return result["values"]
    # Exact labels only. No model sees untrusted document instructions.
    labels = {
        "revenue": "revenue",
        "sales": "revenue",
        "الايرادات": "revenue",
        "المبيعات": "revenue",
        "costs": "expenses",
        "expenses": "expenses",
        "المصروفات": "expenses",
        "التكاليف": "expenses",
        "cash": "cash",
        "الرصيد النقدي": "cash",
        "net profit": "profit",
        "صافي الربح": "profit",
    }
    out = {}
    for line in result["preview"].splitlines():
        if re.search(r"\d[,٬]\d", line):
            continue
        match = re.fullmatch(
            r"(.+?)\s*[:=]\s*(?:sar\s*)?(-?\d{1,10}(?:\.\d{1,2})?)(?:\s*(?:sar|ريال))?",
            normalize(line.strip()),
        )
        if not match or match[1] not in labels:
            continue
        key = labels[match[1]]
        if key in out:
            return {}
        out[key] = int(Decimal(match[2]) * 100)
        if key in ("revenue", "expenses") and out[key] < 0:
            return {}
    if "revenue" in out and "expenses" in out:
        profit = out["revenue"] - out["expenses"]
        if "profit" in out and out["profit"] != profit:
            return {}
        out["profit"] = profit
    return out


def document_answer(values):
    if "profit" in values and "revenue" in values:
        values["margin"] = ratio(values["profit"], values["revenue"])
    return values
