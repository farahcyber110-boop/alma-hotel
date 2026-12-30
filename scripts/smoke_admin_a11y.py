"""Keyboard and screen-reader checks of the themed admin, in both languages.

smoke_admin_a11y.py URL   (SMOKE_BROWSER=firefox or webkit for another engine)

Run it against a seeded server on a THROWAWAY database: it creates a Super Admin, adds amenities
and deletes room photos. It runs with the same settings and database as the server.
"""

import os
import re
import subprocess  # nosec B404
import sys

import smoke_stays as stays
from playwright.sync_api import sync_playwright

BASE = stays.BASE
check = stays.check

# Icons still exposed, controls with no name, and things a mouse can press but a keyboard cannot.
FAULTS = """() => {
    const exposed = [...document.querySelectorAll(".material-symbols-outlined")]
        .filter(e => !e.closest("[aria-hidden=true]")).map(e => e.textContent.trim());
    const focusable = "a[href], button, input, select, textarea, [tabindex]";
    const mouse = [...document.querySelectorAll("body *")]
        .filter(e => [...e.attributes].some(a =>
            /^(x-on:click|@click)/.test(a.name) && !a.name.includes("outside")))
        .filter(e => e.checkVisibility() && !e.matches(focusable)
            && !e.querySelector(focusable) && !e.closest(focusable))
        .map(e => e.outerHTML.slice(0, 120));
    const icons = e => {
        const copy = e.cloneNode(true);
        copy.querySelectorAll("[aria-hidden=true], .material-symbols-outlined")
            .forEach(i => i.remove());
        return copy.textContent.trim();
    };
    const unnamed = [...document.querySelectorAll("a[href], button, [role=button]")]
        .filter(e => e.checkVisibility() && !icons(e) && !e.title
            && !e.getAttribute("aria-label") && !e.getAttribute("aria-labelledby")
            && !e.querySelector("img[alt]:not([alt='']), [title]:not([title=''])"))
        .map(e => e.outerHTML.slice(0, 120));
    // A switch's knob is drawn by the box itself: it must never come out as an icon's name.
    const words = [...document.querySelectorAll("input[type=checkbox]:checked")]
        .filter(e => {
            const drawn = getComputedStyle(e, "::after");
            return drawn.content.includes("_") && !drawn.fontFamily.includes("Material");
        })
        .map(e => e.name);
    return { exposed, mouse, unnamed, words };
}"""


def tab_to(page, selector, limit=150):
    """Press Tab until the focus is on the first element matching the selector."""
    page.evaluate("() => document.activeElement.blur()")
    for _ in range(limit):
        page.keyboard.press("Tab")
        if page.evaluate("s => document.activeElement === document.querySelector(s)", selector):
            return True
    return False


def inspect(page, label):
    faults = page.evaluate(FAULTS)
    check(f"{label} icons are hidden", not faults["exposed"], faults["exposed"][:5])
    check(f"{label} controls are named", not faults["unnamed"], faults["unnamed"][:3])
    check(f"{label} nothing is mouse-only", not faults["mouse"], faults["mouse"][:3])
    check(f"{label} no icon is printed as a word", not faults["words"], faults["words"][:3])


def sign_in(browser):
    code = (
        "from apps.accounts.models import User;"
        f"User.objects.create_superuser('{stays.BOSS}', '{stays.PASSWORD}', full_name='M')"
    )
    subprocess.run([sys.executable, "manage.py", "shell", "-c", code], check=True)  # nosec B603
    context = stays.new_context(browser)
    page = context.new_page()
    page.goto(f"{BASE}/admin/")
    page.fill("[name=username]", stays.BOSS)
    page.fill("[name=password]", stays.PASSWORD)
    stays.submit(page, page.locator("#login-form [type=submit]"))
    state = stays.without_language(context.storage_state())
    context.close()
    return state


