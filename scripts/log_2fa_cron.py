#!/usr/bin/env python3
from pathlib import Path
import base64, os
import pyotp
from datetime import datetime, timezone

DATA_FILE = Path("/data/seed.txt")
OUT_FILE = Path("/cron/last_code.txt")

def utc_now_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def main():
    if not DATA_FILE.exists():
        print(f"{utc_now_str()} - ERROR: seed not found", flush=True)
        return
    hex_seed = DATA_FILE.read_text().strip()
    try:
        raw = bytes.fromhex(hex_seed)
    except Exception as e:
        print(f"{utc_now_str()} - ERROR: bad seed: {e}", flush=True)
        return
    base32_seed = base64.b32encode(raw).decode("utf-8").rstrip("=")
    totp = pyotp.TOTP(base32_seed, digits=6, interval=30)
    code = totp.now()
    line = f"{utc_now_str()} - 2FA Code: {code}\n"
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("a", encoding="utf-8") as f:
        f.write(line)

if __name__ == "__main__":
    main()
