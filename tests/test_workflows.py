import io
import json



def test_api_format_detection(app_mod):
    assert app_mod.is_api_format({"1": {"class_type": "KSampler", "inputs": {}}})
    assert not app_mod.is_api_format({})
    assert not app_mod.is_api_format({"nodes": [], "links": []})
    assert not app_mod.is_api_format([1, 2])


def post(client, slot, payload):
    return client.post(f"/api/workflows/{slot}", data={"file": (io.BytesIO(payload), "w.json")}, content_type="multipart/form-data")


def test_not_json_is_refused(client):
    r = post(client, "image", b"not json")
    assert r.status_code == 400 and "JSON" in r.get_json()["error"]


def test_normal_save_format_is_explained(client):
    r = post(client, "image", json.dumps({"nodes": [], "links": []}).encode())
    assert r.status_code == 400 and "Export (API)" in r.get_json()["error"]


def test_random_json_is_refused(client):
    assert post(client, "image", json.dumps({"a": 1}).encode()).status_code == 400
