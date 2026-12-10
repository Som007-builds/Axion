# tests/test_corpus_isolation.py
"""Corpus isolation keys stay opt-in and default to today's names."""
import os
import subprocess
import sys
from pathlib import Path

from config import BASE_DIR
from embeddings import store
from graph import neo4j_client


class _FakeSession:
    def __init__(self, calls, kwargs):
        self.calls = calls
        self.kwargs = kwargs

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def run(self, cypher, params=None):
        self.calls.append(("run", cypher, params))
        return []

    def execute_write(self, fn):
        return fn(self)


class _FakeDriver:
    def __init__(self, calls):
        self.calls = calls
        self.kwargs = None

    def session(self, **kwargs):
        self.kwargs = kwargs
        return _FakeSession(self.calls, kwargs)


def _install_fake_neo4j(monkeypatch):
    captured = []
    driver = _FakeDriver(captured)
    monkeypatch.setattr(neo4j_client, "get_driver", lambda: driver)
    return driver, captured


def test_graph_sessions_pass_the_configured_database(monkeypatch):
    monkeypatch.setattr(neo4j_client, "NEO4J_DATABASE", "corpus_a")
    driver, _ = _install_fake_neo4j(monkeypatch)

    neo4j_client.run_query("RETURN 1 AS n")
    neo4j_client.run_write("RETURN 1 AS n")

    assert driver.kwargs == {"database": "corpus_a"}


def test_graph_sessions_keep_the_driver_default_when_unset(monkeypatch):
    monkeypatch.setattr(neo4j_client, "NEO4J_DATABASE", None)
    driver, _ = _install_fake_neo4j(monkeypatch)

    neo4j_client.run_query("RETURN 1 AS n")

    assert driver.kwargs == {"database": None}


def test_chroma_collections_default_to_historical_names(monkeypatch):
    opened = []

    class _Collection:
        pass

    class _Client:
        def __init__(self, path):
            self.path = path

        def get_or_create_collection(self, name, embedding_function):
            opened.append((self.path, name))
            return _Collection()

    monkeypatch.setattr(store, "_client", None)
    monkeypatch.setattr(store, "CHROMA_DIR", Path("data/db/chroma"))
    monkeypatch.setattr(store, "CHROMA_PREFIX", "")
    monkeypatch.setattr(store, "_get_ef", lambda: None)
    monkeypatch.setattr(store.chromadb, "PersistentClient", _Client)

    store._chunks_col()
    store._claims_col()

    assert opened == [
        (str(Path("data/db/chroma")), "paper_chunks"),
        (str(Path("data/db/chroma")), "claims"),
    ]


def test_chroma_collections_carry_configured_prefix_and_directory(monkeypatch):
    opened = []

    class _Client:
        def __init__(self, path):
            self.path = path

        def get_or_create_collection(self, name, embedding_function):
            opened.append((self.path, name))
            return object()

    monkeypatch.setattr(store, "_client", None)
    monkeypatch.setattr(store, "CHROMA_DIR", Path("D:/corpora/a/chroma"))
    monkeypatch.setattr(store, "CHROMA_PREFIX", "corpus_a_")
    monkeypatch.setattr(store, "_get_ef", lambda: None)
    monkeypatch.setattr(store.chromadb, "PersistentClient", _Client)

    store._chunks_col()
    store._claims_col()

    assert opened == [
        (str(Path("D:/corpora/a/chroma")), "corpus_a_paper_chunks"),
        (str(Path("D:/corpora/a/chroma")), "corpus_a_claims"),
    ]


def _config_probe(env):
    code = (
        "import config; "
        "print(config.NEO4J_DATABASE is None); "
        "print(config.CHROMA_DIR); "
        "print(config.CHROMA_PREFIX)"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(BASE_DIR),
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return proc.stdout.splitlines()


def test_config_env_overrides_are_opt_in():
    default = _config_probe({
        "NEO4J_DATABASE": "",
        "CHROMA_DIR": "",
        "CHROMA_PREFIX": "",
    })
    assert default == ["True", str(BASE_DIR / "data" / "db" / "chroma"), ""]

    custom = _config_probe({
        "NEO4J_DATABASE": "corpus_a",
        "CHROMA_DIR": "D:/corpora/a/chroma",
        "CHROMA_PREFIX": "corpus_a_",
    })
    assert custom == ["False", str(Path("D:/corpora/a/chroma")), "corpus_a_"]
