"""Browser check of checkout, payment, confirmation and sharing.

smoke_booking.py URL   screenshots and PDFs go to output/screens/04/ (not committed)

Run it against a seeded server on a THROWAWAY database: it signs up a guest and makes real
bookings, which the application never deletes. The script adds its guest to the payment-failure
group through manage.py, so it must run with the same settings and database as the server.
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
OUT = Path("output/screens/04")
TODAY = datetime.now(ZoneInfo("Asia/Amman")).date()
EMAIL = f"smoke-{secrets.token_hex(4)}@example.test"
PASSWORD = secrets.token_urlsafe(18)  # new on every run, never stored
WIDTHS = {320: 700, 390: 844, 768: 1024, 1440: 900}
STAY = "/rooms/classic-room/stay/"

# Stands in for a phone's share sheet. window.shareResult chooses what the person does.
SHARE_SHEET = """
  window.shared = [];
  window.shareResult = "ok";
  navigator.canShare = (data) => Boolean(data.files);
  navigator.share = async (data) => {
    window.shared.push(data.files.map((f) => [f.name, f.type, f.size]));
    if (window.shareResult !== "ok") throw new DOMException("x", window.shareResult);
  };
"""
STATE = """() => {
    const root = document.documentElement;
    const small = [...document.querySelectorAll("a.btn, button.btn, .field, .pay-card, nav a")]
        .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44)
        .map(e => e.textContent.trim().slice(0, 30));
    return {
        dir: root.dir,
        overflow: root.scrollWidth - root.clientWidth,
        unlabelled: [...document.querySelectorAll("input:not([type=hidden]), textarea, select")]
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


def inspect(page, name, lang, width, problems):
    label = f"{name}-{lang}-{width}"
    seen = page.evaluate(STATE)
    check(f"{label} direction", seen["dir"] == ("rtl" if lang == "ar" else "ltr"))
    check(f"{label} no sideways scroll", seen["overflow"] <= 0, seen["overflow"])
    check(f"{label} touch targets", not seen["small"], seen["small"])
    check(f"{label} labels", not seen["unlabelled"], seen["unlabelled"])
    check(f"{label} console", not problems, problems)
    if width in (320, 390, 1440):
        page.screenshot(path=OUT / f"{label}.png", full_page=True)


def new_context(browser, lang="en", width=390, state=None):
    context = browser.new_context(
        viewport={"width": width, "height": WIDTHS[width]},
        storage_state=state,
        accept_downloads=True,
    )
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    return context


def path(page):
    return page.url.removeprefix(BASE)


def submit(page, locator):
    with page.expect_navigation():
        locator.click()
    page.wait_for_load_state("load")


def choose_stay(page, days, nights=2):
    page.goto(BASE + STAY)
    page.fill("[name=check_in]", str(TODAY + timedelta(days=days)))
    page.fill("[name=check_out]", str(TODAY + timedelta(days=days + nights)))
    submit(page, page.locator("main form button[type=submit]").first)


def fill_checkout(page):
    page.fill("[name=guest_phone]", "+962 7 0000 0000")
    page.check("[name=accept_terms]")
    submit(page, page.locator("form[data-preserve] button[type=submit]"))


def confirm_button(page):
    return page.locator("form[data-once] button[type=submit]")


def decline_payments(on):
    action = "add" if on else "remove"
    code = (
        "from django.contrib.auth.models import Group;"
        "from apps.accounts.models import User;"
        "from apps.payments.services import FAILURE_GROUP as name;"
        f"User.objects.get(email='{EMAIL}').groups.{action}(Group.objects.get(name=name))"
    )
    subprocess.run([sys.executable, "manage.py", "shell", "-c", code], check=True)  # nosec B603


def journeys(browser):
    context = new_context(browser)
    context.add_init_script(SHARE_SHEET)
    page = context.new_page()
    problems = watch(page)

    # Guest: choose a stay, Book Now, sign up, return to Checkout.
    choose_stay(page, 30, nights=4)
    page.get_by_role("link", name="Book Now").click()
    page.get_by_role("link", name="Sign up").click()
    page.fill("[name=full_name]", "Lina Sample")
    page.fill("[name=email]", EMAIL)
    page.fill("[name=password1]", PASSWORD)
    page.fill("[name=password2]", PASSWORD)
    page.check("[name=accept_terms]")
    submit(page, page.locator("main form button[type=submit]"))
    check("sign-up returns to checkout", path(page) == "/checkout/", path(page))

    page.fill("[name=special_requests]", "A quiet room, please.\nغرفة هادئة من فضلكم.")
    page.fill("[name=guest_phone]", "+962 7 0000 0000")
    page.locator(".lang summary:visible").click()
    with page.expect_navigation():
        page.locator("button[name=language]").click()
    check("checkout switches to Arabic", page.get_attribute("html", "dir") == "rtl")
    check(
        "typed details survive the switch",
        "quiet room" in page.input_value("[name=special_requests]"),
    )
    page.locator(".lang summary:visible").click()
    with page.expect_navigation():
        page.locator("button[name=language]").click()
    fill_checkout(page)
    check("continues to payment", path(page) == "/payment/", path(page))
    check("pay at hotel is preselected", page.is_checked("[value=pay_at_hotel]"))
    check("no card fields", page.locator("input[name*=card]").count() == 0)
    page.check("[value=online_simulation]")
    label = confirm_button(page).filter(has_text="Simulate")
    page.wait_for_function(
        "document.querySelector('form[data-once] button').innerText.startsWith('Simulate')"
    )
    check("button follows the method", "Confirm Booking" not in label.inner_text())

    # A declined simulated payment, then a successful retry.
    decline_payments(True)
    submit(page, confirm_button(page))
    check("decline is explained", "declined" in page.inner_text("main"))
    check("online stays selected", page.is_checked("[value=online_simulation]"))
    inspect(page, "payment-declined", "en", 390, problems)
    decline_payments(False)

    # A double press makes one booking.
    with page.expect_navigation():
        confirm_button(page).dblclick()
    page.wait_for_load_state("load")
    check("lands on the confirmation", path(page).startswith("/confirmation/"), path(page))
    confirmation = path(page)
    reference = page.inner_text("#reference").strip()
    check("paid by simulation", "Paid (Demo)" in page.inner_text("main"))

    # Only Chromium lets a script read the clipboard back.
    readable = context.browser.browser_type.name == "chromium"
    if readable:
        context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.get_by_role("button", name="Copy").click()
    page.wait_for_function("document.getElementById('copy-status').textContent !== ''")
    if readable:
        check("reference is copied", page.evaluate("navigator.clipboard.readText()") == reference)

    share = page.get_by_role("link", name="Share Confirmation")
    page.wait_for_load_state("networkidle")
    downloads = []
    page.on("download", downloads.append)
    share.click()
    page.wait_for_function("window.shared.length === 1")
    name, kind, size = page.evaluate("window.shared[0][0]")
    check("shares the PDF file", (name, kind) == (f"{reference}.pdf", "application/pdf"), name)
    check("shared file has content", size > 10_000, size)
    page.evaluate("window.shareResult = 'AbortError'")
    share.click()
    page.wait_for_timeout(800)
    check("closing the share sheet downloads nothing", not downloads)
    page.evaluate("window.shareResult = 'NotAllowedError'")
    with page.expect_download() as fallback:
        share.click()
    check("a share error downloads", fallback.value.suggested_filename == f"{reference}.pdf")
    check("still on the confirmation", path(page) == confirmation)
    check("no script or console errors", not problems, problems)

    # Without file sharing, the same control downloads.
    plain = new_context(browser, state=context.storage_state())
    plain.add_init_script("navigator.canShare = undefined;")
    other = plain.new_page()
    other.goto(BASE + confirmation)
    with other.expect_download() as download:
        other.get_by_role("link", name="Share Confirmation").click()
    saved = OUT / "confirmation-en.pdf"
    download.value.save_as(saved)
    check("unsupported sharing downloads a PDF", saved.read_bytes().startswith(b"%PDF"))
    plain.close()

    # Pay at Hotel.
    choose_stay(page, 60)
    page.get_by_role("link", name="Book Now").click()
    page.wait_for_load_state("load")
    fill_checkout(page)
    submit(page, confirm_button(page))
    check("hotel booking is unpaid", "Total due at hotel" in page.inner_text("main"))
    hotel_confirmation = path(page)

    page.context.add_cookies([{"name": "django_language", "value": "ar", "url": BASE}])
    arabic = page.request.get(f"{BASE}{hotel_confirmation}pdf/")
    (OUT / "confirmation-ar.pdf").write_bytes(arabic.body())
    check("Arabic PDF", arabic.ok and arabic.body().startswith(b"%PDF"))

    state = context.storage_state()
    context.close()
    return state, confirmation


def screens(browser, state, confirmation):
    state = {
        "cookies": [c for c in state["cookies"] if c["name"] != "django_language"],
        "origins": [],
    }
    for lang in ("en", "ar"):
        for width in WIDTHS:
            context = new_context(browser, lang, width, state)
            page = context.new_page()
            problems = watch(page)
            choose_stay(page, 90)
            page.goto(f"{BASE}/checkout/")
            inspect(page, "checkout", lang, width, problems)
            fill_checkout(page)
            inspect(page, "payment", lang, width, problems)
            page.goto(BASE + confirmation)
            inspect(page, "confirmation", lang, width, problems)
            context.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
        screens(browser, *journeys(browser))
        browser.close()
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
