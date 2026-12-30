from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend


class UnconfiguredEmailBackend(BaseEmailBackend):
    """Used in production without SMTP. Sends and prints nothing."""

    def send_messages(self, email_messages):
        if self.fail_silently:
            return 0
        raise ImproperlyConfigured("SMTP is not configured: set EMAIL_HOST to send email.")
