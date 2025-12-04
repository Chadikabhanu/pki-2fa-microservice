from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
import base64, os, time
import pyotp
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding

app = FastAPI(title="PKI-TOTP Microservice")

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
SEED_FILE = DATA_DIR / "seed.txt"
PERIOD = 30

class DecryptRequest(BaseModel):
    encrypted_seed: str

class VerifyRequest(BaseModel):
    code: str

def load_private_key():
    p = Path("/app/student_private.pem")
    if not p.exists():
        raise FileNotFoundError("student_private.pem not found at /app/student_private.pem")
    return serialization.load_pem_private_key(p.read_bytes(), password=None)

@app.post("/decrypt-seed")
def decrypt_seed(req: DecryptRequest):
    try:
        enc = base64.b64decode(req.encrypted_seed)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"bad base64: {e}")

    try:
        priv = load_private_key()
        plain = priv.decrypt(
            enc,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        seed_hex = plain.decode("utf-8").strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Decryption failed: {e}")

    # validate 64-char hex
    s = seed_hex.lower()
    if len(s) != 64 or any(c not in "0123456789abcdef" for c in s):
        raise HTTPException(status_code=400, detail="Decrypted value is not a 64-char hex seed")

    SEED_FILE.write_text(s)
    os.chmod(SEED_FILE, 0o600)
    return {"status": "ok"}

@app.get("/generate-2fa")
def generate_2fa():
    if not SEED_FILE.exists():
        raise HTTPException(status_code=500, detail={"error": "Seed not decrypted yet"})
    hex_seed = SEED_FILE.read_text().strip()
    raw = bytes.fromhex(hex_seed)
    base32_seed = base64.b32encode(raw).decode("utf-8").rstrip("=")
    totp = pyotp.TOTP(base32_seed, digits=6, interval=PERIOD)
    code = totp.now()
    valid_for = PERIOD - (int(time.time()) % PERIOD)
    return {"code": code, "valid_for": valid_for}

@app.post("/verify-2fa")
def verify_2fa(req: VerifyRequest):
    if not req.code:
        raise HTTPException(status_code=400, detail={"error": "Missing code"})
    if not SEED_FILE.exists():
        raise HTTPException(status_code=500, detail={"error": "Seed not decrypted yet"})
    hex_seed = SEED_FILE.read_text().strip()
    raw = bytes.fromhex(hex_seed)
    base32_seed = base64.b32encode(raw).decode("utf-8").rstrip("=")
    totp = pyotp.TOTP(base32_seed, digits=6, interval=PERIOD)
    valid = totp.verify(req.code, valid_window=1)
    return {"valid": bool(valid)}
