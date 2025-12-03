# app/auth.py
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from pathlib import Path
from typing import Optional

# Common locations to attempt to find private key
PRIVATE_KEY_PATHS = [
    "student_private.pem",
    "data/keys/student_private.pem",
    "/run/secrets/student_private.pem",
]

def _load_key_from_file(p: Path):
    data = p.read_bytes()
    return serialization.load_pem_private_key(data, password=None)

def load_private_key(path: Optional[str] = None):
    """
    Load private key from explicit path or from common locations.
    Raises FileNotFoundError if not found.
    """
    if path:
        p = Path(path)
        if p.exists():
            return _load_key_from_file(p)
    for pstr in PRIVATE_KEY_PATHS:
        p = Path(pstr)
        if p.exists():
            return _load_key_from_file(p)
    raise FileNotFoundError("Private key not found in common locations. Place student_private.pem in project root or data/keys/")

def try_decrypt_seed(private_key, encrypted_path: str = "encrypted_seed.bin") -> bytes:
    """
    Try to open encrypted_path and decrypt with RSA OAEP. Returns plaintext bytes on success.
    Raises FileNotFoundError if file doesn't exist.
    Raises Exception on decryption failure.
    """
    p = Path(encrypted_path)
    if not p.exists():
        raise FileNotFoundError(encrypted_path)
    ciphertext = p.read_bytes()
    plaintext = private_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    return plaintext
