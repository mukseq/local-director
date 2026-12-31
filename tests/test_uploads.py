import io

import pytest

import uploads
from conftest import JPG, PNG, WAV


def up(client, pid, data, name, **form):
    return client.post(f"/api/projects/{pid}/refs", data={"name": "Kajal", "kind": "person", "file": (io.BytesIO(data), name), **form},
                       content_type="multipart/form-data")


def test_real_png_is_accepted(client, pid):
    assert up(client, pid, PNG, "a.png").status_code == 200


def test_text_renamed_to_png_is_refused(client, pid):
    r = up(client, pid, b"hello, I am not a picture at all", "a.png")
    assert r.status_code == 400 and "real" in r.get_json()["error"]


def test_exe_renamed_to_jpg_is_refused(client, pid):
    assert up(client, pid, b"MZ\x90\x00" + b"\x00" * 60, "photo.jpg").status_code == 400


def test_wrong_extension_is_not_trusted(client, pid):
    r = up(client, pid, JPG, "photo.png")
    assert r.status_code == 200  # a jpg named .png is saved as the jpg it is


def test_empty_file_is_refused(client, pid):
    assert up(client, pid, b"", "a.png").status_code == 400


def test_unlisted_extension_is_refused(client, pid):
    assert up(client, pid, PNG, "a.svg").status_code == 400


def test_size_limit(monkeypatch):
    monkeypatch.setattr(uploads, "MAX_FILE_MB", 0)
    class F:
        filename = "a.png"
        stream = io.BytesIO(PNG)
    with pytest.raises(uploads.UploadError):
        uploads.check(F, "image", {".png"})


def test_project_quota(monkeypatch, tmp_path):
    (tmp_path / "x.bin").write_bytes(b"0" * 2048)
    monkeypatch.setattr(uploads, "MAX_PROJECT_MB", 0.001)
    class F:
        filename = "a.png"
        stream = io.BytesIO(PNG)
    with pytest.raises(uploads.UploadError, match="limit"):
        uploads.check(F, "image", {".png"}, tmp_path)


def test_sniff():
    assert uploads.sniff(PNG)[0] == "image"
    assert uploads.sniff(WAV) == ("audio", ".wav")
    assert uploads.sniff(b"nothing known here")[0] == ""


def test_audio_must_be_audio(client, pid):
    ref = client.post(f"/api/projects/{pid}/refs", data={"name": "K", "kind": "person", "file": (io.BytesIO(PNG), "a.png")},
                      content_type="multipart/form-data").get_json()
    rid = [r["id"] for r in ref["refs"]][0]
    bad = client.post(f"/api/projects/{pid}/refs/{rid}/voice", data={"file": (io.BytesIO(PNG), "v.wav")}, content_type="multipart/form-data")
    assert bad.status_code == 400
