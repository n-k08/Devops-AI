import io
import stat
import uuid
import zipfile

import pytest

from app.core.config import get_settings
from app.repository.manager import extract_archive, safe_relative


def archive(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as zipped:
        for name, content in files.items():
            zipped.writestr(name, content)
    output.seek(0)
    return output


def identity(client):
    data = {
        "email": f"repo-{uuid.uuid4().hex}@example.com",
        "password": "Repository-test-password42",
    }
    client.post("/api/v1/auth/register", json=data)
    token = client.post("/api/v1/auth/login", json=data).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    "path",
    [
        "../escape",
        "/etc/passwd",
        "C:/secret",
        "a\\b",
        "a/../b",
        ".git/config",
        "CON.txt",
        "a/file.",
        "a//b",
        "a:stream",
        "a/\x00b",
    ],
)
def test_unsafe_paths_are_rejected(path):
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        safe_relative(path)


def test_symlink_archive_rejected_and_cleaned(tmp_path, monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setattr(get_settings(), "workspace_root", tmp_path)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as zipped:
        entry = zipfile.ZipInfo("link.py")
        entry.create_system = 3
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        zipped.writestr(entry, "../../outside")
    output.seek(0)
    with pytest.raises(HTTPException):
        extract_archive(output, tmp_path / "repo")
    assert not (tmp_path / "repo").exists()


def test_upload_explore_isolation_rename_and_delete(client, tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "workspace_root", tmp_path)
    owner, other = identity(client), identity(client)
    project = client.post(
        "/api/v1/projects", json={"name": "Payments", "description": "Fixture"}, headers=owner
    ).json()
    path = f"/api/v1/projects/{project['id']}"
    assert client.get(path, headers=other).status_code == 404
    files = {"src/payment.py": "def total(value):\n    return value * 2\n", "README.md": "Fixture"}
    uploaded = client.post(
        path + "/upload",
        files={"file": ("repo.zip", archive(files), "application/zip")},
        headers=owner,
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["languages"] == ["Python"]
    assert uploaded.json()["file_count"] == 2
    assert "workspace" not in uploaded.text
    structure = client.get(path + "/structure", headers=owner).json()
    assert {entry["path"] for entry in structure["entries"]} == set(files)
    source = client.get(path + "/files", params={"path": "src/payment.py"}, headers=owner)
    assert source.json()["content"] == files["src/payment.py"]
    assert len(source.json()["sha256"]) == 64
    assert (
        client.get(path + "/files", params={"path": "../outside"}, headers=owner).status_code == 422
    )
    assert client.get(path + "/structure", headers=other).status_code == 404
    assert (
        client.get(path + "/files", params={"path": "README.md"}, headers=other).status_code == 404
    )
    assert client.delete(path, headers=other).status_code == 404
    assert client.patch(path, json={"name": "Renamed"}, headers=owner).json()["name"] == "Renamed"
    assert client.delete(path, headers=owner).status_code == 204
    assert not (tmp_path / project["id"]).exists()


def test_malicious_upload_does_not_create_repository(client, tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "workspace_root", tmp_path)
    owner = identity(client)
    project = client.post("/api/v1/projects", json={"name": "Unsafe archive"}, headers=owner).json()
    path = f"/api/v1/projects/{project['id']}"
    response = client.post(
        path + "/upload",
        files={"file": ("repo.zip", archive({"../outside.py": "bad"}))},
        headers=owner,
    )
    assert response.status_code == 422
    assert not (tmp_path / "outside.py").exists()
    assert client.get(path + "/structure", headers=owner).status_code == 404
