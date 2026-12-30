"""Browser check of the phone input; needs a running server on a THROWAWAY database.

smoke_phone.py [URL]   SMOKE_BROWSER picks chromium (default), firefox or webkit

It creates its own guest through manage.py, with a random password.
"""

import os
import secrets
import subprocess  # nosec B404
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ENGINE = os.environ.get("SMOKE_BROWSER", "chromium")
EMAIL = f"phone-{secrets.token_hex(3)}@example.test"
PASSWORD = secrets.token_urlsafe(18)
CHECK_IN = datetime.now(ZoneInfo("Asia/Amman")).date() + timedelta(days=25)
STAY = f"/rooms/?check_in={CHECK_IN}&check_out={CHECK_IN + timedelta(days=2)}&guests=2"
AXE = Path("node_modules/axe-core/axe.min.js").read_text(encoding="utf-8")
AUDIT = """async () => (await axe.run(document, {runOnly: {type: "tag",
    values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]}})).violations
    .map(v => v.id + " " + v.nodes.slice(0, 2).map(n => n.target.join(" ")).join(" | "))"""
failures = []
passed = 0


def check(label, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(label)
        print("FAIL", label, detail)


def submit(page):
    with page.expect_navigation():
        page.locator("main form button[type=submit]").last.click()
    page.wait_for_load_state("load")


def open_page(browser, width, lang, **options):
    # Audits look at the settled page; the motion itself has smoke_motion.py.
    context = browser.new_context(
        viewport={"width": width, "height": 844}, reduced_motion="reduce", **options
    )
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    page = context.new_page()
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("console", lambda m: m.type == "error" and problems.append(m.text))
    page.goto(BASE + "/login/")
    page.fill("[name=username]", EMAIL)
    page.fill("[name=password]", PASSWORD)
    submit(page)
    return context, page, problems


def choose(page, search, iso2):
    page.locator(".iti__selected-country").click()
    page.locator(".iti__search-input").fill(search)
    page.locator(f".iti__country[data-iso2='{iso2}']").first.click()


def saved(page):
    page.goto(BASE + "/account/")
    number = page.locator("main dd.text-warmgray bdi")
    return number.inner_text() if number.count() else ""


def profile(browser, width, lang):
    label = f"{lang} {width}"
    context, page, problems = open_page(browser, width, lang)
    page.goto(BASE + "/account/edit/")
    phone = page.locator("[name=phone]")
    hidden = page.locator("[name=phone_country]")
    check(f"{label}: Jordan first", page.locator(".iti__selected-dial-code").inner_text() == "+962")

    widths = page.evaluate(
        "() => ['[name=full_name]', '[name=phone]'].map(s => document.querySelector(s).offsetWidth)"
    )
    check(f"{label}: as wide as the other fields", widths[0] == widths[1], widths)

    button = page.locator(".iti__selected-country")
    size = button.bounding_box()
    check(f"{label}: selector is a 44px target", size["height"] >= 44 and size["width"] >= 44, size)
    button.press("Enter")
    search = page.locator(".iti__search-input")
    search.wait_for(state="visible")
    check(f"{label}: search takes focus", search.evaluate("e => e === document.activeElement"))
    wanted = "المملكة المتحدة" if lang == "ar" else "United Kingdom"
    search.fill(wanted)
    gb = page.locator(".iti__country[data-iso2='gb']")
    check(f"{label}: search finds the country by name", gb.first.is_visible())
    box = page.locator(".iti__country-selector").bounding_box()
    check(
        f"{label}: list is on screen", box["x"] >= 0 and box["x"] + box["width"] <= width + 1, box
    )
    direction = search.evaluate("e => getComputedStyle(e).direction")
    check(
        f"{label}: list follows the page direction", direction == ("rtl" if lang == "ar" else "ltr")
    )
    page.evaluate(AXE)
    found = page.evaluate(AUDIT)
    check(f"{label}: axe with the list open", not found, found)
    search.press("ArrowDown")
    search.press("ArrowUp")
    search.press("Enter")
    check(f"{label}: chosen from the keyboard", hidden.input_value() == "GB", hidden.input_value())
    search.wait_for(state="hidden")
    button.press("Enter")
    page.keyboard.press("Escape")
    page.locator(".iti__search-input").wait_for(state="hidden")
    check(f"{label}: Escape closes the list", True)

    phone.fill("123")
    submit(page)
    check(f"{label}: wrong number is refused", page.locator(".error-text").first.is_visible())
    check(
        f"{label}: the country is remembered",
        page.locator("[name=phone_country]").input_value() == "GB",
    )
    page.evaluate(AXE)
    found = page.evaluate(AUDIT)
    check(f"{label}: axe with an error", not found, found)

    phone = page.locator("[name=phone]")
    phone.fill("07400 123456")
    with page.expect_navigation():
        page.locator(".lang summary:visible").click()
        page.locator(".lang button[name=language]").first.click()
    check(f"{label}: number kept over a language switch", phone.input_value() == "07400 123456")
    check(f"{label}: and its country", page.locator("[name=phone_country]").input_value() == "GB")
    with page.expect_navigation():
        page.locator(".lang summary:visible").click()
        page.locator(".lang button[name=language]").first.click()
    submit(page)
    check(f"{label}: saved in E.164", saved(page) == "+447400123456", saved(page))

    page.goto(BASE + "/account/edit/")
    check(
        f"{label}: saved number opens under its country",
        page.locator("[name=phone_country]").input_value() == "GB",
    )
    choose(page, "962", "jo")
    page.locator("[name=phone]").fill("079 000 0000")
    submit(page)
    check(f"{label}: Jordanian number saved", saved(page) == "+962790000000", saved(page))

    page.goto(BASE + "/account/edit/")
    page.locator("[name=phone]").fill("")
    submit(page)
    check(f"{label}: phone can still be left out", saved(page) == "")

    # Checkout: required, and kept on the way back from Payment.
    page.goto(BASE + STAY)
    page.goto(BASE + "/rooms/classic-room/stay/?from=search")
    page.goto(BASE + "/checkout/")
    page.check("[name=accept_terms]")
    submit(page)
    check(f"{label}: checkout needs a number", page.url.endswith("/checkout/"))
    page.evaluate("document.getAnimations().forEach(a => a.finish())")
    check(
        f"{label}: no sideways scroll",
        page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0,
    )
    page.evaluate(AXE)
    found = page.evaluate(AUDIT)
    check(f"{label}: axe on Checkout with errors", not found, found)
    choose(page, "+1", "us")
    page.locator("[name=guest_phone]").fill("(202) 555-0143")
    page.check("[name=accept_terms]")
    submit(page)
    check(f"{label}: goes on to payment", page.url.endswith("/payment/"), page.url)
    page.goto(BASE + "/checkout/")
    check(
        f"{label}: number is back after Payment",
        page.locator("[name=guest_phone_country]").input_value() == "US",
    )
    check(f"{label}: no script or console errors", not problems, problems)
    context.close()


def without_scripts(browser):
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(BASE + "/login/")
    page.fill("[name=username]", EMAIL)
    page.fill("[name=password]", PASSWORD)
    submit(page)
    page.goto(BASE + "/account/edit/")
    page.fill("[name=phone]", "079 000 0000")
    submit(page)
    check("no JavaScript: a Jordanian number is saved", saved(page) == "+962790000000", saved(page))
    context.close()


def main():
    setup = (
        "from apps.accounts.models import User; "
        f"User.objects.create_user('{EMAIL}', '{PASSWORD}', full_name='Lina Sample')"
    )
    env = os.environ | {"PYTHONPATH": os.getcwd()}
    subprocess.run([sys.executable, "manage.py", "shell", "-c", setup], check=True, env=env)  # nosec B603
    with sync_playwright() as playwright:
        browser = getattr(playwright, ENGINE).launch()
        for width in (320, 390, 1440):
            for lang in ("en", "ar"):
                profile(browser, width, lang)
        without_scripts(browser)
        browser.close()
    print(f"{ENGINE}: {passed} passed, {len(failures)} failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
