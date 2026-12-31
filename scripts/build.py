import markdown
import json,pathlib,html,collections,urllib.parse,hashlib
p=pathlib.Path(__file__).resolve().parents[1];links=json.loads((p/'data/links.json').read_text());health={x['id']:x for x in json.loads((p/'data/health.json').read_text())}
assert len({x['id'] for x in links})==len(links)
for x in links:
 assert x['url'].startswith(('https://','http://'))
 h=health.get(x['id'],{});x['status']=h.get('status',x['status']);x['health']=h
# HTML carries all cards; script enhances filtering, so no JS still leaves links usable.
e=lambda s:html.escape(str(s),quote=True)
labels={'reachable':'HTTP 可达','review':'待确认','internal':'仅内网','unchecked':'未探测'}
cards=[]
for x in links:
 badge=labels[x['status']];note=x.get('note','');detail=x['health'].get('detail','')
 cards.append(f'''<article class="card" data-id="{e(x['id'])}" data-category="{e(x['category'])}" data-kind="{e(x['kind'])}" data-status="{e(x['status'])}" data-featured="{str(x['featured']).lower()}" data-search="{e((x['name']+' '+x['description']+' '+x['category']+' '+x['url']).lower())}"><div class="card-top"><span class="monogram">{e(x['name'][0].upper())}</span><a class="destination" title="{e(x['name'])}" href="{e(x['url'])}" target="_blank" rel="noopener noreferrer"><h3>{e(x['name'])} <span class="card-arrow" aria-hidden="true">↗</span></h3></a><button class="save" type="button" aria-label="收藏 {e(x['name'])}" aria-pressed="false">☆</button></div><span class="badge {e(x['status'])}" title="{e(detail)}">{badge}</span><p>{e(x['description'])}</p>{f'<p class="note">{e(note)}</p>' if note else ''}{f'<details><summary>检查说明</summary><p>{e(detail)}</p><small>{e(x["health"].get("checked_at",""))}</small></details>' if x['status']=='review' else ''}<div class="card-bottom"><span>{e(x['category'])} · {e(x['kind'])}</span><span>{'原有条目' if x['source']=='legacy' else '个人项目' if x['source']=='personal' else '本次精选'}</span></div></article>''')
categories=list(dict.fromkeys(x['category'] for x in links))
nav=''.join(f'<button type="button" data-category="{e(c)}">{e(c)} <span>{sum(x["category"]==c for x in links)}</span></button>' for c in categories)
# Stable launcher defaults use real site favicons; saved directory links replace them in the browser.
quick_defaults=[
 ('Google','https://www.google.com/'),('ChatGPT','https://chatgpt.com/'),
 ('Claude','https://claude.ai/'),('Gemini','https://gemini.google.com/'),
 ('GitHub','https://github.com/'),('YouTube','https://www.youtube.com/'),
 ('X','https://x.com/'),('DeepSeek','https://chat.deepseek.com/')
]
def favicon(url): return 'https://www.google.com/s2/favicons?domain_url='+urllib.parse.quote(url,safe='')+'&sz=128'
quicks='\n'.join(f'<a class="quick-link" href="{e(url)}" target="_blank" rel="noopener noreferrer" title="{e(name)}"><span class="quick-icon"><img src="{e(favicon(url))}" alt="" width="28" height="28" loading="lazy" referrerpolicy="no-referrer"><span class="icon-fallback">{e(name[0].upper())}</span></span><span class="quick-name">{e(name)}</span></a>' for name,url in quick_defaults)
# The daily picks come solely from the published catalog, not an independent list.
# A fixed hash order is a shuffled cycle: adjacent days never repeat while the catalog is unchanged.
def rotation_pool(projects):
 return [{k:x[k] for k in ('id','url','name','description')} for x in sorted(links,key=lambda x:hashlib.sha256(x['id'].encode()).hexdigest()) if (x['category']=='我的项目')==projects and x['status'] not in ('review','internal') and x['id']!='my-webnav']
rotation={'projects':rotation_pool(True),'sites':rotation_pool(False)}
assert rotation['projects'] and rotation['sites']
discovery_json=json.dumps(rotation,ensure_ascii=False).replace('<',r'\u003c')
def daily_card(prefix,item):
 name,url,description=(item[k] for k in ('name','url','description'))
 return f'<a id="{prefix}-link" class="project-card explore-card" href="{e(url)}" target="_blank" rel="noopener noreferrer"><span id="{prefix}-icon" class="quick-icon"><img src="{e(favicon(url))}" alt="" width="28" height="28" loading="lazy" referrerpolicy="no-referrer"><span class="icon-fallback">{e(name[0].upper())}</span></span><span class="project-copy" aria-live="polite"><strong id="{prefix}-name">{e(name)}</strong><small id="{prefix}-description">{e(description)}</small></span><span class="project-arrow" aria-hidden="true">↗</span></a>'
english=json.loads((p/'data/en.json').read_text())
for item in links:
 for key in ('name','description','note','category'):
  value=item.get(key,'')
  if any('一'<=char<='龥' for char in value) and value not in english:
   raise ValueError(f'Missing English translation in data/en.json: {value}')
template=(p/'index.template.html').read_text();template=template.replace('{{DISCOVERY}}',discovery_json).replace('{{PROJECT_CARD}}',daily_card('project',rotation['projects'][0])).replace('{{EXPLORE_CARD}}',daily_card('explore',rotation['sites'][0])).replace('{{CARDS}}','\n'.join(cards)).replace('{{QUICKS}}',quicks).replace('{{CATEGORIES}}',nav).replace('{{COUNT}}',str(len(links))).replace('{{REVIEW}}',str(sum(x['status']=='review' for x in links)))
# Render the same Markdown that GitHub displays; no client-side fetch is needed.
toolkit_markdown=(p/'toolkit/README.md').read_text()
toolkit_html=markdown.markdown(toolkit_markdown,extensions=['extra','sane_lists'],output_format='html5')
english_html=markdown.markdown((p/'toolkit/README.en.md').read_text(),extensions=['extra','sane_lists'],output_format='html5')
template=template.replace('{{TOOLKIT_RECORDS}}',toolkit_html).replace('{{TOOLKIT_EN}}',english_html)
template=template.replace('{{EN_JSON}}',json.dumps(english,ensure_ascii=False).replace('<',r'\u003c'))
assert not any(token in template for token in ['{{CARDS}}', '{{QUICKS}}', '{{CATEGORIES}}', '{{DISCOVERY}}', '{{TOOLKIT_RECORDS}}', '{{PROJECT_CARD}}', '{{EXPLORE_CARD}}']), 'Unresolved template placeholder'
(p/'index.html').write_text(template)
(p/'data/catalog.json').write_text(json.dumps(links,ensure_ascii=False,indent=2)+'\n')
print(f'Built {len(links)} cards, legacy entries retained according to owner decisions; {sum(x["status"]=="review" for x in links)} need review.')
