#!/usr/bin/env python3
"""Pipeline Notes: tiny static blog generator. Markdown in posts/, HTML out in site/."""
import os, re, json, shutil, html, math, zlib, datetime as dt
from pathlib import Path
from urllib.parse import urlparse
import markdown, yaml
from topics import TOPICS
from pygments.formatters import HtmlFormatter

ROOT = Path(__file__).parent
cfg = json.load(open(ROOT / 'config.json'))
SITE_URL = os.environ.get('SITE_URL', cfg['url']).rstrip('/')
BASE = urlparse(SITE_URL).path.rstrip('/')          # '' for a user site, '/repo' for a project site
OUT = ROOT / 'site'
E = html.escape

def parse(path):
    raw = path.read_text(encoding='utf-8')
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', raw, re.S)
    if not m: raise SystemExit(f'{path.name}: missing front matter')
    meta, body = yaml.safe_load(m.group(1)), m.group(2).strip()
    for k in ('title', 'date', 'description'):
        if k not in meta: raise SystemExit(f'{path.name}: front matter needs "{k}"')
    d = meta['date']; d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
    md = markdown.Markdown(extensions=['fenced_code', 'codehilite', 'tables', 'toc', 'sane_lists'],
                           extension_configs={'codehilite': {'guess_lang': False, 'css_class': 'hl'},
                                              'toc': {'toc_depth': '2-3', 'permalink': False}})
    content = md.convert(body)
    words = len(re.findall(r'\w+', re.sub(r'<[^>]+>', ' ', content)))
    slug = meta.get('slug') or re.sub(r'^\d{4}-\d{2}-\d{2}-', '', path.stem)
    toc = []
    def walk(ts):
        for t in ts:
            toc.append((t['level'], t['id'], t['name'])); walk(t.get('children', []))
    walk(md.toc_tokens)
    return dict(title=meta['title'], subtitle=meta.get('subtitle', ''), date=d, description=meta['description'],
                tags=[str(t) for t in meta.get('tags', [])], topics=[str(t) for t in meta.get('topics', [])], draft=bool(meta.get('draft', False)),
                slug=slug, content=content, minutes=max(1, math.ceil(words / 220)), toc=toc)

posts = sorted((parse(p) for p in (ROOT / 'posts').glob('*.md')), key=lambda p: p['date'], reverse=True)
posts = [p for p in posts if not p['draft']]
TBY = {t['slug']: t for t in TOPICS}
for p in posts:
    for s_ in p['topics']:
        if s_ not in TBY: raise SystemExit(f"{p['slug']}: unknown topic {s_}")
posts_for = lambda slug: [p for p in posts if slug in p['topics']]
fmt = lambda d: d.strftime('%b %-d, %Y')
url = lambda path='': f'{BASE}/{path}'
hue = lambda p: [22, 215, 265, 340, 175][zlib.crc32(p['slug'].encode()) % 5]      # stable card colour per post
EMAIL = os.environ.get('CONTACT_EMAIL') or cfg.get('contact_email') or 'your-email@example.com'
if EMAIL == 'your-email@example.com':
    if os.environ.get('GITHUB_ACTIONS'): raise SystemExit('Set "contact_email" in config.json before publishing')
    print('WARNING: set "contact_email" in config.json (preview shows a placeholder)')
mail = f'<a class="mail" href="mailto:{E(EMAIL)}">{E(EMAIL)}</a>'

CSS = (ROOT / 'theme.css').read_text() + '\n' + HtmlFormatter(style='monokai', cssclass='hl').get_style_defs('.hl')
JS = (ROOT / 'main.js').read_text()
FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23ff7a1a'/%3E%3Ctext x='16' y='23' font-size='20' text-anchor='middle' fill='%231a0b00' font-family='Georgia' font-weight='700'%3EP%3C/text%3E%3C/svg%3E"

