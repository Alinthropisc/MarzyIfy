"""Integration test booting the Litestar blog example."""

import pytest
from litestar.testing import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from examples.blog_litestar.app import app

    with TestClient(app=app) as c:  # runs on_startup (tables, seed, policy)
        yield c


def test_seeded_posts_are_listed(client):
    resp = client.get("/posts")
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_rbac_allows_author_to_create(client):
    resp = client.post(
        "/posts",
        json={"title": "  Hello  ", "body": "world"},
        headers={"X-User": "alice"},
    )
    assert resp.status_code == 201
    assert resp.json()["title"] == "Hello"  # observer trimmed it


def test_rbac_blocks_unknown_user(client):
    resp = client.post(
        "/posts",
        json={"title": "x", "body": "y"},
        headers={"X-User": "intruder"},
    )
    assert resp.status_code == 401


def test_policy_blocks_editing_others_post(client):
    resp = client.patch(
        "/posts/1",
        json={"title": "hacked", "body": "z"},
        headers={"X-User": "bob"},
    )
    assert resp.status_code == 401
