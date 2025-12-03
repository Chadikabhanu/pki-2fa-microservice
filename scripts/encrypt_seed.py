# scripts/encrypt_seed.py
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import serialization, hashes
from pathlib import Path
PUB_KEY = Path("student_public.pem")
IN_FILE = Path("seed.txt")
OUT_FILE = Path("encrypted_seed.bin")
if not PUB_KEY.exists():
    raise SystemExit("student_public.pem not found")
if not IN_FILE.exists():
    raise SystemExit("seed.txt not found")
pub = serialization.load_pem_public_key(PUB_KEY.read_bytes())
plaintext = IN_FILE.read_bytes()
ciphertext = pub.encrypt(
    plaintext,
    padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None,
    )
)
OUT_FILE.write_bytes(ciphertext)
print("Wrote", OUT_FILE)
