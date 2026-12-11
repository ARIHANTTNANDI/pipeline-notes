#!/usr/bin/env python3
"""Pipeline Notes: tiny static blog generator. Markdown in posts/, HTML out in site/."""
import os, re, json, shutil, html, math, zlib, datetime as dt
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlparse
import markdown, yaml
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
                tags=[str(t) for t in meta.get('tags', [])], draft=bool(meta.get('draft', False)),
                slug=slug, content=content, minutes=max(1, math.ceil(words / 220)), toc=toc)

posts = sorted((parse(p) for p in (ROOT / 'posts').glob('*.md')), key=lambda p: p['date'], reverse=True)
posts = [p for p in posts if not p['draft']]
tags = {}
for p in posts:
    for t in p['tags']: tags.setdefault(t, []).append(p)
tslug = lambda t: re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
fmt = lambda d: d.strftime('%b %-d, %Y')
url = lambda path='': f'{BASE}/{path}'
hue = lambda p: [22, 215, 265, 340, 175][zlib.crc32(p['slug'].encode()) % 5]      # stable card colour per post

CSS = (ROOT / 'theme.css').read_text() + '\n' + HtmlFormatter(style='monokai', cssclass='hl').get_style_defs('.hl')
JS = (ROOT / 'main.js').read_text()
FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23ff7a1a'/%3E%3Ctext x='16' y='23' font-size='20' text-anchor='middle' fill='%231a0b00' font-family='Georgia' font-weight='700'%3EP%3C/text%3E%3C/svg%3E"

def page(title, desc, path, body, kind='website', extra_head='', progress=False):
    canon = f'{SITE_URL}/{path}'
    full = title if path == '' else f'{title} | {cfg["title"]}'
    contact = f'<a href="{E(cfg["contact_url"])}">Suggest a topic</a>' if cfg.get('contact_url') else ''
    return f'''<!doctype html>
<html lang="{cfg['language']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0a0a0d">
<title>{E(full)}</title>
<meta name="description" content="{E(desc)}">
<link rel="icon" href="{FAVICON}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="{kind}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}">
<meta property="og:site_name" content="{E(cfg['title'])}"><meta name="twitter:card" content="summary">
<link rel="alternate" type="application/rss+xml" title="{E(cfg['title'])}" href="{url('feed.xml')}">
<style>{CSS}</style>{extra_head}</head>
<body>{'<div class="progress"></div>' if progress else ''}
<header class="top"><div class="bar"><a class="brand" href="{url()}"><span class="logo">P</span>{E(cfg['title'])}</a>
<nav><a href="{url('#latest')}">Posts</a><a href="{url('tags/')}">Topics</a><a href="{url('about/')}">About</a><a href="{url('feed.xml')}">RSS</a></nav></div></header>
<main>{body}</main>
<footer><div class="wide"><div class="fgrid"><div><strong style="color:var(--fg);font-size:17px">{E(cfg['title'])}</strong><p style="max-width:28em">{E(cfg['tagline'])}</p></div>
<div><h4>Read</h4><a href="{url('#latest')}">Latest posts</a><a href="{url('tags/')}">Topics</a><a href="{url('about/')}">About</a></div>
<div><h4>Follow</h4><a href="{url('feed.xml')}">RSS feed</a><a href="{url('sitemap.xml')}">Sitemap</a>{contact}</div></div>
<div class="copy">© {dt.date.today().year} {E(cfg['author'])}. Code examples are tested before publishing.</div></div></footer>
<script>{JS}</script></body></html>'''

def tagchips(ts): return ''.join(f'<a class="chip" href="{url("tags/"+tslug(t)+"/")}">{E(t)}</a>' for t in ts)
def card(p):
    kicker = E(p['tags'][0]) if p['tags'] else 'Post'
    return f'''<article class="tilt reveal"><div class="pc-top" style="--h:{hue(p)}"><span>{kicker}</span></div>
<div class="pc-b"><h3>{E(p['title'])}</h3><p>{E(p['description'])}</p><div class="chips">{tagchips(p['tags'][:3])}</div>
<div class="meta">{fmt(p['date'])} · {p['minutes']} min read</div><a class="cover" href="{url(p['slug']+'/')}" aria-label="{E(p['title'])}"></a></div></article>'''
def write(path, text):
    f = OUT / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding='utf-8')

if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
if (ROOT / 'static').exists(): shutil.copytree(ROOT / 'static', OUT, dirs_exist_ok=True)

# ---------- home ----------
def valuecard(icon, title, text, tag):
    href = url(f'tags/{tslug(tag)}/') if tag in tags else url('#latest')
    return f'<div class="tilt reveal"><div class="ico">{icon}</div><h3>{title}</h3><p>{text}</p><a class="more-l" href="{href}">Browse {E(tag)} posts &rarr;</a></div>'