def page(title, desc, path, body, kind='website', extra_head='', progress=False):
    canon = f'{SITE_URL}/{path}'
    full = title if path == '' else f'{title} | {cfg["title"]}'
    return f"""<!doctype html>
<html lang="{cfg['language']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0a0a0d">
<title>{E(full)}</title>
<meta name="description" content="{E(desc)}">
<link rel="icon" href="{FAVICON}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="{kind}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}">
<meta property="og:site_name" content="{E(cfg['title'])}"><meta name="twitter:card" content="summary">
<style>{CSS}</style>{extra_head}</head>
<body>{'<div class="progress"></div>' if progress else ''}
<header class="top"><div class="bar"><a class="brand" href="{url()}"><span class="logo">P</span>{E(cfg['title'])}</a>
<nav><a href="{url('#latest')}">Posts</a><a href="{url('topics/')}">Topics</a><a href="{url('games/dice-stack/')}">Play</a><a href="{url('about/')}">About</a><a href="mailto:{E(EMAIL)}">Contact</a></nav></div></header>
<main>{body}</main>
<footer><div class="wide"><div class="fgrid"><div><strong style="color:var(--fg);font-size:17px">{E(cfg['title'])}</strong><p style="max-width:28em">{E(cfg['tagline'])}</p></div>
<div><h4>Read</h4><a href="{url('#latest')}">Latest posts</a><a href="{url('topics/')}">Topics</a><a href="{url('games/dice-stack/')}">Play Shaky Stack</a><a href="{url('about/')}">About</a></div>
<div><h4>Contact</h4><a href="mailto:{E(EMAIL)}">{E(EMAIL)}</a></div></div>
<div class="copy">© {dt.date.today().year} {E(cfg['author'])}</div></div></footer>
<script>{JS}</script></body></html>"""

def tchips(slugs): return ''.join(f'<a class="chip" href="{url("topics/"+s_+"/")}">{E(TBY[s_]["name"])}</a>' for s_ in slugs)
def kicker(p): return E(TBY[p['topics'][0]]['short']) if p['topics'] else (E(p['tags'][0]) if p['tags'] else 'Post')
def card(p):
    return f"""<article class="tilt reveal"><div class="pc-top" style="--h:{hue(p)}"><span>{kicker(p)}</span></div>
<div class="pc-b"><h3>{E(p['title'])}</h3><p>{E(p['description'])}</p><div class="chips">{tchips(p['topics'][:2])}</div>
<div class="meta">{fmt(p['date'])} · {p['minutes']} min read</div><a class="cover" href="{url(p['slug']+'/')}" aria-label="{E(p['title'])}"></a></div></article>"""
def write(path, text):
    f = OUT / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding='utf-8')

# ---------- 3D architecture diagram ----------
def edge_trim(dx, dy, hw, hd):
    ts = []
    if abs(dx) > 1e-6: ts.append(hw / abs(dx))
    if abs(dy) > 1e-6: ts.append(hd / abs(dy))
    return min(ts)
