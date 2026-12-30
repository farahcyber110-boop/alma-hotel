"""A small attempt limiter on Django's database cache.

Counting is read-then-write, so a burst of parallel requests can slip a few extra attempts
through. That is accepted for this demo.
"""

import hashlib
import time

from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

WINDOW = 15 * 60
PER_ACCOUNT = 5  # one address trying one account
PER_ADDRESS = 30  # one address trying many accounts
MESSAGE = _("Too many attempts. Please wait 15 minutes and try again.")


def _key(*parts):
    return "throttle:" + hashlib.sha256("|".join(parts).encode()).hexdigest()


def _limits(request, scope, account):
    # REMOTE_ADDR only: forwarded headers are spoofable without a trusted proxy.
    address = (request.META.get("REMOTE_ADDR") or "") if request else ""
    return [
        (_key(scope, address, account.strip().lower()), PER_ACCOUNT),
        (_key(scope, address), PER_ADDRESS),
    ]


def blocked(request, scope, account):
    return any(
        (cache.get(key) or (0, 0))[0] >= limit for key, limit in _limits(request, scope, account)
    )


def record(request, scope, account):
    now = time.time()
    for key, _limit in _limits(request, scope, account):
        count, until = cache.get(key) or (0, now + WINDOW)
        cache.set(key, (count + 1, until), timeout=max(1, int(until - now)))


def clear(request, scope, account):
    cache.delete(_limits(request, scope, account)[0][0])
