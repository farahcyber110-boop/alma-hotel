"""Browser check of the behaviour added by UI refinement 02; needs a running, seeded server.

smoke_refinement.py URL

Run it against a THROWAWAY database: it signs up a guest. The password is random on every run.
"""

import os
import secrets
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
TODAY = datetime.now(ZoneInfo("Asia/Amman")).date()
CHECK_IN = TODAY + timedelta(days=90)
QUERY = f"check_in={CHECK_IN}&check_out={CHECK_IN + timedelta(days=4)}&guests=2"
EMAIL = f"refine-{secrets.token_hex(4)}@example.test"
PASSWORD = secrets.token_urlsafe(18)

failures = []


def check(label, condition, detail=""):
    print("PASS" if condition else "FAIL", label, "" if condition else detail)
    if not condition:
        failures.append(label)


def send(page, selector="main form button[type=submit]"):
    with page.expect_navigation():
        page.locator(selector).last.click()
    page.wait_for_load_state("load")
    page.wait_for_function("document.documentElement.classList.contains('js')")


def focused(page):
    return page.evaluate("document.activeElement.name || document.activeElement.className")


def invalid(page, name):
    return page.get_attribute(f"[name={name}]", "aria-invalid") == "true"


def new_page(browser, width=390, lang="en", **options):
    context = browser.new_context(viewport={"width": width, "height": 844}, **options)
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    return context, page, errors


def sign_up_and_forms(browser):
    context, page, errors = new_page(browser)
    page.goto(f"{BASE}/register/")

    # The language menu: Escape and the current language only close it.
    page.fill("[name=full_name]", "Kept Name")
    menu = page.locator(".lang")
    button = menu.locator("summary")
    button.press("Enter")
    check("keyboard opens the menu", menu.get_attribute("open") is not None)
    page.keyboard.press("Escape")
    check(
        "Escape closes it and keeps focus",
        menu.get_attribute("open") is None and button.evaluate("e => e === document.activeElement"),
    )
    button.click()
    menu.locator("[aria-current]").click()
    check(
        "current language only closes",
        menu.get_attribute("open") is None and page.input_value("[name=full_name]") == "Kept Name",
    )
    button.click()
    page.click("h1")
    check("outside press closes it", menu.get_attribute("open") is None)
    button.click()
    with page.expect_navigation():
        menu.locator("button[name=language]").click()
    check("choosing switches to Arabic", page.get_attribute("html", "dir") == "rtl")
    check("typed value survives", page.input_value("[name=full_name]") == "Kept Name")
    check("brand is Arabic", "ألمى" in page.inner_text("header"))
    button.press("Enter")
    page.keyboard.press("Tab")
    with page.expect_navigation():
        page.keyboard.press("Enter")
    check("keyboard switches back", page.get_attribute("html", "dir") == "ltr")

    # Password checklist.
    page.fill("[name=password1]", "1234")
    rule = lambda name: page.get_attribute(f"[data-rule={name}]", "class")  # noqa: E731
    check(
        "short and numeric: neither rule met", "text-success" not in rule("length") + rule("digits")
    )
    page.fill("[name=password1]", "abcdefgh12")
    check(
        "both local rules met",
        "text-success" in rule("length") and "text-success" in rule("digits"),
    )

    # Errors: focus, then cleared only when the browser can confirm the fix.
    page.fill("[name=full_name]", "")
    page.fill("[name=email]", "nope")
    page.fill("[name=password2]", "other")
    send(page)
    check("first invalid field has focus", focused(page) == "full_name", focused(page))
    check(
        "name, email, confirm marked",
        all(map(lambda n: invalid(page, n), ["full_name", "email", "password2"])),
    )
    page.fill("[name=full_name]", "Lina Sample")
    check("name error clears when filled", not invalid(page, "full_name"))
    page.fill("[name=email]", "still-wrong")
    check("email error stays while wrong", invalid(page, "email"))
    page.fill("[name=email]", EMAIL)
    check("email error clears when valid", not invalid(page, "email"))
    page.fill("[name=password1]", PASSWORD)
    page.fill("[name=password2]", PASSWORD)
    check("mismatch clears when equal", not invalid(page, "password2"))
    page.check("[name=accept_terms]")
    check("terms error clears when ticked", not invalid(page, "accept_terms"))
    send(page)
    check("account created", "/register/" not in page.url, page.url)

    # A server-only error is not cleared by typing.
    page.goto(f"{BASE}/account/edit/")
    block = page.locator("[data-email-confirm]")
    check("current password hidden until the email changes", not block.is_visible())
    page.fill("[name=email]", "changed@example.test")
    check("current password shown for a new email", block.is_visible())
    page.fill("[name=email]", EMAIL)
    check("and hidden again", not block.is_visible())
    page.fill("[name=email]", "changed@example.test")
    page.fill("[name=current_password]", "wrong-password")
    send(page)
    check(
        "wrong password: field shown and focused",
        focused(page) == "current_password",
        focused(page),
    )
    page.fill("[name=current_password]", PASSWORD)
    check("password error waits for the server", invalid(page, "current_password"))
    send(page)
    check("saved, with green feedback", page.locator(".notice-success").is_visible())

    # Checkout: details are kept across Edit; a changed stay must be accepted again.
    page.goto(f"{BASE}/rooms/?{QUERY}")
    page.goto(f"{BASE}/rooms/alma-suite/stay/?from=search")
    page.click("text=Book Now")
    page.fill("[name=guest_phone]", "+962 7 1111 1111")
    page.fill("[name=special_requests]", "Top floor")
    page.check("[name=accept_terms]")
    with page.expect_navigation():
        page.click("[data-keep-draft]")
    send(page, "form[data-keep-form] button[type=submit]")
    page.click("text=Book Now")
    page.wait_for_load_state("load")
    check(
        "phone kept after editing the stay",
        page.input_value("[name=guest_phone]").replace(" ", "") == "711111111",
    )
    check(
        "request kept after editing the stay",
        page.input_value("[name=special_requests]") == "Top floor",
    )
    check("terms are not ticked for the guest", not page.is_checked("[name=accept_terms]"))
    page.check("[name=accept_terms]")
    send(page)
    check("reaches payment", page.url.endswith("/payment/"), page.url)
    page.click("text=Online Payment (Demo)")
    check("whole card selects the method", page.is_checked("[value=online_simulation]"))
    send(page)
    steps = page.locator("ol[aria-label] .step-dot.bg-success").count()
    check("all three stages completed", steps == 3, steps)
    check("stepper has no links", page.locator("ol[aria-label] a").count() == 0)

    check("no script errors", not errors, errors)
    state = context.storage_state()
    context.close()
    return state