def diagram(t):
    num = {}
    for i, st in enumerate(t['steps'], 1):
        for nid in st[0].split(','): num[nid] = i
    N = {n[0]: n for n in t['nodes']}
    out = []
    for nid, label, sub, x, y, w, d, h, hu in t['nodes']:
        out.append(f"""<div class="bx" data-s="{num[nid]}" style="left:{x}px;top:{y}px;width:{w}px;height:{d}px;--h:{h}px;--c1:hsl({hu} 75% 62%);--c2:hsl({hu} 70% 42%);--c3:hsl({hu} 70% 30%)">
<i class="f top"></i><i class="f fr"></i><i class="f rt"></i><i class="f bk"></i><i class="f lf"></i>
<div class="lab"><span class="nb">{num[nid]}</span><b>{E(label)}</b><small>{E(sub)}</small></div></div>""")
    for e in t['edges']:
        a, b = N[e[0]], N[e[1]]
        ax, ay = a[3] + a[5] / 2, a[4] + a[6] / 2
        bx, by = b[3] + b[5] / 2, b[4] + b[6] / 2
        dx, dy = bx - ax, by - ay
        dist = math.hypot(dx, dy)
        ta = edge_trim(dx, dy, a[5] / 2 + 8, a[6] / 2 + 8) * dist
        tb = edge_trim(dx, dy, b[5] / 2 + 12, b[6] / 2 + 12) * dist
        L = max(10, dist - ta - tb)
        sx, sy = ax + dx / dist * ta, ay + dy / dist * ta
        ang = math.degrees(math.atan2(dy, dx))
        cls = 'ed dash' if len(e) > 2 else 'ed'
        out.append(f'<div class="{cls}" style="left:{sx:.1f}px;top:{sy:.1f}px;width:{L:.1f}px;--L:{L:.1f}px;transform:translateZ(2px) rotate({ang:.2f}deg)"><u></u><s></s></div>')
    return f"""<div class="dg" data-dg><div class="dg-bar"><span>Drag to rotate · tap a block to read its step</span><div><button type="button" data-act="spin" aria-pressed="false">Auto-rotate</button><button type="button" data-act="reset">Reset view</button></div></div>
<div class="dg-view"><div class="dg-fit"><div class="dg-world"><div class="dg-floor"></div>{''.join(out)}</div></div></div></div>"""

# ---------- build ----------
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
if (ROOT / 'static').exists(): shutil.copytree(ROOT / 'static', OUT, dirs_exist_ok=True)

def mini3d(t):
    bl = ''.join(f'<i style="left:{n[3]/900*100:.1f}%;top:{n[4]/520*100:.1f}%;--hh:{n[7]*0.3:.0f}px;--c1:hsl({n[8]} 75% 62%);--c2:hsl({n[8]} 70% 42%);--c3:hsl({n[8]} 70% 30%)"></i>' for n in t['nodes'])
    return f'<div class="m3"><div class="m3w">{bl}</div></div>'
def tcard(t):
    return f"""<a class="tilt tcard reveal" href="{url('topics/'+t['slug']+'/')}"><div class="tc-vis" aria-hidden="true">{mini3d(t)}</div>
<h3>{E(t['name'])}</h3><p>{E(t['summary'])}</p><span class="more-l">Open the 3D diagram &rarr;</span></a>"""

mini = ''.join(f'<div><b>{kicker(p)}</b><span>{E(p["title"])}</span></div>' for p in posts[:3])
faq = [("Who is this for?", "Data engineers, analysts moving into data engineering, backend engineers working with data, and anyone preparing for data engineering interviews."),
       ("How do the 3D diagrams work?", "Each topic page has a diagram you can drag to rotate. Every block is numbered, and the numbered list under it explains that block in plain words."),
       ("How often are posts published?", "Posts go up when they are ready, not on a fixed schedule."),
       ("How can I contact you?", f"Write to {EMAIL}. Topic requests and corrections are welcome."),
       ("Can I reuse the code?", "Yes, for your own work. Please link back if you share a post publicly.")]
