import json

import secrets_store


def test_keys_are_hidden_from_the_api(client, app_mod):
    c = app_mod.cfg()
    c["llm"]["gemini"]["api_key"] = "AIza-secret-key-123456"
    c["cloud"]["fal_key"] = "fal-secret-key-123456"
    app_mod.save_cfg(c)
    body = client.get("/api/config").get_data(as_text=True)
    assert "secret-key" not in body
    assert '"key_set": true' in body.replace('":true', '": true') or "key_set" in body


def test_redact_hides_keys_in_messages():
    c = {"llm": {"gemini": {"api_key": "AIza-secret-key-123456"}}, "cloud": {}}
    out = secrets_store.redact("HTTP 400 for https://x/?key=AIza-secret-key-123456", c)
    assert "secret" not in out and "••••" in out


def test_job_errors_do_not_leak_keys(app_mod):
    c = app_mod.cfg()
    c["cloud"]["fal_key"] = "fal-secret-key-123456"
    app_mod.save_cfg(c)
    def boom(job):
        raise RuntimeError("401 bad key fal-secret-key-123456")
    j = app_mod.submit("llm", "t", "t", boom, None)
    import time
    for _ in range(50):
        if app_mod.JOBS[j["id"]]["status"] != "running" and app_mod.JOBS[j["id"]]["status"] != "queued":
            break
        time.sleep(0.1)
    assert "secret" not in json.dumps(app_mod.job_public(app_mod.JOBS[j["id"]]))


def test_config_file_is_private(app_mod):
    import os, stat, sys
    app_mod.save_cfg(app_mod.cfg())
    if sys.platform != "win32":
        assert stat.S_IMODE(os.stat(app_mod.CONFIG_PATH).st_mode) == 0o600


def test_keys_move_out_of_the_file_when_a_store_exists(monkeypatch):
    store = {}
    class KR:
        def get_password(self, s, n): return store.get(n)
        def set_password(self, s, n, v): store[n] = v
        def delete_password(self, s, n): store.pop(n, None)
    monkeypatch.setattr(secrets_store, "_keyring", lambda: KR())
    monkeypatch.setitem(secrets_store._state, "ok", True)
    secrets_store._cache.clear()
    c = {"llm": {"gemini": {"api_key": "AIza-secret-key-123456"}, "openai": {"api_key": ""}}, "cloud": {"fal_key": "", "ideogram_key": ""}}
    on_disk = secrets_store.strip(c)
    assert on_disk["llm"]["gemini"]["api_key"] == ""
    assert store["llm.gemini.api_key"] == "AIza-secret-key-123456"
    back = secrets_store.fill(json.loads(json.dumps(on_disk)))
    assert back["llm"]["gemini"]["api_key"] == "AIza-secret-key-123456"
