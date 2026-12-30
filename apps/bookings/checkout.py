"""What carries a checkout from Checkout to confirmation.

The session holds the guest details and the quote the guest accepted. The payment form also
carries a signed token, so a repeated submission is recognised after the session is cleared.
None of this holds a room.
"""

import json
import secrets

from django.core import signing
from django.utils.crypto import salted_hmac

SESSION_KEY = "checkout"
TOKEN_SALT = "alma.checkout"  # nosec B105
ATTEMPT_SALT = "alma.attempt"
GUEST_FIELDS = ("guest_name", "guest_email", "guest_phone", "special_requests")


def quote_snapshot(quote, terms_version):
    """Everything the guest is asked to accept, as plain strings and numbers."""
    return {
        "room_type": quote.room_type.pk,
        "check_in": quote.stay.check_in.isoformat(),
        "check_out": quote.stay.check_out.isoformat(),
        "guests": quote.stay.guests,
        "offer_mode": quote.choice.mode,
        "offer_slug": quote.choice.slug,
        "offer": quote.offer.pk if quote.offer else None,
        "rate": str(quote.price.nightly_rate),
        "discount": str(quote.price.discount),
        "total": str(quote.price.total),
        "terms": terms_version,
    }


def fingerprint(snapshot, guest):
    """Server-side hash of the stay, price, terms and guest details. Not the payment method."""
    content = json.dumps(
        [snapshot, [guest[name] for name in GUEST_FIELDS]], sort_keys=True, ensure_ascii=False
    )
    return salted_hmac(TOKEN_SALT, content, algorithm="sha256").hexdigest()


def attempt_id(key, number):
    """The one unused id of a checkout can always be worked out, so it is never stored."""
    return salted_hmac(ATTEMPT_SALT, f"{key}:{number}", algorithm="sha256").hexdigest()


def load(session, user):
    data = session.get(SESSION_KEY)
    return data if isinstance(data, dict) and data.get("user") == user.pk else None


def save(session, user, guest, snapshot, accepted_at):
    previous = load(session, user) or {}
    session[SESSION_KEY] = {
        "user": user.pk,
        "guest": guest,
        "quote": snapshot,
        "accepted_at": accepted_at.isoformat(),
        "key": previous.get("key"),
        "key_for": previous.get("key_for"),
    }


def drop_key(session, user):
    """Issue a fresh key next time, after one was refused."""
    data = load(session, user)
    if data:
        data["key"] = data["key_for"] = None
        session[SESSION_KEY] = data


def payment_token(session, user):
    """Sign the accepted quote. The key lasts until any fingerprinted detail changes."""
    data = load(session, user)
    mark = fingerprint(data["quote"], data["guest"])
    if data["key_for"] != mark:
        data["key"], data["key_for"] = secrets.token_urlsafe(32), mark
        session[SESSION_KEY] = data
    payload = {"u": user.pk, "k": data["key"], "f": mark, "q": data["quote"]}
    return signing.dumps(payload, salt=TOKEN_SALT, compress=True)


def read_token(token):
    """The signed payload, or None if it was altered."""
    try:
        return signing.loads(token or "", salt=TOKEN_SALT)
    except signing.BadSignature:
        return None


def clear(session):
    session.pop(SESSION_KEY, None)
