import difflib
import hashlib

from app.repository.manager import safe_relative
from app.schemas.engineering import Repair


def validate_and_diff(repair: Repair, originals: dict) -> tuple[str, str]:
    seen, diffs = set(), []
    for change in repair.changes:
        path = safe_relative(change.path)
        if path in seen or path not in originals or not path.endswith(".py"):
            raise ValueError("Patch may only modify unique analyzed Python source files")
        if any(part in ("tests", ".devopsai_tests") for part in path.split("/")) or path.split("/")[
            -1
        ].startswith("test_"):
            raise ValueError("Repair cannot modify existing tests")
        if change.before != originals[path]["source"] or change.before == change.after:
            raise ValueError("Patch original content differs or the patch makes no change")
        seen.add(path)
        lines = difflib.unified_diff(
            change.before.splitlines(keepends=True),
            change.after.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
        )
        for line in lines:
            diffs.append(line)
            if not line.endswith("\n"):
                diffs.append("\n\\ No newline at end of file\n")
    diff = "".join(diffs)
    return diff, hashlib.sha256(diff.encode()).hexdigest()
