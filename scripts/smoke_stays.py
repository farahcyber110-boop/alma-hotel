"""Browser check of My Bookings and the admin, as a guest and as staff working on the same data.

smoke_stays.py URL   screenshots go to output/screens/05/ (not committed)

Run it against a seeded server on a THROWAWAY database: it creates a guest, a staff account,
bookings and a maintenance block. It creates the staff account through manage.py, so it must run
with the same settings and database as the server. Passwords are random on every run.
"""

import os
import re
import secrets
import subprocess  # nosec B404
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path("output/screens/05")
TODAY = datetime.now(ZoneInfo("Asia/Amman")).date()
RUN = secrets.token_hex(3)
GUEST = f"smoke-stays-{RUN}@example.test"
STAFF = f"smoke-desk-{RUN}@example.test"
BOSS = f"smoke-boss-{RUN}@example.test"
PASSWORD = secrets.token_urlsafe(18)
WIDTHS = {320: 700, 390: 844, 768: 1024, 1440: 900}

STATE = """() => {
    const root = document.documentElement;
    const small = [...document.querySelectorAll("a.btn, button.btn, .field, a.tab, nav a")]
        .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44)
        .map(e => e.textContent.trim().slice(0, 30));
    return { dir: root.dir, overflow: root.scrollWidth - root.clientWidth, small };
}"""

failures = []


def check(label, condition, detail=""):
    print("PASS" if condition else "FAIL", label, "" if condition else detail)
    if not condition:
        failures.append(label)


# Django's own admin/js/admin/RelatedObjectLookups.js listens for `unload`, which Chromium is
# retiring. It is the only console message ignored here.
DJANGO_UNLOAD = "Permissions policy violation: unload is not allowed in this document."


def watch(page):
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on(
        "console",
        lambda m: m.type == "error" and m.text != DJANGO_UNLOAD and problems.append(m.text),
    )
    return problems


def new_context(browser, lang="en", width=390, state=None):
    context = browser.new_context(
        viewport={"width": width, "height": WIDTHS[width]}, storage_state=state
    )
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    return context


def path(page):
    return page.url.removeprefix(BASE)


def submit(page, locator):
    with page.expect_navigation():
        locator.click()
    page.wait_for_load_state("load")


def body(page):
    return page.inner_text("body")


def make_staff():
    code = (
        "from apps.accounts.models import User;"
        "from apps.accounts.roles import ensure_staff_group;"
        f"u=User.objects.create_user('{STAFF}', '{PASSWORD}', full_name='Desk');"
        "u.is_staff=True; u.save(); u.groups.add(ensure_staff_group()[0])"
    )
    subprocess.run([sys.executable, "manage.py", "shell", "-c", code], check=True)  # nosec B603


def super_admin(browser):
    """The Super Admin's own screens, on a phone and a desktop, in both languages."""
    code = (
        "from apps.accounts.models import User;"
        f"User.objects.create_superuser('{BOSS}', '{PASSWORD}', full_name='Manager')"
    )
    subprocess.run([sys.executable, "manage.py", "shell", "-c", code], check=True)  # nosec B603
    context = new_context(browser)
    page = context.new_page()
    page.goto(f"{BASE}/admin/")
    page.fill("[name=username]", BOSS)
    page.fill("[name=password]", PASSWORD)
    submit(page, page.locator("#login-form [type=submit]"))
    state = without_language(context.storage_state())
    context.close()

    lists = {
        "settings": "/admin/core/hotelprofile/",
        "staff": "/admin/accounts/user/",
        "roomtypes": "/admin/rooms/roomtype/",
        "offers": "/admin/offers/offer/",
    }
    for lang in ("en", "ar"):
        for width in (390, 1440):
            context = new_context(browser, lang, width, state)
            page = context.new_page()
            problems = watch(page)
            addresses = {"index": "/admin/", "staff-add": "/admin/accounts/user/add/"}
            for name, address in lists.items():
                page.goto(BASE + address)
                row = page.locator("#result_list tbody th a").first
                addresses[name] = row.get_attribute("href")
            for name, address in addresses.items():
                response = page.goto(BASE + address)
                label = f"super-{name}-{lang}-{width}"
                seen = page.evaluate(STATE)
                check(f"{label} opens", response.status == 200, response.status)
                check(f"{label} direction", seen["dir"] == ("rtl" if lang == "ar" else "ltr"))
                check(f"{label} no sideways scroll", seen["overflow"] <= 0, seen["overflow"])
                check(f"{label} console", not problems, problems)
                page.screenshot(path=OUT / f"{label}.png", full_page=True)
            context.close()


