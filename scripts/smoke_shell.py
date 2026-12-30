"""Browser smoke check of the guest shell; needs a running server: smoke_shell.py [URL]."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path("output/screens")
failures = []

with sync_playwright() as p:
    browser = p[os.environ.get("SMOKE_BROWSER", "chromium")].launch()
    for lang in ("en", "ar"):
        for width, height in ((320, 700), (390, 844), (1440, 900)):
            page = browser.new_page(viewport={"width": width, "height": height})
            problems = []
            page.on("console", lambda m, bag=problems: m.type == "error" and bag.append(m.text))
            page.on("pageerror", lambda e, bag=problems: bag.append(str(e)))
            page.on(
                "response",
                lambda r, bag=problems: r.status >= 400 and bag.append(f"{r.status} {r.url}"),
            )
            page.goto(BASE + "/", wait_until="networkidle")
            if lang == "ar":
                page.locator(".lang summary:visible").click()
                page.get_by_role("button", name="العربية").click()
                page.wait_for_load_state("networkidle")
            state = page.evaluate(
                """async () => {
                    await document.fonts.ready;
                    const root = document.documentElement;
                    return {
                        dir: root.dir,
                        overflow: root.scrollWidth - root.clientWidth,
                        fonts: [...document.fonts].filter(f => f.status === "loaded")
                            .map(f => f.family.replaceAll('"', "") + " " + f.weight),
                        alpine: !!window.Alpine,
                        htmx: !!window.htmx,
                    };
                }"""
            )
            page.screenshot(path=str(OUT / f"home-{lang}-{width}.png"), full_page=True)
            expected_dir = "rtl" if lang == "ar" else "ltr"
            ok = (
                state["dir"] == expected_dir
                and state["overflow"] <= 0
                and state["alpine"]
                and state["htmx"]
                and not problems
            )
            print("PASS" if ok else "FAIL", lang, width, state, problems)
            if not ok:
                failures.append((lang, width))
            page.close()
    browser.close()

sys.exit(1 if failures else 0)