def layout(browser, state):
    context, page, _ = new_page(browser, 1440, storage_state=state)
    for address in ("/login/", "/terms/", "/my-bookings/?tab=past"):
        if address == "/login/":
            guest, visitor, _ = new_page(browser, 1440)
            visitor.goto(BASE + address)
            bottom = visitor.evaluate(
                "document.querySelector('footer').getBoundingClientRect().bottom"
            )
            check(f"footer at the bottom of {address}", bottom >= 843, bottom)
            guest.close()
            continue
        page.goto(BASE + address)
        bottom = page.evaluate("document.querySelector('footer').getBoundingClientRect().bottom")
        check(f"footer at or below the fold on {address}", bottom >= 843, bottom)

    page.goto(f"{BASE}/rooms/?{QUERY}")
    page.goto(f"{BASE}/rooms/alma-suite/stay/?from=search")
    left = page.locator("main form[data-keep-form]").bounding_box()
    right = page.locator("text=Your Stay Summary").bounding_box()
    check("stay: summary beside the form on desktop", right["x"] > left["x"] + left["width"] - 1)
    context.close()


def without_scripts(browser, state):
    context, page, _ = new_page(browser, storage_state=state, java_script_enabled=False)
    page.goto(f"{BASE}/account/edit/")
    check(
        "no JavaScript: current password is there",
        page.locator("[name=current_password]").is_visible(),
    )
    page.goto(f"{BASE}/help/")
    page.locator("details.faq summary").first.click()
    page.locator("details[open] p").first.wait_for()
    check("no JavaScript: FAQ opens", page.locator("details[open] p").first.is_visible())
    context.close()


with sync_playwright() as playwright:
    browser = playwright[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
    state = sign_up_and_forms(browser)
    layout(browser, state)
    without_scripts(browser, state)
    browser.close()
print(f"{len(failures)} failed")
sys.exit(1 if failures else 0)
