"""Browser check of the discovery pages; needs a running, seeded server.

smoke_discovery.py [URL]   screenshots go to output/screens/02b/ (not committed)
"""

import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import Error, sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path("output/screens/02b")
TODAY = datetime.now(ZoneInfo("Asia/Amman")).date()
CHECK_IN = TODAY + timedelta(days=20)
CHECK_OUT = CHECK_IN + timedelta(days=4)
QUERY = f"check_in={CHECK_IN}&check_out={CHECK_OUT}&guests=2"
WIDTHS = {320: 700, 390: 844, 768: 1024, 1440: 900, 1920: 1080}

# name -> addresses visited in order; the last one is captured.
PAGES = {
    "home": ["/"],
    "rooms": ["/rooms/"],
    "search": [f"/rooms/?{QUERY}"],
    "rooms-offer": ["/rooms/?offer=stay-longer"],
    "detail": ["/rooms/classic-room/"],
    "stay-empty": ["/rooms/classic-room/stay/"],
    "stay-quote": [f"/rooms/?{QUERY}", "/rooms/alma-suite/stay/?from=search"],
    "stay-ineligible": [
        f"/rooms/?check_in={TODAY}&check_out={TODAY + timedelta(days=1)}&guests=2",
        "/rooms/classic-room/?offer=book-early",
        "/rooms/classic-room/stay/",
    ],
    "stay-capacity": [f"/rooms/?{QUERY[:-1]}4", "/rooms/classic-room/stay/"],
    "offers": ["/offers/"],
    "offer-detail": ["/offers/suite-escape/"],
}

LOAD_IMAGES = """async () => {
    for (const img of document.images) img.loading = "eager";
    await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
    await document.fonts.ready;
}"""
STATE = """() => {
    const root = document.documentElement;
    const small = [...document.querySelectorAll("a.btn, button.btn, .field, nav a")]
        .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44)
        .map(e => e.textContent.trim().slice(0, 30));
    return {
        dir: root.dir,
        overflow: root.scrollWidth - root.clientWidth,
        clipped: [...document.querySelectorAll("input[type=date]")]
            .filter(e => e.offsetParent && e.clientWidth < 140).map(e => e.name),
        broken: [...document.images].filter(i => i.checkVisibility() && !i.naturalWidth)
            .map(i => i.src),
        small,
    };
}"""

failures = []


def watch(page):
    problems = []
    page.on("console", lambda m: m.type == "error" and problems.append(m.text))
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("response", lambda r: r.status >= 400 and problems.append(f"{r.status} {r.url}"))
    return problems


def new_context(browser, lang, width):
    context = browser.new_context(viewport={"width": width, "height": WIDTHS[width]})
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    return context


def check(label, condition, detail=""):
    print("PASS" if condition else "FAIL", label, "" if condition else detail)
    if not condition:
        failures.append(label)


def capture(browser):
    for lang in ("en", "ar"):
        for width, height in WIDTHS.items():
            for name, paths in PAGES.items():
                context = new_context(browser, lang, width)
                page = context.new_page()
                problems = watch(page)
                for path in paths:
                    page.goto(BASE + path, wait_until="networkidle")
                page.evaluate(LOAD_IMAGES)
                state = page.evaluate(STATE)
                full = page.evaluate("document.documentElement.scrollHeight")
                # A tall viewport keeps fixed bars at the bottom instead of mid-image.
                page.set_viewport_size({"width": width, "height": max(height, full)})
                page.screenshot(path=str(OUT / f"{name}-{lang}-{width}.png"))
                ok = (
                    state["dir"] == ("rtl" if lang == "ar" else "ltr")
                    and state["overflow"] <= 0
                    and not state["broken"]
                    and not state["small"]
                    and not state["clipped"]
                    and not problems
                )
                check(f"{name} {lang} {width}", ok, f"{state} {problems}")
                context.close()


def eventually(label, condition, timeout=3000):
    """The page updates after the click returns, so give the condition a moment."""
    deadline = time.monotonic() + timeout / 1000
    while True:
        try:
            met = condition()
        except Error:  # the page is mid-navigation
            met = False
        if met or time.monotonic() > deadline:
            return check(label, met)
        time.sleep(0.05)


