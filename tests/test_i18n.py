from app import create_app, db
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


def test_language_switch_supports_persian_english_and_german(client):
    for language, expected_direction in (("fa", "rtl"), ("en", "ltr"), ("de", "ltr")):
        response = client.post(
            "/language",
            data={"language": language},
            headers={"Referer": "http://localhost/"},
        )
        assert response.status_code == 302
        with client.session_transaction() as stored:
            assert stored["language"] == language
        page = client.get("/")
        assert f'lang="{language}"'.encode() in page.data
        assert f'dir="{expected_direction}"'.encode() in page.data


def test_invalid_language_falls_back_to_english(client):
    client.post("/language", data={"language": "xx"})
    with client.session_transaction() as stored:
        assert stored["language"] == "en"
