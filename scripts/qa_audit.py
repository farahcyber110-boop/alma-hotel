"""Audit every page: layout, links, images, focus, axe rules and leftover English in Arabic.

qa_audit.py URL [path/to/axe.min.js]

Writes output/qa/06/audit.json and screenshots (not committed). Run it against a seeded server on a
THROWAWAY database, with the same settings as the server: it creates accounts and bookings.
Without the axe path the accessibility rules are reported as NOT RUN.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import smoke_stays as stays
from playwright.sync_api import sync_playwright

BASE = stays.BASE
AXE = sys.argv[2] if len(sys.argv) > 2 else None
OUT = Path("output/qa/06")
WIDTHS = {320: 700, 375: 760, 390: 844, 430: 900, 768: 1024, 1024: 768, 1440: 900, 1920: 1080}
AXE_WIDTHS = (390, 1440)
SHOT_WIDTHS = (320, 390, 1440)
stays.WIDTHS.update(WIDTHS)

STATE = """() => {
    const root = document.documentElement;
    const seen = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true });
    const small = [...document.querySelectorAll(
        "a.btn, button.btn, .field, a.tab, nav a, main button, [type=checkbox], [type=radio]")]
        .filter(seen)
        .filter(e => {
            // A checkbox or radio is as large as the label around it.
            const box = (e.closest("label") || e).getBoundingClientRect();
            return box.height > 1 && (box.height < 44 || box.width < 24);
        })
        .map(e => (e.getAttribute("aria-label") || e.textContent || e.name || "")
            .trim().slice(0, 40));
    const images = [...document.images].filter(seen)
        .filter(i => i.complete && i.naturalWidth === 0).map(i => i.getAttribute("src"));
    const clipped = [...document.querySelectorAll("main *, header *, nav *")]
        .filter(e => seen(e) && e.children.length === 0 && e.textContent.trim())
        .filter(e => {
            const s = getComputedStyle(e);
            return s.overflow === "hidden" && e.scrollWidth > e.clientWidth + 1
                && e.clientWidth > 1;
        })
        .map(e => e.textContent.trim().slice(0, 40));
    const links = [...document.querySelectorAll("a")].map(a => a.getAttribute("href"));
    return { dir: root.dir, lang: root.lang, overflow: root.scrollWidth - root.clientWidth,
             small, images, clipped, links };
}"""

# Text a person reads or hears: visible text, plus labels for assistive technology.
TEXT = """() => {
    const out = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
        const node = walker.currentNode, parent = node.parentElement;
        if (!parent || /^(SCRIPT|STYLE|TEMPLATE)$/.test(parent.tagName)) continue;
        if (!parent.checkVisibility({ visibilityProperty: true })) continue;
        if (node.textContent.trim()) out.push(node.textContent.trim());
    }
    for (const e of document.querySelectorAll("[aria-label], [alt], [placeholder], [title]"))
        for (const name of ["aria-label", "alt", "placeholder", "title"])
            if (e.getAttribute(name)) out.push(e.getAttribute(name));
    out.push(document.title);
    return out;
}"""

FOCUS = """() => {
    const e = document.activeElement;
    if (!e || e === document.body) return null;
    const ring = s => (s.outlineStyle !== "none" && parseFloat(s.outlineWidth) > 0)
        || s.boxShadow !== "none";
    const label = e.closest("label");
    const visible = ring(getComputedStyle(e)) || (label && ring(getComputedStyle(label)))
        || (e.nextElementSibling && ring(getComputedStyle(e.nextElementSibling)));
    return { name: e.tagName + " " + (e.getAttribute("aria-label") || e.textContent
        || e.name || "").trim().slice(0, 30), visible: !!visible };
}"""

findings = defaultdict(set)  # problem -> pages where it was seen
english = defaultdict(set)  # leftover Latin text on Arabic pages -> pages
links = {}
counts = defaultdict(int)


def note(kind, detail, label):
    findings[f"{kind}: {detail}"].add(label)


def latin(text):
    """Latin words left after removing what is meant to stay: names, codes, addresses, units."""
    text = re.sub(r"\S+@\S+|https?://\S+|ALMA-\w+|smoke-\S+", " ", text)
    text = re.sub(r"\b(ALMA|JOD|English|Wi-Fi|PDF|UTC|WebP|JPEG|PNG|MB)\b", " ", text)
    return " ".join(re.findall(r"[A-Za-z][A-Za-z'’]+", text))


def inspect(page, label, lang, width, problems, *, status=None, expect=200, guest=True):
    counts["page views"] += 1
    if status is not None and status != expect:
        note("status", f"{status}, expected {expect}", label)
    state = page.evaluate(STATE)
    if state["dir"] != ("rtl" if lang == "ar" else "ltr") or not state["lang"].startswith(lang):
        note("direction", f"{state['lang']}/{state['dir']}", label)
    if state["overflow"] > 0:
        note("sideways scroll", f"{state['overflow']}px", label)
    for name in state["images"]:
        note("broken image", name, label)
    for text in state["clipped"]:
        note("clipped text", text, label)
    if guest and width < 1024:
        for name in state["small"]:
            note("small touch target", name, label)
    for href in state["links"]:
        if href is None or href in ("", "#") or href.startswith("javascript:"):
            note("dead link", repr(href), label)
        elif href.startswith("/"):
            links.setdefault(href, label)
    for message in problems:
        if not (status and status >= 400 and "Failed to load resource" in message):
            note("console", message[:120], label)
    problems.clear()
    if lang == "ar" and width == 390:
        for text in page.evaluate(TEXT):
            if words := latin(text):
                english[words].add(label)
    if AXE and width in AXE_WIDTHS:
        page.add_script_tag(path=AXE)
        result = page.evaluate(
            """async () => (await axe.run(document, { runOnly: { type: "tag", values:
                ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] } })).violations
                .map(v => ({ id: v.id, impact: v.impact,
                             nodes: v.nodes.slice(0, 4).map(n => n.target.join(" ")) }))"""
        )
        counts["axe runs"] += 1
        for violation in result:
            for node in violation["nodes"]:
                note(f"axe {violation['impact']} {violation['id']}", node, label)
    if width in SHOT_WIDTHS:
        page.screenshot(path=OUT / f"{label}.png", full_page=True)


def keyboard(page, label):
    """Tab through the page: every stop must show where the focus is."""
    seen = []
    for _ in range(60):
        page.keyboard.press("Tab")
        stop = page.evaluate(FOCUS)
        if stop is None:
            break
        if stop["name"] in seen[-1:]:
            continue
        seen.append(stop["name"])
        if not stop["visible"]:
            note("focus not visible", stop["name"], label)
    counts["keyboard walks"] += 1


def context_for(browser, lang, width, state=None):
    context = stays.new_context(browser, lang, width, state)
    page = context.new_page()
    page.set_default_timeout(20000)
    return context, page, stays.watch(page)


def sign_in_state(browser, address, fields):
    context = stays.new_context(browser)
    page = context.new_page()
    page.goto(BASE + address)
    for name, value in fields.items():
        page.fill(f"[name={name}]", value)
    stays.submit(page, page.locator("main [type=submit], #login-form [type=submit]").first)
    state = stays.without_language(context.storage_state())
    context.close()
    return state


def setup(browser):
    """A guest with a draft, upcoming, past and cancelled bookings; a staff and a Super Admin."""
    context, page, _ = context_for(browser, "en", 390)
    page.goto(f"{BASE}/register/")
    for name, value in [
        ("full_name", "Lina Sample"),
        ("email", stays.GUEST),
        ("password1", stays.PASSWORD),
        ("password2", stays.PASSWORD),
    ]:
        page.fill(f"[name={name}]", value)
    page.check("[name=accept_terms]")
    stays.submit(page, page.locator("main form button[type=submit]"))
    references = {
        "today": stays.book(page, 0),
        "upcoming": stays.book(page, 45),
        "cancelled": stays.book(page, 60, online=True),
    }
    stays.make_staff()
    code = (
        "from apps.accounts.models import User;"
        "from apps.bookings import lifecycle;"
        "from apps.bookings.models import Booking;"
        "from apps.rooms.models import Room;"
        f"boss=User.objects.create_superuser('{stays.BOSS}', '{stays.PASSWORD}', full_name='M');"
        f"get=lambda r: Booking.objects.get(reference=r).pk;"
        f"lifecycle.check_in(get('{references['today']}'), boss);"
        f"lifecycle.record_payment(get('{references['today']}'), boss);"
        f"lifecycle.check_out(get('{references['today']}'), boss);"
        f"lifecycle.cancel(get('{references['cancelled']}'), boss, 'Guest phoned');"
        "from apps.rooms import services;"
        "import datetime as d;"
        "from apps.core.dates import hotel_today;"
        "services.create_room_block(Room.objects.last(), hotel_today()+d.timedelta(200),"
        " hotel_today()+d.timedelta(202), reason='Painting', actor=boss)"
    )
    stays.subprocess.run(  # nosec B603
        [sys.executable, "manage.py", "shell", "-c", code], check=True
    )
    # Leave a stay chosen, so Checkout and Payment can be opened.
    page.goto(f"{BASE}/rooms/classic-room/stay/")
    page.fill("[name=check_in]", str(stays.TODAY + stays.timedelta(days=20)))
    page.fill("[name=check_out]", str(stays.TODAY + stays.timedelta(days=24)))
    stays.submit(page, page.locator("main form button[type=submit]").first)
    page.get_by_role("link", name="Book Now").click()
    page.wait_for_load_state("load")
    page.fill("[name=guest_phone]", "+962 7 0000 0000")
    page.check("[name=accept_terms]")
    stays.submit(page, page.locator("form[data-preserve] button[type=submit]"))
    guest = stays.without_language(context.storage_state())
    context.close()
    return guest, references


def public_pages():
    pages = {
        "home": "/",
        "home-errors": "/?search=1&check_in=2020-01-01&check_out=2019-01-01&guests=9",
        "rooms": "/rooms/",
        "room": "/rooms/classic-room/",
        "suite": "/rooms/alma-suite/",
        "stay": "/rooms/classic-room/stay/",
        "offers": "/offers/",
        "offer": "/offers/suite-escape/",
        "help": "/help/",
        "terms": "/terms/",
        "privacy": "/privacy/",
        "login": "/login/",
        "register": "/register/",
        "reset": "/password-reset/",
        "reset-sent": "/password-reset/sent/",
        "reset-bad-link": "/reset/MQ/not-a-token/",
        "reset-done": "/reset/done/",
    }
    return {name: (address, 200) for name, address in pages.items()} | {
        "not-found": ("/no-such-page/", 404)
    }


def private_pages(references):
    upcoming, cancelled = references["upcoming"], references["cancelled"]
    pages = {
        "checkout": "/checkout/",
        "payment": "/payment/",
        "confirmation": f"/confirmation/{upcoming}/",
        "bookings": "/my-bookings/",
        "bookings-past": "/my-bookings/?tab=past",
        "bookings-cancelled": "/my-bookings/?tab=cancelled",
        "booking": f"/my-bookings/{upcoming}/",
        "booking-cancelled": f"/my-bookings/{cancelled}/",
        "account": "/account/",
        "profile": "/account/edit/",
        "password": "/account/password/",  # nosec B105
    }
    return {name: (address, 200) for name, address in pages.items()} | {
        "booking-not-mine": ("/my-bookings/ALMA-ZZZZZZ/", 404)
    }


def guest_pages(browser, lang, width, pages, state, audience):
    context, page, problems = context_for(browser, lang, width, state)
    for name, (address, expect) in pages.items():
        response = page.goto(BASE + address)
        label = f"{name}-{audience}-{lang}-{width}"
        inspect(page, label, lang, width, problems, status=response.status, expect=expect)
        if width in AXE_WIDTHS:
            keyboard(page, label)
    context.close()


FORMS = {
    # name: (address, what to fill, signed in)
    "login-wrong": ("/login/", {"username": "nobody@example.test", "password": "wrong"}, False),  # nosec B105
    "register-empty": ("/register/", {}, False),
    "reset-empty": ("/password-reset/", {}, False),
    "stay-bad-dates": (
        "/rooms/classic-room/stay/",
        {"check_in": "2020-01-02", "check_out": "2020-01-01"},
        False,
    ),
    "profile-empty": ("/account/edit/", {"full_name": "", "email": "not-an-address"}, True),
    "password-wrong": ("/account/password/", {}, True),
    "checkout-empty": ("/checkout/", {"guest_name": "", "guest_phone": "abc"}, True),
}


def form_errors(browser, lang, width, guest_state):
    """Submit bad input, past the browser's own checks, and inspect what the server answers."""
    for name, (address, fields, signed_in) in FORMS.items():
        context, page, problems = context_for(
            browser, lang, width, guest_state if signed_in else None
        )
        page.goto(BASE + address)
        form = page.locator("main form").filter(has=page.locator("[type=submit]")).first
        form.evaluate("f => f.noValidate = true")
        for field, value in fields.items():
            box = form.locator(f"[name={field}]")
            if box.count():
                box.evaluate("(e, v) => { e.removeAttribute('min'); e.value = v; }", value)
        stays.submit(page, form.locator("[type=submit]").first)
        label = f"error-{name}-{lang}-{width}"
        inspect(page, label, lang, width, problems)
        if not page.locator("[role=alert], .field-error, .errorlist, [aria-invalid=true]").count():
            note("no error shown", name, label)
        context.close()


