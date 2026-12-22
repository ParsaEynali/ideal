from app import create_app, db
from app.models import User

import pytest


@pytest.fixture()
def app(tmp_path):
    class TestConfig:
        SECRET_KEY = "test-only-secret"
        SQLALCHEMY_DATABASE_URI = "sqlite://"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        UPLOAD_FOLDER = str(tmp_path / "uploads")
        MAX_CONTENT_LENGTH = 64 * 1024 * 1024
        ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "mp4", "webm", "mov"}
        TESTING = True
        WTF_CSRF_ENABLED = False

    application = create_app(TestConfig)
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_user(app, username, full_name=""):
    with app.app_context():
        user = User(username=username, email=f"{username}@example.com", full_name=full_name)
        user.set_password("correct-horse-123")
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, username="alice"):
    return client.post(
        "/login",
        data={"username": username, "password": "correct-horse-123"},
        follow_redirects=False,
    )


def test_new_message_screen_lists_other_members(client, app):
    make_user(app, "alice")
    make_user(app, "bob", "Bob Example")
    login(client)

    response = client.get("/messages/new")
    assert response.status_code == 200
    assert b"New message" in response.data
    assert b"bob" in response.data
    assert b'href="/messages/alice"' not in response.data


def test_new_message_search_filters_by_username_or_full_name(client, app):
    make_user(app, "alice")
    make_user(app, "bob", "Robert Example")
    make_user(app, "carol", "Carol Example")
    login(client)

    response = client.get("/messages/new?q=Robert")
    assert response.status_code == 200
    assert b"bob" in response.data
    assert b"carol" not in response.data


def test_new_message_screen_requires_authentication(client):
    response = client.get("/messages/new")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