def book(page, start, *, online=False):
    """Book a Classic Room `start` days from today and return the reference."""
    page.goto(f"{BASE}/rooms/classic-room/stay/")
    page.fill("[name=check_in]", str(TODAY + timedelta(days=start)))
    page.fill("[name=check_out]", str(TODAY + timedelta(days=start + 2)))
    submit(page, page.locator("main form button[type=submit]").first)
    page.get_by_role("link", name="Book Now").click()
    page.wait_for_load_state("load")
    page.fill("[name=guest_phone]", "+962 7 0000 0000")
    page.check("[name=accept_terms]")
    submit(page, page.locator("form[data-preserve] button[type=submit]"))
    if online:
        page.check("[value=online_simulation]")
    submit(page, page.locator("form[data-once] button[type=submit]"))
    return page.inner_text("#reference").strip()


def open_booking(admin, reference):
    admin.goto(f"{BASE}/admin/bookings/booking/?q={reference}")
    submit(admin, admin.locator("#result_list tbody th a").first)


def action(admin, label, **fields):
    submit(admin, admin.locator(".object-tools a", has_text=label))
    for name, value in fields.items():
        if value is True:
            admin.check(f"[name={name}]")
        else:
            admin.fill(f"[name={name}]", value)
    submit(admin, admin.locator(".submit-row [type=submit]"))


def offered(admin):
    return [t.strip() for t in admin.locator(".object-tools a").all_inner_texts()]


def journey(browser):
    guest_context = new_context(browser)
    guest = guest_context.new_page()
    guest_problems = watch(guest)

    guest.goto(f"{BASE}/my-bookings/")
    check("My Stays asks to sign in", path(guest) == "/login/?next=/my-bookings/", path(guest))
    guest.locator("main").get_by_role("link", name="Sign up").click()
    guest.fill("[name=full_name]", "Lina Sample")
    guest.fill("[name=email]", GUEST)
    guest.fill("[name=password1]", PASSWORD)
    guest.fill("[name=password2]", PASSWORD)
    guest.check("[name=accept_terms]")
    submit(guest, guest.locator("main form button[type=submit]"))
    check("sign-up returns to My Stays", path(guest) == "/my-bookings/", path(guest))
    check("empty state", "no upcoming stays" in body(guest))

    today = book(guest, 0)
    hotel = book(guest, 30)
    online = book(guest, 60, online=True)
    guest.get_by_role("link", name="View My Bookings").click()
    guest.wait_for_load_state("load")
    text = body(guest)
    check("three upcoming stays", all(r in text for r in (today, hotel, online)))
    guest.goto(f"{BASE}/my-bookings/{online}/")
    check("details offer sharing", guest.locator("a[data-share]").count() == 1)
    check("no guest cancel control", "Cancel booking" not in body(guest))

    make_staff()
    admin_context = new_context(browser, width=1440)
    admin = admin_context.new_page()
    admin_problems = watch(admin)
    admin.goto(f"{BASE}/admin/")
    admin.fill("[name=username]", STAFF)
    admin.fill("[name=password]", PASSWORD)
    submit(admin, admin.locator("#login-form [type=submit]"))
    index = body(admin)
    check("staff see bookings and guests", "Bookings" in index and "Guests" in index)
    check("staff do not see access settings", "Staff and access" not in index)

    open_booking(admin, today)
    check("arrival day offers no cancel", "Cancel booking" not in offered(admin), offered(admin))
    action(admin, "Check in")
    check("checked in", "Done: Check in." in body(admin))
    action(admin, "Record full payment")
    check("payment recorded", "Paid at the hotel" in body(admin))
    check("payment cannot be recorded twice", "Record full payment" not in offered(admin))
    action(admin, "Check out")
    check("checked out", "Done: Check out." in body(admin))

    open_booking(admin, online)
    action(admin, "Cancel booking", reason="Guest phoned")
    check("online booking refunded as a demo", "Refunded (demo)" in body(admin))

    open_booking(admin, hotel)
    action(admin, "Record full payment")
    action(admin, "Cancel booking", reason="Guest phoned")
    check("hotel money waits for a refund", "Manual refund pending" in body(admin))
    action(admin, "Record manual refund", handled=True, note="Returned in cash")
    check("manual refund recorded", "Refunded by the hotel" in body(admin))

    # Maintenance: refused over a sold night, accepted over a free one.
    open_booking(admin, today)
    room = admin.locator(".field-room .readonly").inner_text().strip()
    for start, accepted in ((0, False), (100, True)):
        admin.goto(f"{BASE}/admin/rooms/roomblock/add/")
        admin.select_option("#id_room", label=room)
        admin.fill("#id_start_date", str(TODAY + timedelta(days=start)))
        admin.fill("#id_end_date", str(TODAY + timedelta(days=start + 2)))
        admin.fill("#id_reason", "Painting")
        submit(admin, admin.locator("[name=_save]"))
        if accepted:
            check("maintenance block added", path(admin) == "/admin/rooms/roomblock/")
        else:
            check("maintenance over a sold night refused", "has a booking" in body(admin))

    # The guest sees it all on refresh.
    guest.goto(f"{BASE}/my-bookings/{online}/")
    check("guest sees the cancellation", "no longer a valid confirmation" in body(guest))
    check("guest sees the refund", "Refunded (demo)" in body(guest))
    check("cancelled cannot be shared", guest.locator("a[data-share]").count() == 0)
    guest.goto(f"{BASE}/confirmation/{online}/")
    check("old confirmation redirects", path(guest) == f"/my-bookings/{online}/", path(guest))
    response = guest.request.get(f"{BASE}/confirmation/{online}/pdf/")
    check("cancelled PDF is gone", response.status == 404, response.status)
    guest.goto(f"{BASE}/my-bookings/?tab=cancelled")
    check("cancelled tab", online in body(guest) and hotel in body(guest))
    guest.goto(f"{BASE}/my-bookings/?tab=past")
    check("early check-out is in Past", today in body(guest))

    check("no script errors, guest", not guest_problems, guest_problems)
    check("no script errors, admin", not admin_problems, admin_problems)
    # One upcoming stay, so that the first tab has a card to inspect.
    upcoming = book(guest, 45)

    states = guest_context.storage_state(), admin_context.storage_state()
    guest_context.close()
    admin_context.close()
    return states, {"upcoming": upcoming, "cancelled": online, "past": today}


