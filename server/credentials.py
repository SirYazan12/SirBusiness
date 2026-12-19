"""Windows Credential Manager. Never return a secret via an application route."""

import ctypes as ct
import hashlib
import hmac
import json
import os
import re
from ctypes import wintypes as w
from datetime import date

from .store import ROOT

FLASH_LITE = "gemini-3.5-flash-lite"
DEFAULT = FLASH_LITE
REVIEWED = {FLASH_LITE, "gemini-4-hydrogen"}
MODEL = os.getenv("SIRBUSINESS_GEMINI_MODEL", DEFAULT)
URL = "https://generativelanguage.googleapis.com/v1beta/models/"
RECEIPT = ROOT / "data" / "ai" / "gemini-consent.json"
TARGET = "SirBusiness/Gemini/FreeDemo"
ENV_KEY = os.environ.pop("GEMINI_API_KEY", "")


class Credential(ct.Structure):
    _fields_ = [
        ("Flags", w.DWORD),
        ("Type", w.DWORD),
        ("TargetName", w.LPWSTR),
        ("Comment", w.LPWSTR),
        ("LastWritten", w.FILETIME),
        ("CredentialBlobSize", w.DWORD),
        ("CredentialBlob", ct.c_void_p),
        ("Persist", w.DWORD),
        ("AttributeCount", w.DWORD),
        ("Attributes", ct.c_void_p),
        ("TargetAlias", w.LPWSTR),
        ("UserName", w.LPWSTR),
    ]


def vault(action="read", secret="", name=TARGET):
    if os.name != "nt":
        return ""
    api = ct.WinDLL("Advapi32", use_last_error=True)
    target = ct.c_wchar_p(name)
    if action == "delete":
        api.CredDeleteW(target, 1, 0)
        return ""
    if action == "write":
        raw = secret.encode("ascii")
        buf = ct.create_string_buffer(raw)
        entry = Credential(
            Type=1,
            TargetName=name,
            CredentialBlobSize=len(raw),
            CredentialBlob=ct.addressof(buf),
            Persist=2,
            UserName="SirBusiness",
        )
        if not api.CredWriteW(ct.byref(entry), 0):
            raise OSError("Credential storage unavailable")
        return ""
    ptr = ct.POINTER(Credential)()
    if not api.CredReadW(target, 1, 0, ct.byref(ptr)):
        return ""
    try:
        return ct.string_at(
            ptr.contents.CredentialBlob, ptr.contents.CredentialBlobSize
        ).decode("ascii")
    finally:
        api.CredFree(ptr)


def receipt(key):
    return {
        "day": date.today().isoformat(),
        "model": MODEL,
        "proof": hmac.digest(
            key.encode(), b"SirBusiness Free demo", hashlib.sha256
        ).hex(),
    }


def configured():
    if os.getenv("SIRBUSINESS_CLOUD_DISABLED") == "1":
        return "missing", ""
    if MODEL not in REVIEWED:
        return "model", ""
    try:
        key = ENV_KEY or vault()
        if not key or not re.fullmatch(r"[A-Za-z0-9_\-.]{20,256}", key):
            return "missing", ""
        if not RECEIPT.is_file() or json.loads(
            RECEIPT.read_text(encoding="utf8")
        ) != receipt(key):
            return "verify", ""
        return "ready", key
    except (OSError, ValueError, AttributeError):
        return "verify", ""
