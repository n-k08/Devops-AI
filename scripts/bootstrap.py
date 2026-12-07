"""Create local configuration without printing or committing credentials."""
from pathlib import Path
import secrets
from cryptography.fernet import Fernet

root = Path(__file__).resolve().parents[1]
target = root / ".env"
if target.exists():
    print(".env already exists; preserving existing configuration.")
    raise SystemExit(0)
template = (root / ".env.example").read_text(encoding="utf-8")
template = template.replace("replace-using-bootstrap", secrets.token_hex(24), 3)
template = template.replace("JWT_SECRET=replace-using-bootstrap", f"JWT_SECRET={secrets.token_hex(48)}")
template = template.replace("SECRET_ENCRYPTION_KEY=", f"SECRET_ENCRYPTION_KEY={Fernet.generate_key().decode()}", 1)
# The three database fields must share the same generated password.
lines = template.splitlines()
password = next(line.split("=", 1)[1] for line in lines if line.startswith("POSTGRES_PASSWORD="))
for index, line in enumerate(lines):
    if line.startswith(("DATABASE_URL=", "TEST_DATABASE_URL=")):
        prefix, url = line.split("=", 1)
        database = "devopsai_test" if prefix == "TEST_DATABASE_URL" else "devopsai"
        lines[index] = f"{prefix}=postgresql+psycopg://devopsai:{password}@localhost:5433/{database}"
with target.open("x", encoding="utf-8") as output:
    output.write("\n".join(lines) + "\n")
print("Created ignored .env with generated local secrets.")
