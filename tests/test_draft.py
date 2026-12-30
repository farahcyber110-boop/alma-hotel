"""Search and stay context in the server session."""

from datetime import date, timedelta

import pytest

from apps.bookings import draft
from apps.core.dates import hotel_today
from apps.offers.services import AUTO, NO_OFFER, OfferChoice
from apps.rooms.stay import Stay

TODAY = date(2030, 1, 1)
STAY = Stay(date(2030, 1, 10), date(2030, 1, 14), 3)


class RoomStub:
    slug = "alma-suite"


@pytest.fixture
def session():
    return {}


def load(session, today=TODAY):
    return draft.load(session, today=today)


def future_stay():
    check_in = hotel_today() + timedelta(days=5)
    return Stay(check_in, check_in + timedelta(days=2), 2)


def test_empty_session_has_an_empty_draft(session):
    assert load(session) == draft.Draft() and load(session).stay is None


def test_context_round_trips_and_stores_no_price(session, monkeypatch):
    monkeypatch.setattr("apps.rooms.stay.hotel_today", lambda: TODAY)
    draft.set_stay(session, STAY)
    draft.select_room(session, RoomStub())
    draft.choose_offer(session, OfferChoice.explicit("suite-escape"))

    saved = load(session)
    assert saved.stay == STAY
    assert saved.room_type == "alma-suite"
    assert saved.offer == OfferChoice.explicit("suite-escape")
    assert set(session[draft.SESSION_KEY]) == {
        "check_in",
        "check_out",
        "guests",
        "room_type",
        "offer_mode",
        "offer_slug",
    }


def test_past_dates_are_dropped_and_other_choices_survive(session, monkeypatch):
    monkeypatch.setattr("apps.rooms.stay.hotel_today", lambda: TODAY)
    draft.set_stay(session, STAY)
    draft.choose_offer(session, NO_OFFER)

    later = load(session, today=date(2030, 1, 11))
    assert later.stay is None and later.check_in is None
    assert later.guests == 3 and later.offer == NO_OFFER


@pytest.mark.parametrize(
    "stored",
    [
        "junk",
        {"check_in": "soon", "check_out": 5, "guests": "2", "offer_mode": "free"},
        {"offer_mode": "explicit"},
    ],
)
def test_malformed_context_is_ignored(session, stored):
    session[draft.SESSION_KEY] = stored
    saved = load(session)
    assert saved.stay is None and saved.guests is None and saved.offer == AUTO


@pytest.mark.parametrize(
    "chosen, kept",
    [(OfferChoice.explicit("stay-longer"), AUTO), (NO_OFFER, NO_OFFER), (AUTO, AUTO)],
)
def test_browsing_rooms_drops_only_a_chosen_offer(session, monkeypatch, chosen, kept):
    monkeypatch.setattr("apps.rooms.stay.hotel_today", lambda: TODAY)
    draft.set_stay(session, STAY)
    draft.choose_offer(session, chosen)
    draft.browse_rooms(session)
    saved = load(session)
    assert saved.offer == kept and saved.stay == STAY


@pytest.mark.django_db
def test_context_survives_login_and_language_switch_but_not_logout(client, user):
    stay = future_stay()
    session = client.session
    draft.set_stay(session, stay)
    session.save()
    client.cookies["sessionid"] = session.session_key
    old_key = session.session_key

    client.post("/i18n/setlang/", {"language": "ar", "next": "/"})
    assert client.login(email=user.email, password="x-Long-pass-123")
    assert client.session.session_key != old_key  # rotated at login
    assert draft.load(client.session).stay == stay

    client.logout()
    assert draft.load(client.session).stay is None


def test_clear_removes_the_context(session):
    draft.choose_offer(session, NO_OFFER)
    draft.clear(session)
    assert draft.SESSION_KEY not in session
