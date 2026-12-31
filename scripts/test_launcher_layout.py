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
    # Website and browser extension intentionally differ only in public analytics.
    public_html = (ROOT / 'dist/index.html').read_text(encoding='utf-8')
    extension_html = (ROOT / 'extension-dist/index.html').read_text(encoding='utf-8')
    assert public_html.count('id="webnav-visit-counter"') == 1
    assert 'https://hits.sh/frankwang98.asia/webnav.svg?label=PV&extraCount=1000' in public_html
    assert 'hits.sh/' not in extension_html and 'webnav-visit-counter' not in extension_html
    server = ThreadingHTTPServer(("127.0.0.1", 0),
                                 partial(SimpleHTTPRequestHandler, directory=str(ROOT / "dist")))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            # Simulate production without sending artificial visits to the real counter.
            production = 'https://frankwang98.asia/webnav/'
            for private, offline in [(False, False), (True, False), (False, True)]:
                page = browser.new_page(locale='zh-CN')
                if private:
                    page.add_init_script("Object.defineProperty(navigator, 'doNotTrack', {get: () => '1'})")
                requests = []
                def route_counter(route):
                    target = route.request.url
                    if target == production:
                        route.fulfill(body=public_html, content_type='text/html')
                    elif target.startswith('https://hits.sh/'):
                        requests.append(route.request)
                        if offline:
                            route.abort()
                        else:
                            route.fulfill(body='<svg xmlns="http://www.w3.org/2000/svg" width="70" height="20"><text y="14">PV 1001</text></svg>', content_type='image/svg+xml')
                    else:
                        route.abort()
                page.route('**/*', route_counter)
                page.goto(production, wait_until='load')
                assert len(requests) == (0 if private else 1), 'Unexpected counter requests'
                if requests:
                    assert 'referer' not in requests[0].all_headers(), 'Counter leaked referrer'
                if private or offline:
                    assert page.locator('#webnav-visit-counter').is_hidden()
                else:
                    assert page.locator('#webnav-visit-counter').is_visible()
                page.close()
            print('PASS public counter, privacy preference, service failure, extension exclusion')
            for width, height in SIZES:
                page = browser.new_page(viewport={"width": width, "height": height}, locale="zh-CN",
                                        reduced_motion="reduce")
                # No third-party requests: missing favicons have a local fallback.
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url)
                           else route.abort())
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(url, wait_until="load")
                assert page.locator('#webnav-visit-counter').is_hidden()
                assert page.locator('#webnav-visit-counter img').get_attribute('src') is None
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
