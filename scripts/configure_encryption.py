"""One-time local configuration upgrade; preserve all existing settings."""
from pathlib import Path

from cryptography.fernet import Fernet

target = Path(__file__).resolve().parents[1] / ".env"
if not target.exists():
    raise SystemExit("Run scripts/bootstrap.py first")
if "SECRET_ENCRYPTION_KEY=" in target.read_text(encoding="utf-8"):
    raise SystemExit("Encryption setting already exists; preserving it")
with target.open("a", encoding="utf-8") as output:
    output.write(f"\nSECRET_ENCRYPTION_KEY={Fernet.generate_key().decode()}\nLLM_PROVIDER=gemini\n")
print("Added a generated encryption key to ignored local configuration.")
