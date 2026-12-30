"""The console mail backend is for local development only: it prints reset links."""

import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.core.mail import EmailMessage, get_connection

UNCONFIGURED = "apps.core.mail.UnconfiguredEmailBackend"


@pytest.mark.parametrize(
    "debug, host, expected",
    [
        ("True", "", "django.core.mail.backends.console.EmailBackend"),
        ("False", "", UNCONFIGURED),
        ("False", "smtp.example.test", "django.core.mail.backends.smtp.EmailBackend"),
    ],
)
def test_backend_selection(debug, host, expected):
    # Settings are read at import time, so each case needs a fresh interpreter.
    code = "from config import settings; print(settings.EMAIL_BACKEND)"
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=settings.BASE_DIR,
        env={**os.environ, "DJANGO_DEBUG": debug, "EMAIL_HOST": host},
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == expected


def test_unconfigured_backend_refuses_to_send_and_prints_nothing(capsys):
    message = EmailMessage("s", "secret-reset-link", to=["guest@example.test"])
    with pytest.raises(Exception, match="SMTP is not configured"):
        get_connection(UNCONFIGURED).send_messages([message])
    assert get_connection(UNCONFIGURED, fail_silently=True).send_messages([message]) == 0
    assert "secret-reset-link" not in "".join(capsys.readouterr())
