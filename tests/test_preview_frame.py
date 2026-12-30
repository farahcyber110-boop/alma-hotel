import os
import subprocess
import sys

import pytest
from django.conf import settings

CLICKJACKING = "django.middleware.clickjacking.XFrameOptionsMiddleware"


@pytest.mark.parametrize(
    ("debug", "opt_in", "protected"),
    [
        ("True", "", True),
        ("True", "True", False),
        ("False", "True", True),
    ],
)
def test_framing_needs_debug_and_an_explicit_opt_in(debug, opt_in, protected):
    # Settings are read once at import, so each case needs its own process.
    code = f"from config import settings; print({CLICKJACKING!r} in settings.MIDDLEWARE)"
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=settings.BASE_DIR,
        env={**os.environ, "DJANGO_DEBUG": debug, "DJANGO_PREVIEW_FRAME": opt_in},
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == str(protected)
