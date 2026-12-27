"""Browser smoke test for first-screen quick access in the packaged site."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SIZES = [(1920, 1080), (1440, 900), (1280, 640), (1024, 500),
         (768, 600), (390, 844), (375, 667), (320, 568)]
DEFAULTS = ["Google", "ChatGPT", "Claude", "Gemini", "GitHub", "YouTube", "X", "DeepSeek"]


def assert_first_screen(page, width, height):
    links = page.locator("#quick-grid .quick-link")
    assert links.count() == 8, f"{width}x{height}: missing quick links"
    for link in links.all():
        for target in [link, link.locator(".quick-icon"), link.locator(".quick-name")]:
            rect = target.bounding_box()
            assert rect and rect["x"] >= 0 and rect["y"] >= 0, (width, height, rect)
            assert rect["x"] + rect["width"] <= width + 1, (width, height, rect)
            assert rect["y"] + rect["height"] <= height - 4, (width, height, rect)
    assert page.evaluate("window.scrollY") == 0
    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0),
                                 partial(SimpleHTTPRequestHandler, directory=str(ROOT / "dist")))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            for width, height in SIZES:
                page = browser.new_page(viewport={"width": width, "height": height}, locale="zh-CN",
                                        reduced_motion="reduce")
                # No third-party requests: missing favicons have a local fallback.
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url)
                           else route.abort())
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(url, wait_until="load")
                assert page.locator("#quick-grid .quick-name").all_text_contents() == DEFAULTS
                assert_first_screen(page, width, height)
                page.locator("#language-toggle").click()
                page.locator(".theme-toggle").click()
                page.locator(".theme-toggle").click()  # Explicit dark mode
                assert page.locator("html").get_attribute("lang") == "en"
                assert page.locator("html").get_attribute("data-theme") == "dark"
                assert_first_screen(page, width, height)
                # Favorites replace defaults, not layout; simulate eight saved directory cards.
                page.evaluate("""localStorage.setItem('webatlas:saved',
                    JSON.stringify([...document.querySelectorAll('.card')].slice(0,8).map(c=>c.dataset.id)))""")
                page.reload(wait_until="load")
                assert_first_screen(page, width, height)
                assert not errors, errors
                print(f"PASS {width}x{height}: defaults, English/dark, favorites")
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
