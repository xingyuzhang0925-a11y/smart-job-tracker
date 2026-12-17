"""Shared test setup.

Each test run uses its own temporary SQLite file, so the real database is never touched.
These settings must be in place before the app is imported, because the app reads its
settings and creates its tables at import time.
"""
import itertools
import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="jobtrack-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = (_tmp / "uploads").as_posix()
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["LLM_API_KEY"] = ""  # the tests never call a real language model

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

_numbers = itertools.count(1)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def new_user(client):
    """Returns a function that registers a fresh user.

    The function gives back the username, the password and the login headers.
    """

    def make():
        username = f"user{next(_numbers)}"
        password = "secret123"
        resp = client.post(
            "/api/auth/register",
            json={"username": username, "email": f"{username}@example.com", "password": password},
        )
        assert resp.status_code == 200
        headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}
        return username, password, headers

    return make