home = f"""<section class="hero3d"><div class="wide hero-grid">
<div><span class="eyebrow">Data engineering, explained</span>
<h1>Practical data engineering, <em>written to be understood.</em></h1>
<p class="lede">{E(cfg['tagline'])} Read how the core ideas work, rotate them in 3D, and learn the habits you can reuse at work or in an interview.</p>
<div class="cta"><a class="btn primary" href="#topics">Explore the 3D diagrams &rarr;</a><a class="btn ghost" href="#latest">{E(cfg['cta_label'])}</a></div>
<div class="facts"><div><b>{len(TOPICS)}</b>3D diagrams</div><div><b>{len(posts)}</b>posts</div><div><b>0</b>ads or trackers</div></div></div>
<div class="stage" aria-hidden="true"><div class="laptop"><div class="lid"><div class="screen"><div class="mini-nav"><i></i><i></i><i></i></div>
<div class="mini-h">Practical data<br>engineering, <em>made clear.</em></div><div class="mini-p" style="width:72%"></div><div class="mini-p" style="width:54%"></div>
<span class="mini-btn">Start reading</span><div class="mini-cards">{mini}</div></div></div><div class="base"></div><div class="shadow3d"></div>
<div class="float f1">SQL<small>window functions</small></div><div class="float f2">CDC<small>change data capture</small></div><div class="float f3">Pipelines<small>safe to rerun</small></div></div></div>
</div></section>

<section class="s" id="topics"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">Topics</span><h2>See how it works, in 3D.</h2><p>Each topic opens an architecture diagram you can rotate, with the foundations explained step by step.</p></div>
<div class="tgrid">{''.join(tcard(t) for t in TOPICS)}</div></div></section>

<section class="s" id="latest"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">Latest</span><h2>Fresh from the notebook.</h2><p>Short reads on one problem at a time.</p></div>
<div class="posts">{''.join(card(p) for p in posts) or '<p>No posts yet.</p>'}</div></div></section>

<section class="s"><div class="wide"><a class="tilt playband reveal" href="{url('games/dice-stack/')}"><div><span class="eyebrow">Take a break</span><h3>Shaky Stack: a 3D game</h3><p>Pick up dice with trembling tweezers and build the tallest tower you can. Real physics, and your hands shake more with every piece.</p><span class="more-l">Play now &rarr;</span></div><div class="pdice" aria-hidden="true"><i></i><i></i><i></i></div></a></div></section>

<section class="s"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">How to read the diagrams</span><h2>Three moves.</h2></div>
<div class="steps three"><div class="step reveal"><h3>Drag to rotate</h3><p>Turn the scene to see how the pieces sit and which way data flows.</p></div>
<div class="step reveal"><h3>Tap a block</h3><p>The matching step is highlighted in the numbered list below it.</p></div>
<div class="step reveal"><h3>Read where it breaks</h3><p>Every topic ends with the failures that happen in real systems.</p></div></div></div></section>

<section class="s"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">FAQ</span><h2>Good questions.</h2></div>
<div class="faq reveal">{''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)}</div></div></section>

<section class="s"><div class="wide"><div class="about-strip reveal"><span class="avatar">{E(cfg['author'][0])}</span><div><h3>Written by {E(cfg['author'])}</h3><p>{E(cfg['author_bio'])}</p></div></div></div></section>

<section class="s" style="padding-top:20px"><div class="wide"><div class="final reveal"><h2>Get in touch.</h2><p>Questions, corrections or a topic you want explained next.</p>
<div class="mailbig"><a href="mailto:{E(EMAIL)}">{E(EMAIL)}</a></div></div></div></section>"""
write('index.html', page(cfg['title'], cfg['tagline'], '', home))

# ---------- posts ----------
for p in posts:
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': p['title'], 'description': p['description'],
                     'datePublished': p['date'].isoformat(), 'dateModified': p['date'].isoformat(),
                     'author': {'@type': 'Person', 'name': cfg['author']}, 'mainEntityOfPage': f"{SITE_URL}/{p['slug']}/"})
    more = [q for q in posts if q is not p][:3]
    toc = ''.join(f'<a class="l{l}" href="#{i}">{E(n)}</a>' for l, i, n in p['toc'])
    seeit = ''.join(f'<a class="seeit" href="{url("topics/"+s_+"/")}"><span>3D diagram</span><b>See how {E(TBY[s_]["name"])} works &rarr;</b></a>' for s_ in p['topics'])
    body = f"""<div class="post-head"><a class="crumb" href="{url('#latest')}">&larr; All posts</a><h1>{E(p['title'])}</h1>{f'<p class="sub">{E(p["subtitle"])}</p>' if p['subtitle'] else ''}
<div class="byline"><span class="avatar">{E(cfg['author'][0])}</span><div><strong>{E(cfg['author'])}</strong><div class="meta">{fmt(p['date'])} · {p['minutes']} min read</div></div></div></div>
<div class="post-grid"><article><div class="prose">{p['content']}</div>{seeit}
<aside class="author"><span class="avatar">{E(cfg['author'][0])}</span><div><strong>Written by {E(cfg['author'])}</strong><p>{E(cfg['author_bio'])}</p><p>Contact: {mail}</p></div></aside></article>
<nav class="toc" aria-label="In this post"><h4>In this post</h4>{toc}</nav></div>
{('<div class="wide"><h3 class="more">Keep reading</h3><div class="posts">' + ''.join(card(q) for q in more) + '</div></div>') if more else ''}"""
    write(f"{p['slug']}/index.html", page(p['title'], p['description'], p['slug'] + '/', body, 'article',
          f'<script type="application/ld+json">{ld}</script>', progress=True))

