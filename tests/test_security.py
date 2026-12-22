import io
from pathlib import Path
from datetime import datetime, timedelta

import pytest

from app import create_app, db
from app.models import Message, Post, Story, User


PNG_1PX = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
    b"\x1f\x15\xc4\x89\x00\x00\x00\x0bIDAT\x08\xd7c\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB\x60\x82"
)
FAKE_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"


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


def make_user(app, username="alice"):
    with app.app_context():
        user = User(username=username, email=f"{username}@example.com")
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


def test_login_rejects_protocol_relative_redirect(client, app):
    make_user(app)
    response = client.post(
        "/login?next=//evil.example/path",
        data={"username": "alice", "password": "correct-horse-123"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_login_rejects_backslash_redirect(client, app):
    make_user(app)
    response = client.post(
        "/login?next=%2F%5Cevil.example",
        data={"username": "alice", "password": "correct-horse-123"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/")
    assert not response.headers["Location"].startswith("//")


def test_story_rejects_video_disguised_as_image(client, app):
    make_user(app)
    login(client)
    response = client.post(
        "/stories/new",
        data={"image": (io.BytesIO(FAKE_MP4), "story.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    with app.app_context():
        assert Story.query.count() == 0


def test_story_rejects_video_extension(client, app):
    make_user(app)
    login(client)
    response = client.post(
        "/stories/new",
        data={"image": (io.BytesIO(FAKE_MP4), "story.mp4")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    with app.app_context():
        assert Story.query.count() == 0


def test_story_enforces_eight_megabyte_limit(client, app):
    make_user(app)
    login(client)
    oversized_png = PNG_1PX + (b"x" * (8 * 1024 * 1024))
    response = client.post(
        "/stories/new",
        data={"image": (io.BytesIO(oversized_png), "large.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    with app.app_context():
        assert Story.query.count() == 0


def test_post_rejects_mismatched_extension_and_signature(client, app):
    make_user(app)
    login(client)
    response = client.post(
        "/new",
        data={"image": (io.BytesIO(FAKE_MP4), "not-an-image.png"), "caption": "bad"},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    with app.app_context():
        assert Post.query.count() == 0


def test_post_accepts_valid_png(client, app):
    make_user(app)
    login(client)
    response = client.post(
        "/new",
        data={"image": (io.BytesIO(PNG_1PX), "photo.png"), "caption": "valid"},
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert response.status_code == 302
    with app.app_context():
        post = Post.query.one()
        assert post.media_type == "image"
        assert Path(app.config["UPLOAD_FOLDER"], post.image_file).is_file()


def test_messages_cannot_poll_self(client, app):
    make_user(app)
    login(client)
    assert client.get("/messages/alice/poll").status_code == 400


def test_messages_are_scoped_to_the_two_participants(client, app):
    make_user(app, "alice")
    make_user(app, "bob")
    make_user(app, "carol")
    login(client, "alice")
    with app.app_context():
        alice = User.query.filter_by(username="alice").one()
        bob = User.query.filter_by(username="bob").one()
        carol = User.query.filter_by(username="carol").one()
        db.session.add_all([
            Message(sender_id=bob.id, recipient_id=alice.id, body="hello"),
            Message(sender_id=carol.id, recipient_id=alice.id, body="private"),
        ])
        db.session.commit()
    response = client.get("/messages/bob/poll?after=0")
    assert response.status_code == 200
    assert [item["body"] for item in response.get_json()["messages"]] == ["hello"]


def test_expired_story_is_not_viewable(client, app):
    make_user(app)
    login(client)
    with app.app_context():
        user = User.query.filter_by(username="alice").one()
        story = Story(image_file="old.png", author=user,
                      created_at=datetime.utcnow() - timedelta(hours=25))
        db.session.add(story)
        db.session.commit()
        story_id = story.id
        user_id = user.id
    assert client.get(f"/stories/user/{user_id}").status_code == 404
    assert client.post(f"/story/{story_id}/view").status_code == 404


def test_authenticated_routes_reject_guests(client):
    assert client.post("/messages/alice/send", data={"body": "hi"}).status_code == 302
    assert client.post("/post/1/like").status_code == 302
    assert client.post("/stories/new").status_code == 302
