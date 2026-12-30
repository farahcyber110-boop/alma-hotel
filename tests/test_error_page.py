import pytest


@pytest.mark.parametrize(
    "language, direction, heading",
    [("en", "ltr", "Something went wrong"), ("ar", "rtl", "حدث خطأ ما")],
)
def test_500_follows_the_active_language(client, settings, language, direction, heading):
    settings.ROOT_URLCONF = "tests.urls_error"
    client.raise_request_exception = False
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
    response = client.get("/boom/")
    html = response.content.decode()
    assert response.status_code == 500
    assert f'<html lang="{language}" dir="{direction}">' in html
    assert heading in html
    assert "private-detail" not in html
