"""Trusted read-only runner. Repository code executes only as a child process."""
import base64
import os
from pathlib import Path
import subprocess
import sys
import time

operations = {
    "compile": ["python", "-m", "compileall", "-q", "."],
    "lint": ["ruff", "check", "--no-cache", "."],
    "existing_tests": ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--ignore=.devopsai_tests", "--junitxml=/tmp/results.xml"],
    "regression_tests": ["python", "-m", "pytest", ".devopsai_tests", "-q", "-p", "no:cacheprovider", "--junitxml=/tmp/results.xml"],
}
operation = sys.argv[1]
if operation not in operations:
    raise SystemExit(64)
deadline = time.monotonic() + 30
while not os.path.exists("/tmp/devopsai_ready"):
    if time.monotonic() > deadline:
        raise SystemExit(70)
    time.sleep(0.05)
result = subprocess.run(operations[operation], check=False)
report = Path("/tmp/results.xml")
if "tests" in operation and report.is_file() and report.stat().st_size <= 64000:
    print("\nDEVOPSAI_JUNIT:" + base64.b64encode(report.read_bytes()).decode(), flush=True)
raise SystemExit(result.returncode)
