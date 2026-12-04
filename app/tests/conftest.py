"""Fixtures: a Flask test client in vulnerable mode and one in hardened mode."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from flask.testing import FlaskClient

from app import create_app

ADMIN_PASSWORD = "test-admin-pw"


def _client(tmp_path: Path, hardened: bool) -> FlaskClient:
    flask_app = create_app(
        hardened=hardened,
        db_path=str(tmp_path / "app.db"),
        upload_dir=str(tmp_path / "uploads"),
        admin_password=ADMIN_PASSWORD,
    )
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


@pytest.fixture
def client(tmp_path: Path) -> Iterator[FlaskClient]:
    yield _client(tmp_path, hardened=False)


@pytest.fixture
def hardened_client(tmp_path: Path) -> Iterator[FlaskClient]:
    yield _client(tmp_path, hardened=True)
