"""Screenshots of every guest screen in English and Arabic, with basic layout checks.

ui_screens.py URL NAME [width ...]   screenshots go to output/screens/ui02/NAME/ (not committed)

Run it against a seeded server on a THROWAWAY database, with the same settings and database as
the server: it creates two guests and some bookings through manage.py. Passwords are random.
"""

import os
import secrets
import subprocess  # nosec B404
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

BASE = sys.argv[1]
OUT = Path("output/screens/ui02") / sys.argv[2]
WIDTHS = [int(w) for w in sys.argv[3:]] or [390, 768, 1440]
HEIGHTS = {320: 700, 390: 844, 768: 1024, 1440: 900, 1920: 1080}
TODAY = datetime.now(ZoneInfo("Asia/Amman")).date()
CHECK_IN = TODAY + timedelta(days=20)
QUERY = f"check_in={CHECK_IN}&check_out={CHECK_IN + timedelta(days=4)}&guests=2"
RUN = secrets.token_hex(3)
GUEST = f"screens-{RUN}@example.test"
EMPTY = f"screens-empty-{RUN}@example.test"
PASSWORD = secrets.token_urlsafe(18)

# One booking of each kind. Dates are moved afterwards: only a throwaway database allows that.
SETUP = f"""
from datetime import timedelta
from apps.accounts.models import User
from apps.bookings.models import Booking, BookingStatus
from apps.core.dates import hotel_today
from apps.rooms.models import RoomType
from tests.booking_helpers import Checkout, stay_in

User.objects.create_user('{EMPTY}', '{PASSWORD}', full_name='Omar Empty')
user = User.objects.create_user(
    '{GUEST}', '{PASSWORD}', full_name='Lina Sample', phone='+962 7 0000 0000')
rooms = list(RoomType.objects.order_by('nightly_price'))
made = []
for number, (room, days) in enumerate(zip(rooms + rooms, (40, 50, 60, 70))):
    outcome = Checkout(
        user, room, stay_in(days, 2), key='{RUN}-%d' % number,
        special_requests='A quiet room, if possible.' if number == 0 else '',
    ).confirm()
    made.append(outcome.booking.pk)
today = hotel_today()
Booking.objects.filter(pk=made[1]).update(
    status=BookingStatus.CHECKED_IN, check_in=today, check_out=today + timedelta(days=2))
Booking.objects.filter(pk=made[2]).update(
    status=BookingStatus.CHECKED_OUT,
    check_in=today - timedelta(days=9), check_out=today - timedelta(days=7))
Booking.objects.filter(pk=made[3]).update(status=BookingStatus.CANCELLED)
"""

PUBLIC = {
    "home": "/",
    "rooms": "/rooms/",
    "search": f"/rooms/?{QUERY}",
    "room-detail": "/rooms/classic-room/",
    "stay-empty": "/rooms/premium-room/stay/",
    "offers": "/offers/",
    "offer-detail": "/offers/suite-escape/",
    "login": "/login/",
    "register": "/register/",
    "forgot": "/password-reset/",
    "help": "/help/",
    "terms": "/terms/",
    "privacy": "/privacy/",
}
MEMBER = {
    "account": "/account/",
    "profile-edit": "/account/edit/",
    "password": "/account/password/",  # nosec B105
    "bookings-upcoming": "/my-bookings/",
    "bookings-past": "/my-bookings/?tab=past",
    "bookings-cancelled": "/my-bookings/?tab=cancelled",
}
LOAD = """async () => {
    for (const img of document.images) img.loading = "eager";
    await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
    await document.fonts.ready;
}"""
STATE = """() => {
    const root = document.documentElement;
    const small = [...document.querySelectorAll(
        "a.btn, button.btn, .field, nav a, .menu-link, summary, .choice, .link-action,"
        + " .lang summary")]
        .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44)
        .map(e => e.textContent.trim().slice(0, 30));
    return { overflow: root.scrollWidth - root.clientWidth, small };
}"""