def pages_and_names(page, problems, label):
    addresses = [
        "/admin/",
        "/admin/bookings/booking/",
        "/admin/rooms/room/add/",
        "/admin/rooms/roomtype/add/",
        "/admin/rooms/roomtype/1/change/",
        "/admin/offers/offer/1/change/",
        "/admin/auth/group/add/",
        "/admin/accounts/user/add/",
    ]
    for address in addresses:
        page.goto(BASE + address)
        page.wait_for_load_state("load")
        inspect(page, f"{label} {address}")
    helps = page.goto(f"{BASE}/admin/auth/group/add/") and page.locator(".help-tooltip")
    helps.first.wait_for(state="attached")
    roles = helps.evaluate_all("all => all.map(e => e.getAttribute('role'))")
    check(f"{label} picker help has a role", roles and set(roles) == {"img"}, roles)
    check(f"{label} console", not problems, problems)


def related_menu(page, label):
    """Open the menu beside a related field, move through it, leave it, and use it."""
    page.goto(f"{BASE}/admin/rooms/room/add/")
    opener = "[data-id=related-widget-wrapper-room_type] button[aria-expanded]"
    check(f"{label} related menu reached by Tab", tab_to(page, opener))
    name = page.locator(opener).get_attribute("aria-label")
    check(f"{label} related menu named", bool(name and name.strip()), name)
    menu = page.locator("#related-widget-wrapper-room_type")
    inside = "() => !!document.activeElement.closest('#related-widget-wrapper-room_type')"

    page.keyboard.press("Enter")
    menu.wait_for(state="visible")
    page.wait_for_function(inside)
    check(f"{label} related menu takes the focus", page.evaluate(inside))
    for _ in range(4):
        page.keyboard.press("Tab")
    check(f"{label} Tab stays in the menu", page.evaluate(inside))
    page.keyboard.press("Escape")
    menu.wait_for(state="hidden")
    page.wait_for_function("s => document.activeElement === document.querySelector(s)", arg=opener)
    check(f"{label} Escape returns to the button", True)

    # With a record chosen, its change and view links work too.
    page.select_option("#id_room_type", index=1)
    page.keyboard.press("Enter")
    menu.wait_for(state="visible")
    linked = menu.locator("a[href]").evaluate_all("all => all.map(a => a.id)")
    check(
        f"{label} change, add and view are links",
        {"change_id_room_type", "add_id_room_type", "view_id_room_type"} <= set(linked),
        linked,
    )
    page.keyboard.press("Escape")


def popup_saves(page, label, run):
    """Add a related record in the theme's modal form, then leave another, by keyboard only."""
    page.goto(f"{BASE}/admin/rooms/roomtype/add/")
    opener = "[data-id=related-widget-wrapper-amenities] button[aria-expanded]"
    at_opener = "s => document.activeElement === document.querySelector(s)"
    in_form = """() => {
        const frame = document.activeElement;
        // The form can hold the focus while still loading: wait until the modal is on screen.
        return window.Alpine.$data(document.body).openModal && frame.tagName === "IFRAME"
            && !!frame.contentDocument.activeElement.closest("#content-main");
    }"""

    def open_form():
        check(f"{label} amenities menu reached by Tab", tab_to(page, opener))
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.activeElement.id === 'add_id_amenities'")
        page.keyboard.press("Enter")
        page.wait_for_function(in_form)
        check(f"{label} modal form takes the focus", True)

    open_form()
    form = page.frame_locator("iframe.related-modal-frame")
    name = f"Sample {run}"
    boxes = form.locator("#content-main input[type=text]:visible:enabled")
    for index in range(boxes.count()):
        boxes.nth(index).fill(name)
    boxes.first.press("Enter")
    page.wait_for_function(
        "n => [...document.querySelectorAll('select[id^=id_amenities] option')]"
        ".some(o => o.textContent.includes(n))",
        arg=name,
    )
    check(f"{label} modal save adds the record to the form", True)
    page.wait_for_function(at_opener, arg=opener)
    check(f"{label} save returns to the button", True)

    open_form()
    page.keyboard.press("Escape")
    page.locator("#modal-content").wait_for(state="hidden")
    page.wait_for_function(at_opener, arg=opener)
    check(f"{label} Escape closes the form and returns to the button", True)


