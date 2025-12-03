# app/utils.py
import base64
from typing import Optional

def to_base32_secret(raw: bytes | str) -> str:
    """
    Return a base32-encoded secret string suitable for pyotp.TOTP.
    If input is already base32-like, return it uppercased.
    """
    if isinstance(raw, bytes):
        return base64.b32encode(raw).decode("utf-8").strip("=")
    if isinstance(raw, str):
        s = raw.strip()
        base32_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567=")
        s_up = s.replace(" ", "").upper()
        if s_up and all(ch in base32_chars for ch in s_up):
            # remove padding for pyotp compatibility
            return s_up.strip("=")
        return base64.b32encode(s.encode("utf-8")).decode("utf-8").strip("=")
    return base64.b32encode(str(raw).encode("utf-8")).decode("utf-8").strip("=")

def masked_preview(secret: str, keep: int = 4) -> str:
    """
    Return a masked preview like "ABCDEFGHIJKLMNOP" -> "ABCD...MNOP" (keeps `keep` start & end).
    """
    if not secret:
        return ""
    secret = str(secret)
    if len(secret) <= keep * 2 + 3:
        return secret
    return f"{secret[:keep]}...{secret[-keep:]}"
