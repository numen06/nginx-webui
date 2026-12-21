"""Integration checks for the disposable container created by test-runtime.sh."""

import io
import secrets
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import httpx


def check():
    client = httpx.Client(base_url="http://127.0.0.1:8000/api/", timeout=40, trust_env=False)
    for _ in range(720):  # Allow up to three minutes for a cold start under emulation.
        try:
            if client.get("/auth/me").status_code in (401, 403):
                break
        except httpx.TransportError:
            pass
        time.sleep(0.25)
    else:
        raise RuntimeError("WebUI did not become ready")

    def api(method, endpoint, **kwargs):
        response = client.request(method, endpoint, **kwargs)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict) and data.get("success") is False:
            raise AssertionError((endpoint, data.get("message")))
        return data

    def site():
        response = httpx.get("http://127.0.0.1/demo/index.html", trust_env=False)
        assert response.status_code == 200 and response.text == "test-site", response.status_code
        assert "server" not in response.headers

    assert api("GET", "health") == {"status": "ok", "config_loaded": True}
    password = Path("/app/data/backend/initial-admin-password").read_text().strip()
    login = api("POST", "auth/login", json={"username": "admin", "password": password})
    client.headers["Authorization"] = "Bearer " + login["access_token"]
    assert api("GET", "auth/me")["user"]["is_admin"]
    assert api("GET", "system/version")["version"] == Path("/app/backend/VERSION").read_text().strip()

    def engine():
        status = api("GET", "config/status?force_refresh=true")
        assert status["running"]
        return status["engine"]

    if sys.argv[1] != "fresh":
        assert engine() == sys.argv[1]
        site()
        assert "runtime-regression" in api("GET", "config")["content"]
        assert any(u["username"] == "viewer" for u in api("GET", "users/")["users"])
        print("PASS restart, persisted", sys.argv[1], "site, config and SQLite users")
        if sys.argv[1] == "tengine":
            api("POST", "nginx/versions/last/switch")
            assert engine() == "nginx"
            site()
            print("PASS switched back to Nginx with original site")
        return

    assert engine() == "nginx"
    versions = api("GET", "nginx/versions")
    assert {"nginx", "tengine"} == {v["engine"] for v in versions if v["compiled"]}
    assert not any(p.is_dir() for p in Path("/app/data/nginx/build").iterdir())
    assert {v["engine"] for v in versions if v["builtin"] and v["compiled"] and v["has_source"]} == {"nginx", "tengine"}
    assert api("GET", "aliyun-dns/records")["records"] == []
    print("PASS offline Nginx default, both bundled engines and sources, login")

    if shutil.which("gcc"):
        version = next(v["directory"] for v in versions if v["builtin"] and v["engine"] == "nginx")
        binary = Path("/app/data/nginx/versions") / version / "sbin/nginx"
        endpoint = f"nginx/versions/{version}/compile"
        original = binary.read_bytes()
        failed = client.post(endpoint, json={"custom_configure_args": "--invalid-option"})
        assert "[ERROR]" in failed.text and binary.read_bytes() == original
        response = client.post(endpoint, json={"custom_configure_args": "--with-threads"}, timeout=300)
        assert "[SUCCESS]" in response.text, response.text[-300:]
        assert "--with-threads" in subprocess.check_output([binary, "-V"], stderr=subprocess.STDOUT, text=True)
        assert not list(binary.parents[2].glob(".install-*"))
        assert not list(Path("/app/data/nginx/build").glob(".compile-*"))
        print("PASS failed-build recovery and offline custom compilation")
    else:
        assert not shutil.which("make")
        print("PASS slim runtime without build tools")

    viewer = {"username": "viewer", "password": secrets.token_urlsafe(16)}
    api("POST", "users/", json=viewer)
    token = api("POST", "auth/login", json=viewer)["access_token"]
    headers = {"Authorization": "Bearer " + token}
    for method, endpoint in [("GET", "users/"), ("GET", "files?root_only=true"),
                             ("POST", "config/reload"), ("GET", "aliyun-dns/records")]:
        assert client.request(method, endpoint, headers=headers).status_code == 403, endpoint
    print("PASS ordinary account denied admin operations")

    original = api("GET", "config")["content"]
    api("POST", "config", json={"content": original + "\ninvalid_directive on;\n"})
    assert not client.post("config/reload").json()["success"]
    assert engine() == "nginx"
    api("POST", "config", json={"content": original + "\n# runtime-regression\n"})
    api("POST", "config/test")
    api("POST", "config/reload")
    assert api("GET", "config/backups")["backups"]
    print("PASS invalid config blocked, save, validate, reload and backup")

    payload = b"abcd" * 600000
    api("POST", "files/upload", files={"files": ("sample.bin", payload)}, data={"path": "assets"})
    assert client.get("files/download/assets/sample.bin").content == payload
    for fmt in ("zip", "tar.gz"):
        archive = api("POST", "files/compress", data={"path": "assets", "format": fmt})
        target = "restored-" + fmt
        api("POST", "files/extract", data={"path": archive["archive_path"], "extract_to": target})
        assert client.get(f"files/download/{target}/sample.bin").content == payload
    print("PASS multi-chunk upload/download and ZIP/TAR.GZ round trips")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as package:
        package.writestr("index.html", "test-site")
    upload = {"file": ("site.zip", buf.getvalue())}
    saved = api("POST", "files/upload-package", files=upload)
    assert saved["size"] == len(buf.getvalue())
    api("POST", "files/deploy-package", data={"filename": saved["filename"], "access_path": "/demo/"})
    api("POST", "files/deploy-package", files=upload, data={"access_path": "/inline/"})
    assert client.get("files/download/inline/index.html").content == b"test-site"
    site()
    assert any("/demo/index.html" in row for row in api("GET", "logs/access?keyword=demo")["logs"])
    assert api("GET", "files/packages")["packages"]
    api("DELETE", "files/packages/site.zip")
    assert not api("GET", "files/packages")["packages"]
    print("PASS package upload, listing, deployment, serving, access logs and deletion")

    version = next(v["directory"] for v in versions if v["builtin"] and v["engine"] == "tengine")
    api("POST", f"nginx/versions/{version}/switch")
    assert engine() == "tengine"
    site()
    print("PASS switched to Tengine with original site")


if __name__ == "__main__":
    check()
