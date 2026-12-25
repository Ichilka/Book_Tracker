import sqlite3
import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).parents[1]))
import app as tracker


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(tracker, "find_cover", lambda title, author: None)
    app = tracker.create_app(f"sqlite:///{(tmp_path / 'books.db').as_posix()}")
    with app.app_context():
        yield app.test_client()
        tracker.db.session.remove()
        tracker.db.engine.dispose()


def add(client, **changes):
    return client.post("/add", data={"title": "Dracula", "author": "Bram Stoker", "status": "Finished"} | changes)


def test_add_move_delete(client):
    assert add(client).status_code == 302
    assert b"Dracula" in client.get("/").data
    client.post("/move/1", data={"status": "In Progress"})
    assert tracker.db.session.get(tracker.Book, 1).status == "In Progress"
    client.post("/delete/1")
    assert tracker.Book.query.count() == 0


def test_bad_input_is_refused(client):
    assert add(client, title="  ").status_code == 400
    assert add(client, status="Nowhere").status_code == 400
    assert add(client, title="x" * 101).status_code == 400


def test_a_link_cannot_delete(client):
    add(client)
    assert client.get("/delete/1").status_code == 405


def test_other_sites_cannot_post(client):
    assert client.post("/delete/1", headers={"Origin": "https://example.com"}).status_code == 403


def test_titles_are_escaped(client):
    add(client, title="<script>x</script>")
    assert b"<script>x" not in client.get("/").data


def test_cover_lookup_failure_is_harmless(monkeypatch):
    def offline(*args, **kwargs):
        raise requests.ConnectionError
    monkeypatch.setattr(tracker.requests, "get", offline)
    assert tracker.find_cover("Dracula", "Bram Stoker") is None


def test_opens_a_database_from_the_first_version(tmp_path):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE book (id INTEGER PRIMARY KEY, title VARCHAR(100) NOT NULL, "
                "author VARCHAR(100) NOT NULL, status VARCHAR(20) NOT NULL, image_url VARCHAR(300))")
    old.execute("INSERT INTO book VALUES (1, 'Scythe', 'Neal Shusterman', 'Finished', NULL)")
    old.commit()
    old.close()
    app = tracker.create_app(f"sqlite:///{path.as_posix()}")
    assert b"Scythe" in app.test_client().get("/").data
    with app.app_context():
        tracker.db.engine.dispose()
