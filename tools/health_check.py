"""
Opens the website and the app the way a visitor does, and fails loudly if either is broken.
Streamlit puts an app to sleep after 12 hours without a visit; if it is asleep, this wakes it.

    python tools/health_check.py [app address] [site address]
"""
import sys
import time

from playwright.sync_api import sync_playwright

APP = "https://prop-firm-honest-advisor-i3qugmvz9vnb7jw2im4vny.streamlit.app/?mode=prop_firm"
SITE = "https://candorrealitycheck.com/"
APP_TEXT = "Which rule ends your challenge?"
SITE_TEXT = "What you get for $9"


def app_state(page) -> str:
    for frame in page.frames:
        try:
            if frame.locator("[data-testid=stException]").count():
                return "error: " + frame.locator("[data-testid=stException]").first.inner_text()[:300]
            if frame.get_by_text(APP_TEXT).count():
                return "open"
        except Exception:                      # a frame can disappear while the app loads
            continue
    return "loading"


def check_app(page, address: str, wait: int = 240) -> str:
    page.goto(address, wait_until="domcontentloaded", timeout=90_000)
    end, woken, state = time.time() + wait, False, "loading"
    while time.time() < end:
        wake = page.get_by_role("button", name="get this app back up")
        if not woken and wake.count():
            wake.first.click()
            woken = True
            print("the app was asleep, waking it")
        state = app_state(page)
        if state != "loading":
            break
        page.wait_for_timeout(2000)
    return state


def main() -> int:
    app, site = (sys.argv[1:] + [APP, SITE][len(sys.argv) - 1:])[:2]
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        state = check_app(page, app)
        print("app:", state)
        if state != "open":
            problems.append(f"app is not open ({state})")
        answer = page.goto(site, wait_until="domcontentloaded", timeout=60_000)
        ok = bool(answer) and answer.status == 200 and SITE_TEXT in page.content()
        print("site:", "open" if ok else "broken")
        if not ok:
            problems.append("site is broken")
        browser.close()
    for x in problems:
        print("::error::" + x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
