"""Trusted bounded archive loader into the runner's private tmpfs."""
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile

root = Path("/workspace")
total = 0
with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as archive:
    for index, member in enumerate(archive):
        relative = PurePosixPath(member.name)
        total += member.size
        if (not member.isfile() or relative.is_absolute() or ".." in relative.parts
                or "\\" in member.name or index >= 4000 or total > 110 * 1024 * 1024):
            raise SystemExit(65)
        target = root / member.name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            shutil.copyfileobj(archive.extractfile(member), output)
Path("/tmp/devopsai_ready").touch()