def dialogs(browser, lang, width):
    """The photo viewer: opens from the keyboard, keeps focus, Escape closes and returns it."""
    context, page, problems = context_for(browser, lang, width)
    page.goto(f"{BASE}/rooms/classic-room/")
    label = f"dialog-room-{lang}-{width}"
    gallery = page.locator("[x-data=gallery]")
    dialog = gallery.locator("[role=dialog]")
    openers = gallery.locator("button:visible")
    opener = None
    for index in range(openers.count()):
        candidate = openers.nth(index)
        candidate.focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(200)
        if dialog.is_visible():
            opener = candidate
            break
    if opener is None:
        note("dialog", "no button opens it from the keyboard", label)
        context.close()
        return
    inside = "() => !!document.activeElement.closest('[role=dialog]')"
    if not page.evaluate(inside):
        note("dialog", "focus is not inside", label)
    inspect(page, label, lang, width, problems)
    for _ in range(8):
        page.keyboard.press("Tab")
        if not page.evaluate(inside):
            note("dialog", "Tab leaves it", label)
            break
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    if dialog.is_visible():
        note("dialog", "Escape did not close it", label)
    elif not opener.evaluate("e => e === document.activeElement"):
        note("dialog", "focus did not return", label)
    counts["dialogs"] += 1
    context.close()