mini = ''.join(f'<div><b>{E(p["tags"][0]) if p["tags"] else "Post"}</b><span>{E(p["title"])}</span></div>' for p in posts[:3])
faq = [("Who is this for?", "Data engineers, analysts moving into data engineering, backend engineers working with data, and anyone preparing for data engineering interviews."),
       ("Are the code examples tested?", "That is the standard here: examples are run before a post is published, and the output shown is the real output. Posts say which engine was used and note where other databases differ."),
       ("How often are posts published?", "Posts go up when they are ready, not on a fixed schedule. Subscribe to the RSS feed and your reader will tell you."),
       ("How do I follow new posts?", "Add the RSS feed to any feed reader. There is no ad tracking and no account to create."),
       ("Can I reuse the code?", "Yes, for your own work. Please link back if you share a post publicly.")]
home = f'''<section class="hero3d"><div class="wide hero-grid">
<div><span class="eyebrow">Data engineering, explained</span>
<h1>Practical data engineering, <em>written to be used.</em></h1>
<p class="lede">{E(cfg['tagline'])} Every post starts from a real problem, shows tested code and the real output, and ends with a habit you can reuse at work or in an interview.</p>
<div class="cta"><a class="btn primary" href="#latest">{E(cfg['cta_label'])} &rarr;</a><a class="btn ghost" href="{url('feed.xml')}">Follow via RSS</a></div>
<div class="facts"><div><b>{len(posts)}</b>posts</div><div><b>{len(tags)}</b>topics</div><div><b>Tested</b>code in every post</div></div></div>
<div class="stage" aria-hidden="true"><div class="laptop"><div class="lid"><div class="screen"><div class="mini-nav"><i></i><i></i><i></i></div>
<div class="mini-h">Practical data<br>engineering, <em>made clear.</em></div><div class="mini-p" style="width:72%"></div><div class="mini-p" style="width:54%"></div>
<span class="mini-btn">Start reading</span><div class="mini-cards">{mini}</div></div></div><div class="base"></div><div class="shadow3d"></div>
<div class="float f1">SQL<small>tested queries</small></div><div class="float f2">CDC<small>change data capture</small></div><div class="float f3">Pipelines<small>safe to rerun</small></div></div></div>
</div></section>

<section class="s"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">What you get</span><h2>Less guessing, more shipping.</h2><p>Three promises that shape every post on this site.</p></div>
<div class="grid3">{valuecard('&#9889;', 'Tested SQL you can run', 'Each query comes with its sample data and the real output, so you can check your understanding line by line.', 'SQL')}
{valuecard('&#128260;', 'Pipelines that survive reruns', 'Idempotency, late data, backfills and CDC explained through the failures that actually happen.', 'Pipelines')}
{valuecard('&#127919;', 'Interview-ready thinking', 'Traps, edge cases and the way to say your answer out loud, so you can explain, not just solve.', 'Interviews')}</div></div></section>

<section class="s" id="latest"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">Latest</span><h2>Fresh from the notebook.</h2><p>Short reads with working code. Pick a topic and start.</p></div>
<div class="posts">{''.join(card(p) for p in posts) or '<p>No posts yet.</p>'}</div></div></section>

<section class="s"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">Browse</span><h2>Find your topic.</h2></div>
<div class="topics reveal">{''.join(f'<a class="topic" href="{url("tags/"+tslug(t)+"/")}">{E(t)}<span>{len(v)}</span></a>' for t, v in sorted(tags.items()))}</div></div></section>

<section class="s"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">How posts are written</span><h2>A simple process, every time.</h2></div>
<div class="steps"><div class="step reveal"><h3>Start with a real problem</h3><p>Something that breaks in production or comes up in interviews.</p></div>
<div class="step reveal"><h3>Reproduce it</h3><p>Small sample data, so the failure is visible and you can copy it.</p></div>
<div class="step reveal"><h3>Test the fix</h3><p>The solution is run and the output is shown, not described.</p></div>
<div class="step reveal"><h3>Leave a habit</h3><p>One check or pattern you can apply the next time you see the problem.</p></div></div></div></section>

<section class="s"><div class="wide"><div class="sec-h reveal"><span class="eyebrow">FAQ</span><h2>Good questions.</h2></div>
<div class="faq reveal">{''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)}</div></div></section>

<section class="s"><div class="wide"><div class="about-strip reveal"><span class="avatar">{E(cfg['author'][0])}</span><div><h3>Written by {E(cfg['author'])}</h3><p>{E(cfg['author_bio'])}</p></div></div></div></section>

<section class="s" style="padding-top:20px"><div class="wide"><div class="final reveal"><h2>Never miss a new post.</h2><p>Follow the feed and get each new note in your reader. No ads, no account, no tracking.</p>
<div class="cta"><a class="btn primary" href="{url('feed.xml')}">Follow via RSS</a><a class="btn ghost" href="#latest">Browse posts</a></div></div></div></section>'''
write('index.html', page(cfg['title'], cfg['tagline'], '', home))

