from flask import session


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
