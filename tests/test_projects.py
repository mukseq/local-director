import json


def test_damaged_project_is_reported_and_backed_up(client, app_mod, pid):
    bad = app_mod.PROJECTS / "broken-0001"
    bad.mkdir()
    (bad / "project.json").write_text("{ this is not json", "utf-8")
    items = client.get("/api/projects").get_json()
    hit = [i for i in items if i["id"] == "broken-0001"]
    assert hit and hit[0]["damaged"] and "damaged" in hit[0]["name"]
    assert (bad / "project.damaged.json").read_text("utf-8") == "{ this is not json"
    assert any(i["id"] == pid and not i.get("damaged") for i in items)  # good projects still listed


def test_old_project_is_upgraded(client, app_mod, pid):
    f = app_mod.PROJECTS / pid / "project.json"
    p = json.loads(f.read_text("utf-8"))
    p["schema"] = 1
    p["beats"] = [{"id": "b1", "title": "Old scene"}]
    f.write_text(json.dumps(p), "utf-8")
    got = client.get(f"/api/projects/{pid}").get_json()
    assert got["schema"] == 4
    b = got["beats"][0]
    assert b["title"] == "Old scene" and "thread" in b and "link" in b


def test_unknown_project_is_404(client):
    assert client.get("/api/projects/nope-0000").status_code == 404


def test_beat_patch_ignores_unknown_fields(client, pid):
    bid = client.post(f"/api/projects/{pid}/beats", json={}).get_json()["beats"][0]["id"]
    r = client.patch(f"/api/projects/{pid}/beats/{bid}", json={"title": "Hi", "evil": "x"}).get_json()
    b = r["beats"][0]
    assert b["title"] == "Hi" and "evil" not in b


def test_corrupt_config_is_kept_aside(app_mod):
    app_mod.CONFIG_PATH.write_text("{ nope", "utf-8")
    c = app_mod.cfg()
    assert "comfy" in c  # defaults came back
    assert list(app_mod.DATA.glob("config.broken-*.json"))
    app_mod.CONFIG_PATH.unlink()
