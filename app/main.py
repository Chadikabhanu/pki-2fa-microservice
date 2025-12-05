from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
import base64
import os
import time
import pyotp

from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding

app = FastAPI(title="PKI-TOTP Microservice")

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
SEED_FILE = DATA_DIR / "seed.txt"
PERIOD = 30  # seconds


class DecryptRequest(BaseModel):
    encrypted_seed: str  # base64 ciphertext


class VerifyRequest(BaseModel):
    code: str  # 6-digit TOTP


def load_private_key():
    """
    Load RSA 4096-bit private key from /app/student_private.pem
    """
    key_path = Path("/app/student_private.pem")
    if not key_path.exists():
        raise HTTPException(
            status_code=400,
            detail=f"Decryption failed: student_private.pem not found at {key_path}",
        )

    try:
        data = key_path.read_bytes()
        return serialization.load_pem_private_key(data, password=None)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Decryption failed: could not load private key ({e})",
        )


def load_seed_hex() -> str:
    """
    Load the decrypted 64-char hex seed from /data/seed.txt
    """
    if not SEED_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail={"error": "Seed not decrypted yet"},
        )

    seed_hex = SEED_FILE.read_text(encoding="utf-8").strip()
    if len(seed_hex) != 64 or any(c not in "0123456789abcdef" for c in seed_hex):
        raise HTTPException(
            status_code=500,
            detail={"error": "Stored seed invalid"},
        )
    return seed_hex


def hex_to_base32(hex_seed: str) -> str:
    raw = bytes.fromhex(hex_seed.strip())
    # pyotp expects base32 without padding
    return base64.b32encode(raw).decode("utf-8").strip("=")


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/decrypt-seed")
def decrypt_seed(req: DecryptRequest):
    """
    POST /decrypt-seed
    Body: {"encrypted_seed": "<base64>"}
    Decrypt using RSA/OAEP(SHA-256), validate 64-char hex, store at /data/seed.txt
    """
    private_key = load_private_key()

    try:
        ciphertext = base64.b64decode(req.encrypted_seed)
        plaintext = private_key.decrypt(
            ciphertext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        seed_hex = plaintext.decode("utf-8").strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Decryption failed: {e}")

    if len(seed_hex) != 64 or any(c not in "0123456789abcdef" for c in seed_hex):
        raise HTTPException(
            status_code=500,
            detail="Decryption failed: invalid seed format",
        )

    SEED_FILE.write_text(seed_hex, encoding="utf-8")
    return {"status": "ok"}


@app.get("/generate-2fa")
def generate_2fa():
    """
    GET /generate-2fa
    Returns: {"code": "123456", "valid_for": 30}
    """
    seed_hex = load_seed_hex()
    base32_secret = hex_to_base32(seed_hex)
    totp = pyotp.TOTP(base32_secret)  # SHA-1, 30s period, 6 digits

    code = totp.now()
    now = int(time.time())
    remaining = PERIOD - (now % PERIOD)
    if remaining == 0:
        remaining = PERIOD

    return {"code": code, "valid_for": remaining}


@app.post("/verify-2fa")
def verify_2fa(req: VerifyRequest):
    """
    POST /verify-2fa
    Body: {"code": "123456"}
    Returns: {"valid": true/false}
    Allows ±1 period (±30s) tolerance.
    """
    if not req.code:
        raise HTTPException(status_code=400, detail={"error": "Missing code"})

    seed_hex = load_seed_hex()
    base32_secret = hex_to_base32(seed_hex)
    totp = pyotp.TOTP(base32_secret)

    ok = totp.verify(req.code, valid_window=1)
    return {"valid": bool(ok)}
