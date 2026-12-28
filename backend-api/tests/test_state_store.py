"""state_store: ficheiro por omissão; tabela app_state com STATE_STORE=supabase (Render)."""
from types import SimpleNamespace

from core import state_store


def test_ficheiro_ida_e_volta(tmp_path, monkeypatch):
    monkeypatch.delenv("STATE_STORE", raising=False)
    monkeypatch.setattr(state_store, "DATA_DIR", tmp_path)
    assert state_store.load("x", {"vazio": True}) == {"vazio": True}
    state_store.save("x", {"a": 1})
    assert state_store.load("x", None) == {"a": 1}


def test_supabase_ida_e_volta(monkeypatch):
    rows = {}

    class Table:
        def select(self, *_):
            return self

        def eq(self, _col, key):
            self.key = key
            return self

        def limit(self, _n):
            return self

        def upsert(self, row):
            rows[row["key"]] = row["value"]
            return self

        def execute(self):
            key = getattr(self, "key", None)
            return SimpleNamespace(data=[{"value": rows[key]}] if key in rows else [])

    import core.database

    monkeypatch.setenv("STATE_STORE", "supabase")
    monkeypatch.setattr(core.database, "get_db", lambda: SimpleNamespace(table=lambda _n: Table()))
    assert state_store.load("admin_users", {"users": []}) == {"users": []}
    state_store.save("admin_users", {"users": [{"username": "a"}]})
    assert state_store.load("admin_users", None) == {"users": [{"username": "a"}]}


def _flaky_db(monkeypatch, failures: int):
    """get_db() cujo upsert dá timeout nas primeiras `failures` chamadas."""
    import httpx

    import core.database

    calls = {"n": 0}
    rows = {}

    class Table:
        def upsert(self, row):
            self.row = row
            return self

        def execute(self):
            calls["n"] += 1
            if calls["n"] <= failures:
                raise httpx.ReadTimeout("The read operation timed out")
            rows[self.row["key"]] = self.row["value"]
            return SimpleNamespace(data=[self.row])

    monkeypatch.setenv("STATE_STORE", "supabase")
    monkeypatch.setattr(state_store.time, "sleep", lambda _s: None)
    monkeypatch.setattr(core.database, "get_db", lambda: SimpleNamespace(table=lambda _n: Table()))
    return calls, rows


def test_supabase_timeout_isolado_repete_uma_vez(monkeypatch):
    # Sentry 2026-12-25: um ReadTimeout no upsert do estado rebentava o ciclo do worker de email.
    calls, rows = _flaky_db(monkeypatch, failures=1)
    state_store.save("email_worker_state", {"processed_keys": ["INBOX:1"]})
    assert calls["n"] == 2
    assert rows["email_worker_state"] == {"processed_keys": ["INBOX:1"]}


def test_supabase_timeout_persistente_propaga(monkeypatch):
    import httpx
    import pytest

    calls, rows = _flaky_db(monkeypatch, failures=5)
    with pytest.raises(httpx.ReadTimeout):
        state_store.save("email_worker_state", {"processed_keys": []})
    assert calls["n"] == 2 and not rows