def without_language(state):
    cookies = [c for c in state["cookies"] if c["name"] != "django_language"]
    return {"cookies": cookies, "origins": []}


def screens(browser, states, references):
    guest_state, admin_state = map(without_language, states)
    guest_pages = {
        "upcoming": "/my-bookings/",
        "past": "/my-bookings/?tab=past",
        "cancelled": "/my-bookings/?tab=cancelled",
        "details": f"/my-bookings/{references['upcoming']}/",
        "details-cancelled": f"/my-bookings/{references['cancelled']}/",
    }
    for lang in ("en", "ar"):
        direction = "rtl" if lang == "ar" else "ltr"
        for width in WIDTHS:
            context = new_context(browser, lang, width, guest_state)
            page = context.new_page()
            problems = watch(page)
            for name, address in guest_pages.items():
                page.goto(BASE + address)
                label = f"{name}-{lang}-{width}"
                seen = page.evaluate(STATE)
                check(f"{label} direction", seen["dir"] == direction, seen["dir"])
                check(f"{label} no sideways scroll", seen["overflow"] <= 0, seen["overflow"])
                check(f"{label} touch targets", not seen["small"], seen["small"])
                check(f"{label} console", not problems, problems)
                if width in (320, 390, 1440):
                    page.screenshot(path=OUT / f"{label}.png", full_page=True)
            context.close()

        # Native admin: phone and desktop.
        for width in (390, 1440):
            context = new_context(browser, lang, width, admin_state)
            page = context.new_page()
            problems = watch(page)
            page.goto(f"{BASE}/admin/bookings/booking/?q={references['upcoming']}")
            change = page.locator("#result_list tbody th a").first.get_attribute("href")
            record = re.sub(r"change/.*", "", change)
            for name, address in {
                "index": "/admin/",
                "list": "/admin/bookings/booking/",
                "booking": f"{record}change/",
                "cancel": f"{record}do/cancel/",
                "blocks": "/admin/rooms/roomblock/",
            }.items():
                response = page.goto(BASE + address)
                label = f"admin-{name}-{lang}-{width}"
                seen = page.evaluate(STATE)
                check(f"{label} opens", response.status == 200, response.status)
                check(f"{label} direction", seen["dir"] == direction, seen["dir"])
                check(f"{label} no sideways scroll", seen["overflow"] <= 0, seen["overflow"])
                check(f"{label} console", not problems, problems)
                page.screenshot(path=OUT / f"{label}.png", full_page=True)
            context.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
        screens(browser, *journey(browser))
        super_admin(browser)
        browser.close()
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
