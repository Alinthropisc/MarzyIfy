"""Integration test that boots the full blog example via TestClient."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Run the example in an isolated cwd so blog.db lands in tmp_path.
    monkeypatch.chdir(tmp_path)
    from examples.blog.app import app

    with TestClient(app) as c:  # triggers lifespan (create tables, seed, policy)
        yield c


def test_seeded_posts_are_listed(client):
    resp = client.get("/posts")
    assert resp.status_code == 200
    assert len(resp.json()) == 3  # PostFactory seeded 3


def test_rbac_allows_author_to_create(client):
    resp = client.post(
        "/posts",
        json={"title": "  Hello  ", "body": "world"},
        headers={"X-User": "alice"},
    )
    assert resp.status_code == 201
    assert resp.json()["title"] == "Hello"  # observer trimmed whitespace


def test_rbac_blocks_unknown_user(client):
    resp = client.post(
        "/posts",
        json={"title": "x", "body": "y"},
        headers={"X-User": "intruder"},
    )
    assert resp.status_code == 403


def test_policy_blocks_editing_others_post(client):
    # alice's seeded posts: bob may not edit them.
    resp = client.patch(
        "/posts/1",
        json={"title": "hacked", "body": "z"},
        headers={"X-User": "bob"},
    )
    assert resp.status_code == 403