AXE = Path("node_modules/axe-core/axe.min.js").read_text(encoding="utf-8")
# WCAG 2.0 to 2.2, A and AA.
AUDIT = """async () => (await axe.run(document, {runOnly: {type: "tag",
    values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]}})).violations
    .map(v => v.id + " " + v.nodes.slice(0, 2).map(n => n.target.join(" ")).join(" | "))"""
problems = []


def shot(page, name, lang, width):
    page.evaluate(LOAD)
    state = page.evaluate(STATE)
    label = f"{name}-{lang}-{width}"
    if state["overflow"] > 0:
        problems.append(f"{label}: sideways scroll {state['overflow']}")
    if state["small"]:
        problems.append(f"{label}: small targets {state['small']}")
    page.screenshot(path=OUT / f"{label}.png", full_page=True)
    page.evaluate(AXE)
    problems.extend(f"{label} axe: {found}" for found in page.evaluate(AUDIT))


def context(browser, lang, width):
    made = browser.new_context(
        viewport={"width": width, "height": HEIGHTS[width]}, reduced_motion="reduce"
    )
    made.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    page = made.new_page()
    page.on("pageerror", lambda e: problems.append(f"{lang}-{width} script: {e}"))
    page.on(
        "console",
        lambda m: m.type == "error" and problems.append(f"{lang}-{width} console: {m.text}"),
    )
    return made, page


def submit(page, selector="main form button[type=submit]"):
    with page.expect_navigation():
        page.locator(selector).last.click()
    page.wait_for_load_state("load")


def sign_in(page, email):
    page.goto(f"{BASE}/login/")
    page.fill("[name=username]", email)
    page.fill("[name=password]", PASSWORD)
    submit(page)


def walk(browser, lang, width, turn):
    # Each walk books its own dates, so confirmations do not use up the suites.
    start = CHECK_IN + timedelta(days=5 * turn)
    query = f"check_in={start}&check_out={start + timedelta(days=4)}&guests=2"
    made, page = context(browser, lang, width)
    for name, address in PUBLIC.items():
        page.goto(BASE + address)
        shot(page, name, lang, width)

    page.goto(f"{BASE}/register/")
    page.fill("[name=email]", "not-an-address")
    page.fill("[name=password1]", "abcdefgh12")
    page.fill("[name=password2]", "different")
    submit(page)
    shot(page, "register-errors", lang, width)

    sign_in(page, GUEST)
    for name, address in MEMBER.items():
        page.goto(BASE + address)
        shot(page, name, lang, width)
    page.goto(f"{BASE}/my-bookings/")
    page.locator("main ul li a[href*='/my-bookings/ALMA-']").first.click()
    page.wait_for_load_state("load")
    shot(page, "booking-detail", lang, width)

    page.goto(f"{BASE}/rooms/?{query}")
    page.goto(f"{BASE}/rooms/alma-suite/stay/?from=search")
    shot(page, "stay-quote", lang, width)
    page.goto(f"{BASE}/checkout/")
    shot(page, "checkout", lang, width)
    page.fill("[name=guest_phone]", "12")
    submit(page)
    shot(page, "checkout-errors", lang, width)
    page.fill("[name=guest_phone]", "+962 7 0000 0000")
    page.check("[name=accept_terms]")
    submit(page)
    shot(page, "payment", lang, width)
    submit(page)
    shot(page, "confirmation", lang, width)
    made.close()

    made, page = context(browser, lang, width)
    sign_in(page, EMPTY)
    page.goto(f"{BASE}/my-bookings/")
    shot(page, "bookings-empty", lang, width)
    made.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    env = os.environ | {"PYTHONPATH": os.getcwd()}
    subprocess.run([sys.executable, "manage.py", "shell", "-c", SETUP], check=True, env=env)  # nosec B603
    with sync_playwright() as playwright:
        browser = playwright[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
        for turn, (width, lang) in enumerate((w, x) for w in WIDTHS for x in ("en", "ar")):
            walk(browser, lang, width, turn)
        browser.close()
    for problem in problems:
        print("PROBLEM", problem)
    print(f"{len(list(OUT.glob('*.png')))} screenshots in {OUT}, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