def admin_addresses(browser, state):
    """Every list, add, change and action page the account can reach."""
    context, page, _ = context_for(browser, "en", 1440, state)
    page.goto(f"{BASE}/admin/")
    lists = page.eval_on_selector_all(
        "#content th[scope=row] a", "all => all.map(a => a.getAttribute('href'))"
    )
    adds = page.eval_on_selector_all(
        "#content a.addlink", "all => all.map(a => a.getAttribute('href'))"
    )
    found = {"index": "/admin/", "own-password": "/admin/password_change/"}
    for address in lists:
        name = address.strip("/").split("/", 1)[1].replace("/", "-")
        found[f"{name}-list"] = address
        page.goto(BASE + address)
        row = page.locator("#result_list tbody th a")
        if row.count():
            found[f"{name}-change"] = row.first.get_attribute("href").split("?")[0]
    for address in adds:
        found[address.strip("/").split("/", 1)[1].replace("/", "-")] = address
    page.goto(f"{BASE}/admin/bookings/booking/?status__exact=confirmed")
    record = page.locator("#result_list tbody th a").first.get_attribute("href").split("change/")[0]
    found["booking-open"] = f"{record}change/"
    found["booking-cancel"] = f"{record}do/cancel/"
    found["booking-payment"] = f"{record}do/record-payment/"
    context.close()
    return found