# ---------- topics ----------
write('topics/index.html', page('Topics', 'Interactive 3D architecture diagrams that show how core data engineering ideas work.', 'topics/',
      f'<div class="wide"><div class="sec-h" style="margin-top:60px"><span class="eyebrow">Topics</span><h1 class="plain" style="margin:0 0 12px">How it works, in 3D.</h1><p>Pick a topic to open its architecture diagram.</p></div><div class="tgrid">{"".join(tcard(t) for t in TOPICS)}</div></div>'))
for t in TOPICS:
    steps = ''.join(f'<li data-s="{i}"><span class="nb">{i}</span><div><h3>{E(s_[1])}</h3><p>{E(s_[2])}</p></div></li>' for i, s_ in enumerate(t['steps'], 1))
    breaks = ''.join(f'<li>{E(b)}</li>' for b in t['breaks'])
    rel = posts_for(t['slug'])
    others = ''.join(f'<a class="chip" href="{url("topics/"+o["slug"]+"/")}">{E(o["name"])}</a>' for o in TOPICS if o is not t)
    body = f"""<div class="wide tp"><a class="crumb" href="{url('topics/')}">&larr; All topics</a><h1 class="plain" style="margin:14px 0 12px">{E(t['name'])}</h1><p class="sub">{E(t['summary'])}</p>
{diagram(t)}
<div class="tp-grid"><section><h2>How it works</h2><ol class="tsteps">{steps}</ol></section>
<section><h2>Where it breaks</h2><ul class="breaks">{breaks}</ul>
<h2 style="margin-top:36px">Other topics</h2><div class="chips" style="margin-top:0">{others}</div></section></div>
{('<h3 class="more">Posts on this topic</h3><div class="posts">' + ''.join(card(q) for q in rel) + '</div>') if rel else ''}</div>"""
    write(f"topics/{t['slug']}/index.html", page(f"{t['name']}: 3D architecture diagram", t['summary'], f"topics/{t['slug']}/", body))


