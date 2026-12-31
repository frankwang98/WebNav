"""Browser smoke test for first-screen quick access in the packaged site."""
from functools import partial
from datetime import datetime, timezone
import json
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

            # The same directory is authoritative for both rotating cards.
            page = browser.new_page(viewport={"width":1440,"height":900}, locale='zh-CN', timezone_id='Asia/Shanghai')
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())
            page.add_init_script("if(!localStorage.getItem('webnav.searchMode'))localStorage.setItem('webnav.searchMode','sites')")
            page.clock.set_fixed_time(datetime(2026,12,31,4,tzinfo=timezone.utc))
            errors=[]
            page.on("pageerror",lambda error: errors.append(str(error)))
            page.goto(url,wait_until="load")
            assert page.locator('.search-modes button').evaluate_all('(buttons)=>buttons.map(b=>b.dataset.mode)') == ['web','video','github']
            assert page.locator('[data-mode=web]').get_attribute('aria-pressed')=='true'
            assert page.evaluate("localStorage.getItem('webnav.searchMode')")=='web'
            pools=page.evaluate("JSON.parse(document.querySelector('#discovery-data').textContent)")
            catalog=page.locator('.card:not([data-local])').evaluate_all('(cards)=>cards.map(c=>({url:c.querySelector(".destination").getAttribute("href"),category:c.dataset.category,status:c.dataset.status,id:c.dataset.id}))')
            expected_projects={c['url'] for c in catalog if c['category']=='我的项目' and c['status'] not in ('review','internal') and c['id']!='my-webnav'}
            expected_sites={c['url'] for c in catalog if c['category']!='我的项目' and c['status'] not in ('review','internal')}
            assert {x['url'] for x in pools['projects']}==expected_projects
            assert {x['url'] for x in pools['sites']}==expected_sites
            def picks(): return tuple(page.locator(f'#{prefix}-link').get_attribute('href') for prefix in ('project','explore'))
            today=picks()
            assert today[0] in expected_projects and today[1] in expected_sites
            page.reload(wait_until='load')
            assert picks()==today, 'Daily defaults should survive reload'
            page.clock.set_fixed_time(datetime(2027,1,1,4,tzinfo=timezone.utc))
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            tomorrow=picks()
            assert all(a!=b for a,b in zip(today,tomorrow))
            for prefix,previous,pool in [('project',tomorrow[0],expected_projects),('explore',tomorrow[1],expected_sites)]:
                page.locator(f'#{prefix}-next').click()
                assert page.locator(f'#{prefix}-link').get_attribute('href') in pool-{previous}
            manual=picks()
            page.locator('#language-toggle').click()
            assert page.locator('html').get_attribute('lang')=='en' and picks()==manual
            assert page.locator('.search-modes button').all_text_contents()==['Web','Videos','GitHub']
            # Simplified toolbar must keep existing operations accessible.
            assert page.locator('#export-links').is_hidden() and page.locator('#import-trigger').is_hidden()
            page.locator('#directory-manage summary').click()
            assert page.locator('#export-links').is_visible() and page.locator('#import-trigger').is_visible()
            page.locator('#search').click()
            page.locator('#search').fill('region pricing')
            assert page.locator('#directory-manage').evaluate('(e)=>!e.open')
            result=page.locator('.card:visible')
            assert result.count()==1 and 'Region Pricing' in result.locator('h3').inner_text()
            assert result.locator('.card-top .destination').count()==1
            hit=result.locator('p').evaluate('(e)=>{const r=e.getBoundingClientRect();return r.width>0&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest(".destination")?.href}')
            # Scroll first if the directory results are below the viewport.
            if not hit:
                result.scroll_into_view_if_needed()
                hit=result.locator('p').evaluate('(e)=>{const r=e.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest(".destination")?.href}')
            assert hit==result.locator('.destination').evaluate('(e)=>e.href'), 'Whole-card navigation/overlay was lost'
            result.locator('.save').click()
            page.locator('[data-view=saved]').click()
            assert page.locator('.card:visible').count()==1
            page.locator('#search').fill('')
            page.locator('#filter-more summary').click()
            assert page.locator('[data-view=featured]').is_visible()
            page.locator('[data-view=featured]').click()
            assert not page.locator('#filter-more').evaluate('(e)=>e.open')
            assert page.locator('#filter-more-label').inner_text()=='Featured'
            page.locator('[data-view=all]').click()
            # Add and back up a synthetic site; no real data or external navigation.
            page.locator('#add-link').click()
            page.locator('#link-form [name=name]').fill('Example test')
            page.locator('#link-form [name=url]').fill('https://example.invalid/')
            page.locator('#link-form [name=category]').fill('My websites')
            page.locator('#link-form [name=description]').fill('Test description')
            page.locator('#link-form button[type=submit]').click()
            assert page.locator('.card[data-local] .destination').get_attribute('href')=='https://example.invalid/'
            page.locator('#directory-manage summary').click()
            with page.expect_download() as download:
                page.locator('#export-links').click()
            backup=json.loads(download.value.path().read_text())
            assert backup['links'][0]['url']=='https://example.invalid/' and backup['saved']
            page.locator('#import-links').set_input_files({"name":"backup.json","mimeType":"application/json","buffer":json.dumps(backup).encode()})
            assert page.locator('.card[data-local]').count()==1
            page.reload(wait_until='load')
            assert page.locator('.card[data-local]').count()==1
            assert not errors, errors
            print('PASS three search modes, daily rotation, manual picks, bilingual directory, search, card overlay, favorites, menus and backup')
            page.close()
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
