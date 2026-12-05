"""The app must be exploitable in vulnerable mode and safe in hardened mode."""

from flask.testing import FlaskClient

from app import is_allowed_upload
from conftest import ADMIN_PASSWORD


def test_login_sqli_bypass_when_vulnerable(client: FlaskClient) -> None:
    r = client.post("/login", data={"username": "admin' --", "password": "x"})
    assert r.status_code == 302


def test_login_sqli_blocked_when_hardened(hardened_client: FlaskClient) -> None:
    r = hardened_client.post("/login", data={"username": "admin' --", "password": "x"})
    assert r.status_code == 401


def test_login_with_real_password_works_in_both_modes(
    client: FlaskClient, hardened_client: FlaskClient
) -> None:
    for c in (client, hardened_client):
        r = c.post("/login", data={"username": "admin", "password": ADMIN_PASSWORD})
        assert r.status_code == 302


def test_upload_accepts_php_when_vulnerable() -> None:
    assert is_allowed_upload("shell.php", hardened=False) is True


def test_upload_rejects_php_when_hardened() -> None:
    assert is_allowed_upload("shell.php", hardened=True) is False
    assert is_allowed_upload("photo.png", hardened=True) is True


def test_hardened_allowlist_resists_tricks() -> None:
    for name in ("shell.PHP", "shell.phtml", "shell.png.php", "noext", ".png"):
        assert is_allowed_upload(name, hardened=True) is False, name
    assert is_allowed_upload("Photo.JPG", hardened=True) is True


def test_upload_requires_login(client: FlaskClient) -> None:
    r = client.get("/upload")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_login_get_params_processed(client: FlaskClient) -> None:
    # GET with credentials runs the login check (used by the sqlmap scan).
    r = client.get(f"/login?username=admin&password={ADMIN_PASSWORD}")
    assert r.status_code == 302


def test_login_get_sqli_bypass_when_vulnerable(client: FlaskClient) -> None:
    r = client.get("/login?username=admin%27%20--&password=x")
    assert r.status_code == 302
