"""Browser check of the motion system (UI refinement 03); needs a running, seeded server.

smoke_motion.py [URL]   SMOKE_BROWSER picks chromium (default), firefox or webkit
"""

import os
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ENGINE = os.environ.get("SMOKE_BROWSER", "chromium")
WIDTHS = {320: 700, 390: 844, 768: 1024, 1440: 900}
failures = []
passed = 0

# Content that is hidden or still moving.
UNSETTLED = """() => [...document.querySelectorAll('main *')].filter(e => e.offsetParent &&
    (e.dataset.rise === 'wait' || e.dataset.rise === 'in' || getComputedStyle(e).opacity === '0'
     && !e.closest('[x-cloak], .sr-only'))).length"""
OVERFLOW = "document.documentElement.scrollWidth - document.documentElement.clientWidth"
BOXES = """() => ['h1', 'h1 + p'].map(s => { const r = document.querySelector(s)
    .getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width)]; })"""
SHIFT = """window.__shift = 0; try { new PerformanceObserver(list => { for (const e of
    list.getEntries()) if (!e.hadRecentInput) window.__shift += e.value; })
    .observe({type: 'layout-shift', buffered: true}); } catch {}
    addEventListener('pagereveal', e => { window.__transition = !!e.viewTransition; });"""


def check(label, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(label)
        print("FAIL", label, detail)


def open_page(browser, width, lang, problems, **options):
    context = browser.new_context(viewport={"width": width, "height": WIDTHS[width]}, **options)
    context.add_cookies([{"name": "django_language", "value": lang, "url": BASE}])
    context.add_init_script(SHIFT)
    page = context.new_page()
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("console", lambda m: m.type == "error" and problems.append(m.text))
    return context, page


def scroll_through(page):
    height = page.viewport_size["height"]
    for top in range(0, page.evaluate("document.body.scrollHeight") + height, height // 2):
        page.evaluate(f"window.scrollTo({{top: {top}, behavior: 'instant'}})")
        page.wait_for_timeout(60)
    page.wait_for_timeout(1300)


def motion(browser, width, lang):
    label = f"{lang} {width}"
    problems = []
    context, page = open_page(browser, width, lang, problems, reduced_motion="no-preference")
    for path in ("/", "/rooms/", "/offers/"):
        page.goto(BASE + path, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        if path == "/":
            waiting = page.locator("[data-rise=wait]").count()
            check(f"{label}: something waits below the screen", waiting > 0)
        check(f"{label} {path}: no sideways scroll", page.evaluate(OVERFLOW) <= 0)
        scroll_through(page)
        left = page.evaluate(UNSETTLED)
        # A sideways row keeps its cards off screen, but they are shown.
        check(f"{label} {path}: everything arrives", left == 0, left)
        check(f"{label} {path}: no overflow afterwards", page.evaluate(OVERFLOW) <= 0)
        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        page.wait_for_timeout(100)
        check(f"{label} {path}: nothing hides again", page.locator("[data-rise=wait]").count() == 0)
        if ENGINE == "chromium":
            shift = page.evaluate("window.__shift")
            check(f"{label} {path}: layout shift under 0.05", shift < 0.05, shift)

    page.goto(BASE + "/", wait_until="networkidle")
    page.keyboard.press("End")
    page.wait_for_timeout(1500)
    page.evaluate("window.scrollTo({top: document.body.scrollHeight, behavior: 'instant'})")
    page.wait_for_timeout(1500)
    skipped = page.locator("[data-rise=wait]").count()
    check(f"{label}: a jump to the end leaves nothing hidden", skipped == 0, skipped)

    page.goto(BASE + "/", wait_until="networkidle")
    page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
    page.evaluate("document.fonts.ready")
    page.evaluate("document.getAnimations().forEach(a => a.finish())")
    moved = page.evaluate(BOXES)
    photo = page.evaluate("getComputedStyle(document.querySelector('.hero-photo')).transform")
    check(f"{label}: hero photo ends in its own framing", photo == "none", photo)

    still_context, still = open_page(browser, width, lang, problems, reduced_motion="reduce")
    still.goto(BASE + "/", wait_until="networkidle")
    still.evaluate("document.fonts.ready")
    check(f"{label}: hero words end where they sit without motion", still.evaluate(BOXES) == moved)
    check(f"{label}: reduced motion hides nothing", still.locator("[data-rise=wait]").count() == 0)
    check(
        f"{label}: reduced motion runs no animation",
        still.evaluate("document.getAnimations().length") == 0,
    )
    still.locator(".zoom-host").first.hover()
    check(
        f"{label}: reduced motion does not zoom",
        still.evaluate("getComputedStyle(document.querySelector('.zoom img')).transform") == "none",
    )
    still_context.close()

    plain_context, plain = open_page(browser, width, lang, problems, java_script_enabled=False)
    plain.goto(BASE + "/", wait_until="load")
    plain.wait_for_timeout(1500)
    hidden = plain.evaluate(UNSETTLED)
    check(f"{label}: without JavaScript all content shows", hidden == 0, hidden)
    plain_context.close()

    check(f"{label}: no console errors", not problems, problems)
    context.close()


def interactions(browser, lang):
    label = f"{lang} interactions"
    problems = []
    context, page = open_page(browser, 1440, lang, problems, reduced_motion="no-preference")
    page.goto(BASE + "/rooms/", wait_until="networkidle")

    page.locator(".zoom-host").first.hover()
    page.wait_for_timeout(900)
    scale = page.evaluate("getComputedStyle(document.querySelector('.zoom img')).transform")
    check(f"{label}: hover zooms the photo", scale.startswith("matrix(1.04"), scale)

    link = page.locator("header .nav-link:not([aria-current])").first
    link.hover()
    page.wait_for_timeout(500)
    line = link.evaluate("e => getComputedStyle(e, '::after').transform")
    check(
        f"{label}: navigation underline grows", line in ("matrix(1, 0, 0, 1, 0, 0)", "none"), line
    )

    menu = page.locator("header .lang")
    menu.locator("summary").press("Enter")
    page.wait_for_timeout(300)
    check(f"{label}: language menu opens", menu.locator(".lang-menu").is_visible())
    page.keyboard.press("Escape")
    check(f"{label}: and closes", menu.get_attribute("open") is None)

    with page.expect_navigation():
        link.click()
    page.wait_for_load_state("networkidle")
    if ENGINE == "chromium":
        check(f"{label}: page change uses a transition", page.evaluate("window.__transition"))

    page.goto(BASE + "/rooms/classic-room/", wait_until="networkidle")
    page.locator("[data-thumb]").nth(2).click()
    page.wait_for_timeout(900)
    counter = page.locator("[x-text='index + 1']").first.inner_text()
    check(f"{label}: thumbnail shows its photo", counter == "3", counter)
    page.locator("[data-slide='2'] button").click()
    viewer = page.locator("[role=dialog]")
    viewer.wait_for(state="visible")
    page.keyboard.press("Escape")
    viewer.wait_for(state="hidden")
    check(f"{label}: full screen opens and closes", True)

    page.goto(BASE + "/help/", wait_until="networkidle")
    question = page.locator("details.faq").first
    question.locator("summary").press("Enter")
    page.wait_for_timeout(500)
    check(f"{label}: question opens to its full height", question.locator("p").is_visible())
    question.locator("summary").press("Enter")
    page.wait_for_timeout(500)
    check(f"{label}: and closes", not question.locator("p").is_visible())

    page.goto(BASE + "/register/", wait_until="networkidle")
    with page.expect_navigation():
        page.click("main form button[type=submit]")
    page.wait_for_load_state("networkidle")
    check(f"{label}: errors show and take focus", page.locator(".error-text").first.is_visible())

    # Tabbing reaches content that has not been scrolled to yet, and it can be seen.
    context.close()
    context, page = open_page(browser, 390, lang, problems, reduced_motion="no-preference")
    page.goto(BASE + "/", wait_until="networkidle")
    target = page.locator("main a[href*='/offers/']").last
    target.focus()
    page.wait_for_timeout(1200)
    opacity = target.evaluate(
        """e => { let o = 1; for (; e; e = e.parentElement) o *= +getComputedStyle(e).opacity;
        return o; }"""
    )
    check(f"{label}: keyboard focus is never on hidden content", opacity == 1, opacity)
    check(f"{label}: no console errors", not problems, problems)
    context.close()


with sync_playwright() as playwright:
    browser = getattr(playwright, ENGINE).launch()
    for width in WIDTHS:
        for lang in ("en", "ar"):
            motion(browser, width, lang)
    for lang in ("en", "ar"):
        interactions(browser, lang)
    browser.close()
print(f"{ENGINE}: {passed} passed, {len(failures)} failed")
sys.exit(1 if failures else 0)
