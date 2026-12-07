import os

import pytest

from app.sandbox.docker_manager import run_operation

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_SANDBOX_TESTS") != "1",
    reason="Set RUN_SANDBOX_TESTS=1 after building the sandbox image",
)


def test_actual_pytest_and_restricted_execution(tmp_path):
    (tmp_path / "test_isolation.py").write_text(
        """import os
import socket
from pathlib import Path
import pytest

def test_isolation():
    assert os.geteuid() != 0
    assert not Path("/var/run/docker.sock").exists()
    assert "JWT_SECRET" not in os.environ
    with pytest.raises(OSError):
        Path("/root_cannot_write").write_text("denied")
    with socket.socket() as client:
        client.settimeout(1)
        with pytest.raises(OSError):
            client.connect(("1.1.1.1", 443))
""",
        encoding="utf-8",
    )
    result = run_operation(tmp_path, "existing_tests")
    assert result["status"] == "passed", result
    assert result["counts"]["passed"] == 1


def test_actual_failure_is_not_reported_as_pass(tmp_path):
    (tmp_path / "test_failure.py").write_text(
        "def test_failure():\n    assert False\n", encoding="utf-8"
    )
    result = run_operation(tmp_path, "existing_tests")
    assert result["exit_code"] == 1
    assert result["counts"]["failed"] == 1