def photo_delete(page, label):
    """Tick a photo's delete box with the keyboard and save."""
    page.goto(f"{BASE}/admin/rooms/roomtype/")
    links = page.locator("#result_list tbody th a")
    addresses = [links.nth(i).get_attribute("href") for i in range(links.count())]
    boxes = "input.delete[name^=images-]"
    for address in addresses:
        page.goto(BASE + address)
        before = page.locator(boxes).count()
        if before > 1:
            break
    check(f"{label} a room type has photos to delete", before > 1, before)
    box = f"input.delete[name=images-{before - 1}-DELETE]"
    check(f"{label} delete box reached by Tab", tab_to(page, box, limit=300))
    page.keyboard.press("Space")
    check(f"{label} delete box ticked", page.locator(box).is_checked())
    stays.submit(page, page.locator("[name=_continue]"))
    after = page.locator(boxes).count()
    check(f"{label} photo deleted on save", after == before - 1, f"{before} -> {after}")


def header_controls(page, label, width):
    """Filters, the account menu and Log out, without a mouse."""
    page.goto(f"{BASE}/admin/bookings/booking/")
    check(f"{label} Filters reached by Tab", tab_to(page, "button.filter-open-button"))
    page.keyboard.press("Enter")
    page.locator("#changelist-filter").wait_for(state="visible")
    check(f"{label} Filters open", True)

    page.goto(f"{BASE}/admin/")
    if width < 1024:
        toggle = page.locator("#header-inner button, #header-inner [role=button]").first
        toggle.focus()
        page.keyboard.press("Enter")
    menu = "[data-alma-user-menu]"
    page.locator(menu).wait_for(state="visible")
    check(f"{label} account menu reached by Tab", tab_to(page, menu))
    page.keyboard.press("Enter")
    log_out = page.locator("#logout-form [type=submit], form[action$='/logout/'] [type=submit]")
    log_out.first.wait_for(state="visible")
    log_out.first.focus()
    stays.submit(page, _Enter(page))
    check(f"{label} signs out", page.goto(f"{BASE}/admin/") and "/login/" in page.url, page.url)


class _Enter:
    """Lets submit() wait for the navigation that the Enter key starts."""

    def __init__(self, page):
        self.click = lambda: page.keyboard.press("Enter")


def main():
    engine = os.environ.get("SMOKE_BROWSER", "chromium")
    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch()
        state = sign_in(browser)
        run = re.sub(r"\W", "", stays.RUN)
        for lang in ("en", "ar"):
            for width in (390, 1440):
                context = stays.new_context(browser, lang, width, state)
                page = context.new_page()
                page.set_default_timeout(20000)
                problems = stays.watch(page)
                label = f"{lang}-{width}"
                pages_and_names(page, problems, label)
                related_menu(page, label)
                popup_saves(page, label, f"{run} {label}")
                if width == 1440:
                    photo_delete(page, label)
                context.close()
        # Signing out ends the session, so each of these signs in afresh.
        for lang in ("en", "ar"):
            for width in (390, 1440):
                context = stays.new_context(browser, lang, width)
                page = context.new_page()
                page.set_default_timeout(20000)
                page.goto(f"{BASE}/admin/")
                page.fill("[name=username]", stays.BOSS)
                page.fill("[name=password]", stays.PASSWORD)
                stays.submit(page, page.locator("#login-form [type=submit]"))
                header_controls(page, f"{lang}-{width}", width)
                context.close()
        browser.close()
    print(len(stays.failures), "failed")
    sys.exit(1 if stays.failures else 0)


if __name__ == "__main__":
    main()
