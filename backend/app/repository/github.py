"""Read-only GitHub snapshot imports; credentials never persist."""

import io
import re
import time
import zipfile
from urllib.parse import quote, urlsplit

import httpx

from app.core.errors import fail
from app.repository.manager import MAX_UPLOAD


def github_coordinates(url: str) -> tuple[str, str]:
    parsed = urlsplit(url.strip())
    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() != "github.com"
        or parsed.query
        or parsed.fragment
    ):
        raise fail(422, "github_url", "Use https://github.com/owner/repository")
    parts = parsed.path.strip("/").split("/")
    if len(parts) != 2:
        raise fail(422, "github_url", "Use a repository URL, without a branch or file path")
    owner, repo = parts
    repo = repo.removesuffix(".git")
    if not all(
        re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", p) and p not in (".", "..") for p in (owner, repo)
    ):
        raise fail(422, "github_url", "Invalid GitHub repository name")
    return owner, repo


def download_snapshot(url: str, ref: str, token: str | None) -> io.BytesIO:
    owner, repo = github_coordinates(url)
    endpoint = f"https://api.github.com/repos/{owner}/{repo}/zipball"
    if ref:
        endpoint += "/" + quote(ref, safe="")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "DevOpsAI"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    started = time.monotonic()
    try:
        with httpx.Client(timeout=30, follow_redirects=False, trust_env=False) as client:
            response = client.get(endpoint, headers=headers)
            if response.status_code != 302:
                raise fail(
                    422,
                    "github_access",
                    "Repository or branch unavailable. Check token read access "
                    "for private repositories and GitHub rate limits.",
                )
            location = response.headers.get("location", "")
            target = urlsplit(location)
            if target.scheme != "https" or target.netloc != "codeload.github.com":
                raise fail(
                    502, "github_redirect", "GitHub returned an unexpected download location"
                )
            output = io.BytesIO()
            # The signed codeload URL authorizes the archive. Never forward the PAT.
            with client.stream("GET", location) as stream:
                if stream.status_code != 200:
                    raise fail(422, "github_download", "GitHub snapshot download failed")
                for chunk in stream.iter_bytes(65536):
                    if output.tell() + len(chunk) > MAX_UPLOAD:
                        raise fail(
                            413, "github_limit", "GitHub snapshots are limited to 20 MiB compressed"
                        )
                    if time.monotonic() - started > 90:
                        raise fail(504, "github_timeout", "GitHub download timed out")
                    output.write(chunk)
        output.seek(0)
        return output
    except httpx.HTTPError:
        raise fail(502, "github_unavailable", "Cannot reach GitHub. Try again shortly.") from None


def strip_github_root(archive: zipfile.ZipFile):
    """Remove GitHub's generated wrapper directory, preserving safety metadata."""
    entries = archive.infolist()
    prefixes = {entry.filename.split("/")[0] for entry in entries}
    if len(prefixes) != 1 or not entries or any("/" not in e.filename for e in entries):
        raise fail(422, "github_archive", "Unexpected GitHub archive layout")
    for entry in entries:
        entry.filename = entry.filename.split("/", 1)[1]
    return [entry for entry in entries if entry.filename]