# ---------- game ----------
GAME_CSS = (ROOT / 'game-src' / 'game.css').read_text()
ICON = lambda p: f'<svg viewBox="0 0 24 24" aria-hidden="true">{p}</svg>'
GAME_BOX = f"""<div class="game"><canvas id="c"></canvas>
<div id="hud"><div><span class="big" id="n">0</span><span class="lbl" id="nl">dice</span></div><div class="sub"><span id="h">0.0</span> cm</div></div>
<div id="tools">
<button id="bFull" aria-label="Full tower view" title="Full view">{ICON('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>')}</button>
<button id="bSnd" aria-label="Sound" aria-pressed="true" title="Sound">{ICON('<path d="M4 9v6h4l5 4V5L8 9z"/><path class="wave" d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>')}</button>
<button id="bSet" aria-label="Settings" title="Settings">{ICON('<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>')}</button>
</div>
<div id="settings" hidden><h4>Stack piece</h4><div class="seg" id="sPiece"></div><h4>Hand shake</h4><div class="seg" id="sShake"></div></div>
<div id="toast"></div>
<div id="title"><h1>Shaky <em>Stack</em></h1><p>How many dice can you stack with shaky hands?</p><p class="how">Drag to move the tweezers. Let go to drop. Your hands shake more with every piece.</p><div class="gcta">Tap to start</div></div>
<div id="result" hidden><div class="card"><h2>Tower fell</h2><div class="num" id="rN">0</div><div class="unit" id="rL">dice</div><div class="rank" id="rR"></div><div class="gmeta"><span id="rH"></span> &middot; <span id="rB"></span></div>
<div class="row"><button class="pri" id="bRetry">Retry</button><button id="bShare">Share</button></div><textarea id="shareTxt" hidden readonly></textarea></div></div></div>"""
RANK_ROWS = ''.join(f'<li><b>{n}+</b> {r}</li>' for n, r in [(0,'Jittery Beginner'),(5,'Careful Hand'),(10,'Steady Hand'),(15,'Tower Builder'),(20,"Surgeon's Grip"),(30,'Zen Master'),(40,'Impossible Hands')])
GAME_BODY = f"""<div class="wide tp"><a class="crumb" href="{url()}">&larr; Home</a>
<div class="game-head"><div><span class="eyebrow">3D game</span><h1 class="plain" style="margin:0 0 10px">Shaky Stack</h1><p class="sub" style="margin:0">Pick up dice with trembling tweezers and stack the tallest tower you can. Real physics, and your hands shake more with every die.</p></div></div>
{GAME_BOX}
<div class="tp-grid"><section><h2>How to play</h2><ol class="tsteps">
<li><span class="nb">1</span><div><h3>Drag to aim</h3><p>Move the tweezers over the tower. The dashed guide shows where the die will land, and turns green when you are lined up.</p></div></li>
<li><span class="nb">2</span><div><h3>Let go to drop</h3><p>The die falls with real rigid-body physics. A golden ring flashes when it settles.</p></div></li>
<li><span class="nb">3</span><div><h3>Keep your nerve</h3><p>Each die adds about 1.6 cm and more tremble. If any die touches the table off the base, the tower falls.</p></div></li></ol>
<p style="color:var(--muted);font-size:15px">Keyboard: arrow keys to move, Space to drop. The top-right buttons switch to full tower view, sound and settings (piece and shake level).</p></section>
<section><h2>Rank titles</h2><ul class="ranks">{RANK_ROWS}</ul>
<h2 style="margin-top:36px">Stack pieces</h2><p style="color:var(--muted)">Switch between dice, books and wood blocks in settings. Each piece is a replaceable model slot.</p></section></div></div>
<script src="{url('games/dice-stack/game.js')}"></script>"""
write('games/dice-stack/index.html', page('Shaky Stack: a 3D stacking game', 'Pick up dice with trembling tweezers and stack the tallest tower you can. A 3D physics game in your browser.', 'games/dice-stack/', GAME_BODY, extra_head=f'<style>{GAME_CSS}</style>'))

# ---------- about, 404 ----------
about = f"""<div class="post-head"><h1>About</h1><div class="prose"><p>{E(cfg['author_bio'])}</p>
<p>{E(cfg['title'])} is a place for practical data engineering notes and 3D diagrams that show how the core ideas work.</p>
<p>Contact: {mail}</p></div></div>"""
write('about/index.html', page('About', cfg['author_bio'], 'about/', about))
write('404.html', page('Page not found', 'Page not found.', '404.html', f'<div class="wide"><h1 class="plain">Page not found</h1><p><a class="btn primary" href="{url()}">Back to the home page</a></p></div>'))

# ---------- sitemap, robots ----------
urls = [('', None)] + [(p['slug'] + '/', p['date']) for p in posts] + [('topics/', None), ('games/dice-stack/', None), ('about/', None)] + [(f"topics/{t['slug']}/", None) for t in TOPICS]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
      ''.join(f'<url><loc>{SITE_URL}/{u}</loc>' + (f'<lastmod>{d.isoformat()}</lastmod>' if d else '') + '</url>' for u, d in urls) + '</urlset>')
write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n')
print(f'Built {len(posts)} posts, {len(TOPICS)} topics -> {OUT}  (site url: {SITE_URL})')