# ---------- posts ----------
for p in posts:
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': p['title'], 'description': p['description'],
                     'datePublished': p['date'].isoformat(), 'dateModified': p['date'].isoformat(),
                     'author': {'@type': 'Person', 'name': cfg['author']}, 'mainEntityOfPage': f"{SITE_URL}/{p['slug']}/"})
    more = [q for q in posts if q is not p][:3]
    toc = ''.join(f'<a class="l{l}" href="#{i}">{E(n)}</a>' for l, i, n in p['toc'])
    body = f'''<div class="post-head"><a class="crumb" href="{url('#latest')}">&larr; All posts</a><h1>{E(p['title'])}</h1>{f'<p class="sub">{E(p["subtitle"])}</p>' if p['subtitle'] else ''}
<div class="byline"><span class="avatar">{E(cfg['author'][0])}</span><div><strong>{E(cfg['author'])}</strong><div class="meta">{fmt(p['date'])} · {p['minutes']} min read</div></div></div></div>
<div class="post-grid"><article><div class="prose">{p['content']}</div><div class="chips end">{tagchips(p['tags'])}</div>
<aside class="author"><span class="avatar">{E(cfg['author'][0])}</span><div><strong>Written by {E(cfg['author'])}</strong><p>{E(cfg['author_bio'])}</p></div></aside></article>
<nav class="toc" aria-label="In this post"><h4>In this post</h4>{toc}</nav></div>
{('<div class="wide"><h3 class="more">Keep reading</h3><div class="posts">' + ''.join(card(q) for q in more) + '</div></div>') if more else ''}'''
    write(f"{p['slug']}/index.html", page(p['title'], p['description'], p['slug'] + '/', body, 'article',
          f'<script type="application/ld+json">{ld}</script>', progress=True))

# ---------- tags, about, 404 ----------
tl = ''.join(f'<li><a class="topic" href="{url("tags/"+tslug(t)+"/")}">{E(t)}<span>{len(v)}</span></a></li>' for t, v in sorted(tags.items()))
write('tags/index.html', page('Topics', 'Browse posts by topic.', 'tags/', f'<div class="wide"><h1 class="plain">Topics</h1><ul class="taglist" style="columns:auto;display:flex;flex-wrap:wrap;gap:12px">{tl}</ul></div>'))
for t, v in tags.items():
    write(f'tags/{tslug(t)}/index.html', page(f'Posts about {t}', f'Posts tagged {t}.', f'tags/{tslug(t)}/',
          f'<div class="wide"><h1 class="plain">{E(t)}</h1><div class="posts">{"".join(card(p) for p in v)}</div></div>'))
about = f'''<div class="post-head"><h1>About</h1><div class="prose"><p>{E(cfg['author_bio'])}</p>
<p>{E(cfg['title'])} is a place for practical data engineering notes. Posts are plain Markdown and the site is a static build, so it is fast, private and easy to move.</p></div></div>'''
write('about/index.html', page('About', cfg['author_bio'], 'about/', about))
write('404.html', page('Page not found', 'Page not found.', '404.html', f'<div class="wide"><h1 class="plain">Page not found</h1><p><a class="btn primary" href="{url()}">Back to the home page</a></p></div>'))

# ---------- feed, sitemap, robots ----------
items = ''.join(f'''<item><title>{E(p['title'])}</title><link>{SITE_URL}/{p['slug']}/</link><guid>{SITE_URL}/{p['slug']}/</guid>
<pubDate>{format_datetime(dt.datetime.combine(p['date'], dt.time(9), dt.timezone.utc))}</pubDate><description>{E(p['description'])}</description></item>''' for p in posts)
write('feed.xml', f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{E(cfg["title"])}</title><link>{SITE_URL}/</link><description>{E(cfg["tagline"])}</description>{items}</channel></rss>')
urls = [('', None)] + [(p['slug'] + '/', p['date']) for p in posts] + [('tags/', None), ('about/', None)] + [(f'tags/{tslug(t)}/', None) for t in tags]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
      ''.join(f'<url><loc>{SITE_URL}/{u}</loc>' + (f'<lastmod>{d.isoformat()}</lastmod>' if d else '') + '</url>' for u, d in urls) + '</urlset>')
write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n')
print(f'Built {len(posts)} posts, {len(tags)} topics -> {OUT}  (site url: {SITE_URL})')
