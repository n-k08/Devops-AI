import io
import zipfile

import httpx
import pytest
from fastapi import HTTPException

from app.core.config import get_settings
from app.repository.github import download_snapshot, github_coordinates
from app.repository.manager import extract_archive


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/a/b",
        "https://evil.com/a/b",
        "https://github.com@evil.com/a/b",
        "https://github.com/a/b/tree/main",
    ],
)
def test_only_repository_github_urls(url):
    with pytest.raises(HTTPException):
        github_coordinates(url)


def test_private_token_not_forwarded_to_download(monkeypatch):
    original = httpx.Client

    def handler(request):
        if request.url.host == "api.github.com":
            assert request.headers["authorization"] == "Bearer private-test-token"
            return httpx.Response(
                302, headers={"location": "https://codeload.github.com/a/b/zip/main"}
            )
        assert "authorization" not in request.headers
        return httpx.Response(200, content=b"archive")

    monkeypatch.setattr(
        httpx, "Client", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs)
    )
    assert (
        download_snapshot("https://github.com/a/b", "main", "private-test-token").read()
        == b"archive"
    )


def test_wrapper_removed_and_source_preserved(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "workspace_root", tmp_path)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("owner-repo-sha/", "")
        archive.writestr("owner-repo-sha/client/src/App.jsx", "export default () => null;")
    data.seek(0)
    files, languages, _, _ = extract_archive(data, tmp_path / "snapshot", github=True)
    assert files[0]["path"] == "client/src/App.jsx"
    assert languages == ["JavaScript"]
    assert (tmp_path / "snapshot/client/src/App.jsx").read_text() == "export default () => null;"


def test_import_api_and_mern_detection(client, monkeypatch):
    from tests.test_repositories import identity

    headers = identity(client)
    project = client.post("/api/v1/projects", headers=headers, json={"name": "MERN import"}).json()
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("snapshot/client/package.json", '{"dependencies":{"react":"*"}}')
        archive.writestr(
            "snapshot/server/package.json", '{"dependencies":{"express":"*","mongoose":"*"}}'
        )
    data.seek(0)
    monkeypatch.setattr("app.repository.github.download_snapshot", lambda *args: data)
    base = f"/api/v1/projects/{project['id']}"
    imported = client.post(
        base + "/github",
        headers=headers,
        json={"url": "https://github.com/a/b", "token": "test-private"},
    )
    assert imported.status_code == 201
    assert imported.json()["source_type"] == "github"
    assert "test-private" not in imported.text
    assert client.get(base + "/stack", headers=headers).json()["stack"] == "MERN"
