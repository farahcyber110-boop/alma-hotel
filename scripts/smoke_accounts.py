"""Browser check of accounts and help; needs a running, seeded development server.

smoke_accounts.py URL   screenshots go to output/screens/03/ (not committed)

It signs up one throwaway guest, smoke-guest@example.test. Delete that account
before running the script again.
"""

import os
import secrets
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path("output/screens/03")
TODAY = datetime.now(ZoneInfo("Asia/Amman")).date()
CHECK_IN = TODAY + timedelta(days=20)
QUERY = f"check_in={CHECK_IN}&check_out={CHECK_IN + timedelta(days=2)}&guests=2"
STAY = "/rooms/classic-room/stay/"
EMAIL = "smoke-guest@example.test"
PASSWORD = secrets.token_urlsafe(18)  # new on every run, never stored
NAME = "Lina Sample"
WIDTHS = {320: 700, 390: 844, 768: 1024, 1440: 900}

GUEST_PAGES = {
    "login": "/login/",
    "register": "/register/",
    "forgot": "/password-reset/",
    "forgot-sent": "/password-reset/sent/",
    "reset-invalid": "/reset/MQ/set-password/",
    "help": "/help/",
    "terms": "/terms/",
    "privacy": "/privacy/",
}
MEMBER_PAGES = {
    "account": "/account/",
    "profile-edit": "/account/edit/",
    "change-password": "/account/password/",
    "stay-signed-in": STAY,
}

STATE = """() => {
    const root = document.documentElement;
    const small = [...document.querySelectorAll(
        "a.btn, button.btn, .field, nav a, .menu-link, summary, [data-reveal]")]
        .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44)
        .map(e => e.textContent.trim().slice(0, 30));
    return {
        dir: root.dir,
        overflow: root.scrollWidth - root.clientWidth,
        unlabelled: [...document.querySelectorAll("input:not([type=hidden]), select")]
            .filter(e => e.offsetParent && !e.labels.length && !e.ariaLabel).map(e => e.name),
        small,
    };
}"""

failures = []


def check(label, condition, detail=""):
    print("PASS" if condition else "FAIL", label, "" if condition else detail)
    if not condition:
        failures.append(label)


def watch(page):
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("console", lambda m: m.type == "error" and problems.append(m.text))
    return problems


def new_context(browser, lang="en", width=390, state=None):
    context = browser.new_context(
        viewport={"width": width, "height": WIDTHS[width]}, storage_state=state
    )
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    return context


def switch_language(page):
    page.locator(".lang summary:visible").first.click()
    with page.expect_navigation():
        page.locator(".lang button[name=language]").first.click()
    page.wait_for_load_state("load")


def path(page):
    return page.url.removeprefix(BASE)


def flows(browser):
    context = new_context(browser)
    page = context.new_page()
    problems = watch(page)

    # A guest picks a stay, is asked to sign in, and signs up without losing it.
    page.goto(f"{BASE}/rooms/?{QUERY}")
    page.goto(f"{BASE}{STAY}?from=search")
    page.get_by_role("link", name="Book Now").click()
    page.get_by_role("link", name="Sign up").click()
    check("sign-up keeps the return address", "next=" in page.url, page.url)
    check("sign-up reminds the guest of the stay", "Classic Room" in page.inner_text("main"))

    page.fill("[name=full_name]", NAME)
    page.fill("[name=email]", EMAIL)
    page.fill("[name=password1]", PASSWORD)
    reveal = page.locator("[data-reveal]").first
    reveal.click()
    check("password can be shown", page.get_attribute("[name=password1]", "type") == "text")
    switch_language(page)
    check("form is Arabic after the switch", page.get_attribute("html", "dir") == "rtl")
    check(
        "typed name and email survive the switch",
        page.input_value("[name=full_name]") == NAME and page.input_value("[name=email]") == EMAIL,
    )
    check("password is not kept", page.input_value("[name=password1]") == "")
    switch_language(page)

    page.fill("[name=password1]", PASSWORD)
    page.fill("[name=password2]", PASSWORD)
    page.check("[name=accept_terms]")
    with page.expect_navigation():
        page.locator("main form button[type=submit]").click()
    page.wait_for_load_state("load")
    check("sign-up continues to checkout", path(page) == "/checkout/", path(page))
    check("checkout shows the stay", "Classic Room" in page.inner_text("main"))
    page.goto(f"{BASE}{STAY}?from=search")
    check("stay is still there", page.input_value("[name=check_in]") == str(CHECK_IN))
    check("signed in: no booking yet", "No room is held" in page.inner_text("main"))

    # Sign out, fail once, then sign in.
    page.goto(f"{BASE}/account/")
    page.get_by_role("button", name="Log Out").click()
    page.wait_for_load_state("load")
    page.goto(f"{BASE}/account/")
    check("private page asks to sign in", path(page) == "/login/?next=/account/", path(page))
    page.fill("[name=username]", EMAIL)
    page.fill("[name=password]", "not-the-password")
    with page.expect_navigation():
        page.locator("main form button[type=submit]").click()
    page.wait_for_load_state("load")
    check("wrong password is explained", "incorrect" in page.inner_text("main"))
    page.screenshot(path=OUT / "login-error-en-390.png", full_page=True)
    page.fill("[name=password]", PASSWORD)
    with page.expect_navigation():
        page.locator("main form button[type=submit]").click()
    page.wait_for_load_state("load")
    check("sign-in returns to the account", path(page) == "/account/", path(page))

    page.goto(f"{BASE}/help/")
    page.locator("details.faq summary").first.click()
    page.locator("details[open] p").first.wait_for()
    check("FAQ answer opens", page.locator("details[open] p").first.is_visible())
    check("no script or console errors in the flows", not problems, problems)

    state = context.storage_state()
    context.close()
    return state


def capture(browser, state):
    for lang in ("en", "ar"):
        for width in WIDTHS:
            for group, pages in (("guest", GUEST_PAGES), ("member", MEMBER_PAGES)):
                saved = None
                if group == "member":
                    saved = {
                        "cookies": [c for c in state["cookies"] if c["name"] != "django_language"],
                        "origins": [],
                    }
                context = new_context(browser, lang, width, saved)
                for name, address in pages.items():
                    page = context.new_page()
                    problems = watch(page)
                    if name == "stay-signed-in":
                        page.goto(f"{BASE}/rooms/?{QUERY}")
                    response = page.goto(BASE + address)
                    label = f"{name}-{lang}-{width}"
                    check(f"{label} status", response.status == 200, response.status)
                    seen = page.evaluate(STATE)
                    check(f"{label} direction", seen["dir"] == ("rtl" if lang == "ar" else "ltr"))
                    check(f"{label} no sideways scroll", seen["overflow"] <= 0, seen["overflow"])
                    check(f"{label} touch targets", not seen["small"], seen["small"])
                    check(f"{label} labels", not seen["unlabelled"], seen["unlabelled"])
                    check(f"{label} console", not problems, problems)
                    if width in (390, 1440) or (width == 320 and name in ("register", "account")):
                        page.screenshot(path=OUT / f"{label}.png", full_page=True)
                    page.close()
                context.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
        capture(browser, flows(browser))
        browser.close()
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