def journey(browser, lang, width):
    label = f"journey {lang} {width}"
    context = new_context(browser, lang, width)
    page = context.new_page()
    problems = watch(page)

    # Search first: Home, results, edit panel, room, sticky button, quote.
    page.goto(BASE + "/", wait_until="networkidle")
    if width < 768:
        dots = page.locator("[data-dot]")
        check(f"{label}: three carousel dots", dots.count() == 3)
        dots.nth(2).click()
        eventually(
            f"{label}: last dot selects the last room",
            lambda: dots.nth(2).get_attribute("aria-current") == "true",
        )
    page.fill("#id_check_in", CHECK_IN.isoformat())
    later = page.input_value("#id_check_out")
    check(f"{label}: check-out follows check-in", later > CHECK_IN.isoformat(), later)
    page.fill("#id_check_out", CHECK_OUT.isoformat())
    page.click("button[name=search]")
    page.wait_for_url("**/rooms/?check_in=*")
    page.wait_for_load_state("networkidle")
    editor = page.locator("#search-editor")
    check(f"{label}: editor starts closed", not editor.is_visible())
    page.click("[aria-controls=search-editor]")
    editor.wait_for(state="visible", timeout=3000)
    check(f"{label}: Edit opens the editor", editor.is_visible())
    page.click("a[href='/rooms/classic-room/?from=search']")
    page.wait_for_url("**/classic-room/**")
    page.wait_for_load_state("networkidle")

    # Gallery: thumbnails, full screen, arrows, Escape and focus return.
    thumbs = page.locator("[data-thumb]")
    thumbs.nth(1).click()
    page.wait_for_timeout(700)
    counter = page.locator("[x-ref=track] + p [x-text]")
    eventually(f"{label}: thumbnail moves the gallery", lambda: counter.inner_text() == "2")
    slide = page.locator("[data-slide='1'] button")
    slide.click()
    dialog = page.get_by_role("dialog")
    eventually(f"{label}: full screen opens", dialog.is_visible)
    page.wait_for_timeout(200)
    check(
        f"{label}: focus is inside the viewer",
        page.evaluate("!!document.activeElement.closest('[role=dialog]')"),
    )
    page.keyboard.press("ArrowLeft" if lang == "ar" else "ArrowRight")
    position = dialog.locator("bdi [x-text]")
    eventually(f"{label}: arrow key shows the next photo", lambda: position.inner_text() == "3")
    for _ in range(8):
        page.keyboard.press("Tab")
    check(
        f"{label}: Tab stays inside the viewer",
        page.evaluate("!!document.activeElement.closest('[role=dialog]')"),
    )
    page.screenshot(path=str(OUT / f"viewer-{lang}-{width}.png"))
    page.keyboard.press("Escape")
    eventually(f"{label}: Escape closes it", lambda: not dialog.is_visible())
    page.wait_for_timeout(200)
    check(
        f"{label}: focus returns to the photo", slide.evaluate("e => e === document.activeElement")
    )

    eventually(
        f"{label}: gallery matches its photo after closing", lambda: counter.inner_text() == "2"
    )
    page.screenshot(path=str(OUT / f"detail-viewport-{lang}-{width}.png"))
    page.click("aside a.btn-primary")
    page.wait_for_url("**/stay/**")
    check(
        f"{label}: dates arrive prefilled", page.input_value("#id_check_in") == CHECK_IN.isoformat()
    )
    check(f"{label}: quote is 289.000", page.get_by_text("289.000 JOD").is_visible())

    # Changing a date hides the old quote until it is checked again.
    page.fill("#id_check_out", (CHECK_OUT + timedelta(days=1)).isoformat())
    eventually(
        f"{label}: stale quote is hidden", lambda: not page.get_by_text("289.000 JOD").is_visible()
    )
    page.click("form[data-keep-form] button[type=submit]")
    page.wait_for_load_state("networkidle")
    check(f"{label}: new quote is 361.250", page.get_by_text("361.250 JOD").is_visible())

    # Offer choice applies as soon as it is picked.
    page.check("input[value=none]")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(300)
    eventually(
        f"{label}: regular price is 425.000",
        lambda: page.locator("dd", has_text="425.000 JOD").count() == 2,
    )
    page.wait_for_load_state("networkidle")

    # A half-filled form survives the language switch.
    typed = (CHECK_OUT + timedelta(days=3)).isoformat()
    page.fill("#id_check_out", typed)
    with page.expect_navigation():
        page.click("header .lang summary")
        page.click("header button[name=language]")
    page.wait_for_load_state("networkidle")
    check(f"{label}: language switched", page.evaluate("document.documentElement.lang") != lang)
    check(f"{label}: unsent date kept", page.input_value("#id_check_out") == typed)
    check(f"{label}: no console errors", not problems, problems)
    context.close()

    # Offer first: list, details, direct to the suite, quote keeps the offer.
    context = new_context(browser, lang, width)
    page = context.new_page()
    page.goto(BASE + "/offers/", wait_until="networkidle")
    page.click("a.link-arrow[href='/offers/suite-escape/']")
    page.click("article a.btn-primary")
    page.wait_for_url("**/alma-suite/?offer=suite-escape")
    page.click("aside a.btn-primary")
    page.fill("#id_check_in", CHECK_IN.isoformat())
    page.fill("#id_check_out", CHECK_OUT.isoformat())
    page.click("form[data-keep-form] button[type=submit]")
    page.wait_for_load_state("networkidle")
    check(
        f"{label}: offer route keeps Suite Escape",
        page.is_checked("input[value=suite-escape]")
        and page.get_by_text("648.000 JOD").is_visible(),
    )
    context.close()


with sync_playwright() as p:
    OUT.mkdir(parents=True, exist_ok=True)
    browser = p[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
    capture(browser)
    for lang, width in (("en", 390), ("ar", 390), ("en", 1440), ("ar", 1440)):
        journey(browser, lang, width)
    browser.close()

print(f"{len(failures)} failures")
sys.exit(1 if failures else 0)