def admin_pages(browser, lang, width, pages, state, role):
    context, page, problems = context_for(browser, lang, width, state)
    for name, address in pages.items():
        response = page.goto(BASE + address)
        label = f"admin-{role}-{name}-{lang}-{width}"
        inspect(page, label, lang, width, problems, status=response.status, guest=False)
    context.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        guest, references = setup(browser)
        login = "/admin/login/?next=/admin/"
        staff = sign_in_state(browser, login, {"username": stays.STAFF, "password": stays.PASSWORD})
        boss = sign_in_state(browser, login, {"username": stays.BOSS, "password": stays.PASSWORD})
        staff_pages = admin_addresses(browser, staff)
        boss_pages = admin_addresses(browser, boss)
        for lang in ("en", "ar"):
            for width in WIDTHS:
                guest_pages(browser, lang, width, public_pages(), None, "anon")
                guest_pages(browser, lang, width, private_pages(references), guest, "guest")
            for width in AXE_WIDTHS:
                form_errors(browser, lang, width, guest)
                dialogs(browser, lang, width)
                context, page, problems = context_for(browser, lang, width)
                page.goto(f"{BASE}/admin/login/")
                inspect(page, f"admin-login-{lang}-{width}", lang, width, problems, guest=False)
                context.close()
                admin_pages(browser, lang, width, staff_pages, staff, "staff")
                admin_pages(browser, lang, width, boss_pages, boss, "super")
            print("finished", lang, flush=True)

        # Every internal link seen anywhere must lead somewhere.
        context = stays.new_context(browser, state=guest)
        for href, seen_on in sorted(links.items()):
            address = href.split("#")[0]
            if address.startswith(("/admin", "/media")):
                continue
            response = context.request.get(BASE + address, max_redirects=5)
            counts["links followed"] += 1
            if response.status >= 400:
                note("broken link", f"{href} -> {response.status}", seen_on)
        context.close()
        browser.close()

    report = {
        "counts": dict(counts),
        "axe": "run" if AXE else "NOT RUN",
        "findings": {k: sorted(v)[:6] + [f"({len(v)} total)"] for k, v in findings.items()},
        "english_on_arabic": {k: sorted(v)[:3] for k, v in english.items()},
    }
    (OUT / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(report["counts"]))
    print(len(findings), "distinct findings;", len(english), "English strings on Arabic pages")


if __name__ == "__main__":
    main()
