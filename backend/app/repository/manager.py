import hashlib
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath
from uuid import UUID

from app.core.config import get_settings
from app.core.errors import fail

MAX_UPLOAD = 20 * 1024 * 1024
MAX_EXPANDED = 100 * 1024 * 1024
MAX_FILES = 3000
MAX_SOURCE = 1024 * 1024
LANGUAGES = {
    ".py": "Python",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
}


def safe_relative(value: str) -> str:
    if not value or "\\" in value or "\x00" in value or ":" in value or value.startswith("/"):
        raise fail(422, "unsafe_path", "Repository path is not allowed")
    parts = value.rstrip("/").split("/")
    reserved = {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
    if len(parts) > 30 or any(
        part in ("", ".", "..")
        or part.lower() == ".git"
        or part.endswith((".", " "))
        or part.split(".")[0].lower() in reserved
        or any(ord(c) < 32 for c in part)
        for part in parts
    ):
        raise fail(422, "unsafe_path", "Repository path is not allowed")
    return PurePosixPath(*parts).as_posix()


def repository_root(project_id: UUID, repository_id: UUID) -> Path:
    # UUIDs are server-validated, never user-provided filesystem fragments.
    return get_settings().workspace_root.resolve() / str(project_id) / str(repository_id)


def remove_managed(path: Path):
    root = get_settings().workspace_root.resolve()
    resolved = path.resolve()
    if resolved == root or not resolved.is_relative_to(root):
        raise ValueError("Refusing cleanup outside the managed workspace")
    if resolved.exists():
        shutil.rmtree(resolved)


def extract_archive(
    file, destination: Path, github: bool = False
) -> tuple[list[dict], list[str], str, int]:
    destination.mkdir(parents=True, exist_ok=False)
    try:
        with zipfile.ZipFile(file) as archive:
            entries = archive.infolist()
            if github:
                from app.repository.github import strip_github_root

                entries = strip_github_root(archive)
            if not entries or len(entries) > MAX_FILES:
                raise fail(413, "archive_limit", "Archive must contain between 1 and 3000 entries")
            seen, total = set(), 0
            plan = []
            for entry in entries:
                path = safe_relative(entry.filename)
                key = path.casefold()
                mode = entry.external_attr >> 16
                if key in seen or stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise fail(
                        422, "unsafe_archive", "Archive contains duplicate paths or special files"
                    )
                seen.add(key)
                total += entry.file_size
                if total > MAX_EXPANDED or entry.file_size > 20 * 1024 * 1024:
                    raise fail(413, "archive_limit", "Extracted repository exceeds size limits")
                if entry.flag_bits & 1 or entry.file_size > max(entry.compress_size, 1) * 200:
                    raise fail(
                        422,
                        "unsafe_archive",
                        "Encrypted or excessive-compression archives are unsupported",
                    )
                plan.append((entry, path))
            inventory, languages, digest, written = [], set(), hashlib.sha256(), 0
            for entry, path in sorted(plan, key=lambda item: item[1]):
                target = destination / path
                if entry.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                content = archive.read(entry)
                written += len(content)
                if written > MAX_EXPANDED:
                    raise fail(413, "archive_limit", "Extracted repository exceeds size limits")
                target.write_bytes(content)
                language = LANGUAGES.get(target.suffix.lower())
                if language:
                    languages.add(language)
                digest.update(path.encode() + b"\x00" + hashlib.sha256(content).digest())
                inventory.append(
                    {"path": path, "type": "file", "language": language, "size": len(content)}
                )
            if not inventory:
                raise fail(422, "empty_repository", "Archive does not contain any files")
            return inventory, sorted(languages), digest.hexdigest(), written
    except Exception:
        remove_managed(destination)
        raise


def read_source(root: Path, path: str) -> tuple[str, str]:
    relative = safe_relative(path)
    target = (root / relative).resolve()
    if not target.is_relative_to(root.resolve()) or not target.is_file() or target.is_symlink():
        raise fail(404, "file_not_found", "Source file not found")
    if target.stat().st_size > MAX_SOURCE:
        raise fail(413, "file_limit", "Source viewing is limited to files of 1 MiB")
    raw = target.read_bytes()
    try:
        content = raw.decode("utf-8")
        if "\x00" in content:
            raise UnicodeError
    except UnicodeError:
        raise fail(422, "binary_file", "Only UTF-8 text files can be viewed") from None
    return content, hashlib.sha256(raw).hexdigest()
