"""Package generated output and public assets, excluding source and dev files."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
out = root / 'dist'
if out.exists():
    shutil.rmtree(out)
out.mkdir()
# Explicit public entry points; archived pages and build sources are never published.
for name in ['index.html', 'atlas.svg']:
    shutil.copy2(root / name, out / name)
# Count public WebNav page loads only, using a site-specific badge URL.
# 1000 is the historical page-view baseline confirmed by the owner.
# No external JavaScript, cookies created by WebNav, or private navigation data is sent.
visit_counter = """<span id="webnav-visit-counter" hidden><img alt="累计浏览量 / Page views" height="20" referrerpolicy="no-referrer"></span>
<script>
(() => {
  if (location.protocol !== 'https:' || location.hostname !== 'frankwang98.asia' ||
      !['/webnav', '/webnav/', '/webnav/index.html'].includes(location.pathname) ||
      navigator.globalPrivacyControl || navigator.doNotTrack === '1') return;
  const container = document.getElementById('webnav-visit-counter');
  const badge = container.querySelector('img');
  badge.addEventListener('load', () => { container.hidden = false; }, {once: true});
  badge.src = 'https://hits.sh/frankwang98.asia/webnav.svg?label=PV&extraCount=1000&style=flat-square&color=64748b&labelColor=475569';
})();
</script>"""
public_index = out / 'index.html'
page = public_index.read_text(encoding='utf-8')
assert '</footer>' in page
public_index.write_text(page.replace('</footer>', visit_counter + '</footer>', 1), encoding='utf-8')
shutil.copytree(root / 'assets', out / 'assets')
if (root / 'CNAME').exists():
    shutil.copy2(root / 'CNAME', out / 'CNAME')
(out / 'data').mkdir()
shutil.copy2(root / 'data/catalog.json', out / 'data/catalog.json')
(out / '.nojekyll').touch()
assert (out / 'index.html').exists()
print('Packaged static site in dist/')
