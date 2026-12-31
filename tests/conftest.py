import os
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="clapboard-test-")
os.environ["CLAPBOARD_DATA"] = _tmp
os.environ["CLAPBOARD_NO_KEYRING"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 32


@pytest.fixture
def app_mod():
    import app
    return app


@pytest.fixture
def client(app_mod):
    return app_mod.app.test_client()


@pytest.fixture
def pid(client):
    return client.post("/api/projects", json={"name": "T"}).get_json()["id"]
