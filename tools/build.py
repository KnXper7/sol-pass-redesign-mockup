"""Build the SOLpass remaster pages.

  python3 tools/build.py [raw.json]

raw.json (optional) is the output of extract.py run over pages saved from solpass.org.
When given, it is cleaned into data/content.json. The pages are always rebuilt from
data/content.json and tools/index.src.html.
"""
import json, re, sys, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOL = 'https://www.solpass.org/'

LEVELS = {
    'elementary': dict(name='Elementary School', short='Elementary', c='var(--el)', c2='var(--el2)', subjects=[
        ('ss3', 'Social Studies', 'Grade 3'), ('va', 'Virginia Studies', 'Grade 4 or 5'),
        ('us1', 'U.S. History to 1865', 'Grade 5 or 6'), ('science3', 'Science 3', 'Grade 3'),
        ('science4-5', 'Science 4 - 5', '2018 standards'), ('science6', 'Science 6', '2018 standards'),
        ('math', 'Math', 'Grades 3 - 6'), ('reading-es', 'Reading', 'Grades 3 - 5'),
        ('released', 'Released SOL Tests', 'All Subjects')]),
    'middle': dict(name='Middle School', short='Middle', c='var(--mi)', c2='var(--mi2)', subjects=[
        ('us1', 'U.S. History to 1865', 'Grade 5 or 6'), ('us2', 'U.S. History from 1865', 'Grade 6 or 7'),
        ('ce', 'Civics & Economics', 'Grade 7 or 8'), ('science6', 'Science 6', '2018 standards'),
        ('science7', 'Life Science 7', '2018 standards'), ('science8', 'Physical Science 8', '2018 standards'),
        ('reading-ms', 'Reading', 'Grades 6 - 8'), ('math-ms', 'Math', 'Grades 6 - 8'),
        ('released', 'Released SOL Tests', 'All Subjects')]),
    'high': dict(name='High School', short='High', c='var(--hi)', c2='var(--hi2)', subjects=[]),
}
# subject slug -> (source page on solpass.org, level it belongs to first)
SOURCES = {'ss3': 'ss3.php', 'va': 'va.php', 'us1': 'us1.php', 'us2': 'us2.php', 'ce': 'ce.php',
           'science3': 'science33.html', 'science4-5': 'sci4-5-new.html', 'science6': 'science6-2018.html',
           'science7': 'science7-2018.html', 'science8': 'science8-2018.html', 'math': 'math.html',
           'math-ms': 'math-ms.html', 'reading-es': 'reading-es.html', 'reading-ms': 'reading-ms.html',
           'released': 'released.php', 'high': 'high.php'}
SKIP = {'', 'elementary.php', 'middle.php', 'high.php', '/elementary.php', '/middle.php', '/high.php', '/',
        'subscribe.php', 'contact.php', '/subscribe.php', '/contact.php', '/login/', '/released.php', 'released.php',
        '/tertiary/tos/'}
SUB_TH = re.compile(r'^(online|pdf.*)$', re.I)


def tidy(t):
    t = re.sub(r'^\s*/>', '', t)
    t = re.sub(r'&(?=\w)', '& ', t)
    t = re.sub(r'\s+', ' ', t).strip(' -|')
    return t


def clean(raw):
    out = {}
    for slug, src in SOURCES.items():
        seq = raw.get(src, [])
        topics, topic, group, main = [], None, None, ''
        seen = set()

        def new_topic(t):
            nonlocal topic, group
            topic = {'t': t, 'groups': []}; group = None; topics.append(topic)

        def new_group(t):
            nonlocal group
            if topic is None: new_topic(t)
            group = {'t': t, 'items': []}; topic['groups'].append(group)

        for x in seq:
            if x['k'] == 'h':
                if x['tag'] in ('h2', 'h3'):
                    if re.match(r'note to', x['t'].strip(), re.I): continue  # a note heading, not a topic
                    new_topic(tidy(x['t'])); main = ''
                elif x['tag'] in ('th', 'h4'):
                    t = tidy(x['t'])
                    if SUB_TH.match(t): continue  # 'Online' / 'PDF' column headers; kind is shown per item
                    main = t; new_group(t)
                continue
            href = x['href'].strip()
            if href in SKIP or href.startswith(('#', 'mailto:', 'javascript:')): continue
            t, typ = tidy(x['t']), tidy(x['type'])
            if t.lower() == 'back to top': continue
            if not t and typ: t, typ = typ, ''
            if not t:
                # an icon-only link: on solpass.org these are answer keys beside the item before it
                prev = group['items'][-1] if group and group['items'] else None
                t, typ = ('Answer key', prev['t']) if prev else ('Activity', '')
            if href in seen: continue
            seen.add(href)
            if group is None: new_group('Activities')
            url = href if href.startswith('http') else SOL + href.lstrip('/')
            low = href.lower().split('?')[0]
            kind = 'pdf' if low.endswith(('.pdf', '.doc', '.docx', '.ppt', '.pptx')) else \
                   'web' if href.startswith('http') and 'solpass.org' not in href else 'play'
            if re.fullmatch(r'(19|20)\d\d', t) and not typ:
                t, typ = f'{t} Released Test', 'Printable PDF' if kind == 'pdf' else 'Online test'
            icon = x['icon'].strip()
            if icon and not icon.startswith('http'): icon = SOL + icon.lstrip('/')
            group['items'].append({'t': t, 'type': typ, 'note': tidy(x['note']), 'url': url, 'icon': icon, 'kind': kind})
        for tp in topics: tp['groups'] = [g for g in tp['groups'] if g['items']]
        out[slug] = [tp for tp in topics if tp['groups']]
    return out


# ---------------------------------------------------------------- templates
e = lambda s: html.escape(s, quote=True)
NAVLINKS = [('elementary.html', 'Elementary School', 'el'), ('middle.html', 'Middle School', 'mi'), ('high.html', 'High School', 'hi')]


def nav(cur=''):
    def lv(cls):
        return ''.join(f'<a href="{h}"{" aria-current=page" if h == cur else ""} style="--c:var(--{c})"><i style="background:var(--{c})"></i>{n}</a>' for h, n, c in NAVLINKS)
    rel = f'<a href="released.html"{" aria-current=page" if cur == "released.html" else ""}>Released SOL Tests</a><a href="{SOL}contact.php">Contact Us</a>'
    return f'''<header class="nav" id="nav">
  <div class="wrap">
    <a class="logo" href="index.html" aria-label="SOLpass home"><b>S</b><b>O</b><b>L</b><span>pass</span></a>
    <nav class="links" aria-label="Main"><span class="hl" aria-hidden="true"></span>{lv('l')}{rel}</nav>
    <div class="actions"><a class="btn b-ghost" href="{SOL}login/">Log In</a><a class="btn b-navy" href="{SOL}subscribe.php">Subscribe</a></div>
    <button class="menu-btn" aria-label="Menu" aria-expanded="false"><span></span><span></span></button>
    <div class="sheet">{lv('s')}{rel}<a href="{SOL}login/">Log In</a><a class="btn b-navy" href="{SOL}subscribe.php">Subscribe</a></div>
  </div>
</header>'''


FOOTER = f'''<footer>
  <div class="wrap">
    <div class="f-top">
      <a class="logo" href="index.html"><b>S</b><b>O</b><b>L</b><span>pass</span></a>
      <nav class="f-links" aria-label="Footer"><a href="elementary.html">Elementary School</a><a href="middle.html">Middle School</a><a href="high.html">High School</a><a href="released.html">Released SOL Tests</a><a href="{SOL}subscribe.php">Subscribe</a><a href="{SOL}contact.php">Contact Us</a></nav>
    </div>
    <div class="f-bot">
      <span><strong>© 2025 SOLpass.org</strong> &nbsp;·&nbsp; <a href="{SOL}tertiary/tos/">Terms of Service</a> &nbsp;·&nbsp; <a href="{SOL}tertiary/tos/">Privacy Policy</a></span>
      <span>Site design by Koundinya Namuduri</span>
    </div>
  </div>
</footer>'''


def page(title, body, cur='', extra=''):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} – SOLpass</title>
<meta name="theme-color" content="#415583">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Krona+One&family=Lexend:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="site.css">
<link rel="stylesheet" href="pages.css">
</head>
<body>
{nav(cur)}
{body}
{FOOTER}
<script src="site.js"></script>
{extra}
</body>
</html>
'''


def count(topics):
    return sum(len(g['items']) for tp in topics for g in tp['groups'])


GLYPH = {
    'pdf': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 13h8M9 17h6"/></svg>',
    'play': '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M7 4.5v15l12-7.5z"/></svg>'}


def thumb(it):
    if it['icon']:
        return f'<span class="thumb"><img src="{e(it["icon"])}" alt="" loading="lazy"></span>'
    return f'<span class="thumb none">{GLYPH["pdf" if it["kind"] == "pdf" else "play"]}</span>'


def item_html(slug, idx, it):
    if it['kind'] == 'play':
        href, tgt, kind = f'play.html?s={slug}&amp;i={idx}', '', ''
    else:
        href, tgt, kind = e(it['url']), ' target="_blank" rel="noopener"', 'PDF' if it['kind'] == 'pdf' else 'WEB'
    sub = f'<small>{e(it["type"])}</small>' if it['type'] else ''
    note = f'<em>{e(it["note"])}</em>' if it['note'] else ''
    k = f'<span class="kind">{kind}</span>' if kind else ''
    return f'<a class="item" href="{href}"{tgt}>{thumb(it)}<span class="txt"><b>{e(it["t"])}</b>{sub}{note}</span>{k}</a>'


def topics_html(slug, topics, label):
    if not topics:
        return f'''<div class="locked"><h2>Activities will be here</h2><p>This subject's activities are only listed for logged-in schools on solpass.org.</p>
<a class="btn b-navy" href="{SOL}login/">Log In</a></div>'''
    toc, opts, secs, idx = [], [], [], 0
    for n, tp in enumerate(topics):
        tid = f't{n + 1}'
        toc.append(f'<a href="#{tid}">{e(tp["t"])}</a>')
        opts.append(f'<option value="{tid}">{e(tp["t"])}</option>')
        groups = []
        for g in tp['groups']:
            cards = []
            for it in g['items']:
                cards.append(item_html(slug, idx, it)); idx += 1
            head = f'<h3>{e(g["t"])}</h3>' if g['t'] != tp['t'] else ''
            groups.append(f'<div class="group">{head}<div class="items">{"".join(cards)}</div></div>')
        secs.append(f'<section class="topic" id="{tid}"><h2>{e(tp["t"])}</h2>{"".join(groups)}</section>')
    return (f'<aside class="toc"><b>{e(label)}</b>{"".join(toc)}</aside>'
            f'<main><select class="jump" aria-label="Jump to a topic">{"".join(opts)}</select>{"".join(secs)}</main>')


TOC_JS = '''<script>
(() => {
  const links = [...document.querySelectorAll('.toc a')], jump = document.querySelector('.jump');
  if (jump) jump.onchange = () => document.getElementById(jump.value).scrollIntoView({behavior: 'smooth'});
  const io = new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) {
    links.forEach(a => a.classList.toggle('on', a.hash === '#' + x.target.id));
    if (jump) jump.value = x.target.id; } }), {rootMargin: '-30% 0px -60% 0px'});
  document.querySelectorAll('.topic').forEach(s => io.observe(s));
})();
</script>'''


def grade_label(g):
    """'GRADE 3 MATH' -> 'Grade 3', 'HS - WORLD HISTORY 1' -> 'World History 1', 'HIGH SCHOOL READING' -> 'High School'."""
    t = re.sub(r'^HS\s*-?\s*', '', g.strip())
    m = re.match(r'grade\s+(\d+)', t, re.I)
    if m: return f'Grade {m.group(1)}'
    if re.match(r'high school', t, re.I): return 'High School'
    t = t.title().replace(' To ', ' to ')
    return re.sub(r'\bVa/', 'VA/', re.sub(r'\bU\.S\.', 'U.S.', t, flags=re.I))


def slugify(t): return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def released_html(topics):
    """Released SOL Tests: subjects down the side, grades as tabs across the top."""
    side, opts, panels, idx = [], [], [], 0
    for n, tp in enumerate(topics):
        subj = re.sub(r'\s*SOL Tests$', '', tp['t'])
        sid = slugify(subj)
        side.append(f'<a href="#{sid}" data-subj="{sid}">{e(subj)}</a>')
        opts.append(f'<option value="{sid}">{e(subj)}</option>')
        tabs, bodies = [], []
        for k, g in enumerate(tp['groups']):
            gid = f'{sid}/{slugify(grade_label(g["t"]))}'
            sel = 'true' if k == 0 else 'false'
            tabs.append(f'<button role="tab" aria-selected="{sel}" data-tab="{gid}">{e(grade_label(g["t"]))}</button>')
            online, pdf = [], []
            for it in g['items']:
                (pdf if it['kind'] == 'pdf' else online).append(item_html('released', idx, it)); idx += 1
            cols = ''.join(f'<div class="group"><h3>{h}</h3><div class="items">{"".join(c)}</div></div>'
                           for h, c in (('Online tests', online), ('Printable PDFs', pdf)) if c)
            title = re.sub(r'^Hs\s*-?\s*', 'High School ', g['t'].title())
            title = re.sub(r'\bVa/', 'VA/', re.sub(r'\bU\.S\.', 'U.S.', title, flags=re.I))
            bodies.append(f'<div class="rpanel" role="tabpanel" data-panel="{gid}"{"" if k == 0 else " hidden"}>'
                          f'<h2>{e(title)}</h2>{cols}</div>')
        panels.append(f'<section class="rsubj" data-subj="{sid}"{"" if n == 0 else " hidden"}>'
                      f'<div class="rtabs" role="tablist" aria-label="{e(subj)} grades">{"".join(tabs)}</div>{"".join(bodies)}</section>')
    return (f'<aside class="toc rside"><b>Subjects</b>{"".join(side)}</aside>'
            f'<main><select class="jump" aria-label="Subject">{"".join(opts)}</select>{"".join(panels)}</main>')


RELEASED_JS = """<script>
(() => {
  const $$ = s => [...document.querySelectorAll(s)], jump = document.querySelector('.jump');
  function show(sid, gid, push) {
    const sec = document.querySelector(`.rsubj[data-subj="${sid}"]`) || document.querySelector('.rsubj');
    sid = sec.dataset.subj;
    $$('.rsubj').forEach(s => s.hidden = s !== sec);
    $$('.rside a').forEach(a => a.classList.toggle('on', a.dataset.subj === sid));
    jump.value = sid;
    const tabs = [...sec.querySelectorAll('[role=tab]')];
    const tab = tabs.find(t => t.dataset.tab === gid) || tabs.find(t => t.getAttribute('aria-selected') === 'true') || tabs[0];
    tabs.forEach(t => t.setAttribute('aria-selected', t === tab));
    sec.querySelectorAll('.rpanel').forEach(p => p.hidden = p.dataset.panel !== tab.dataset.tab);
    const bar = tab.parentElement; bar.scrollLeft = tab.offsetLeft - bar.offsetLeft - 18;
    if (push) history.replaceState(null, '', '#' + tab.dataset.tab);
  }
  $$('.rside a').forEach(a => a.onclick = ev => { ev.preventDefault(); show(a.dataset.subj, null, true); });
  jump.onchange = () => show(jump.value, null, true);
  $$('.rtabs [role=tab]').forEach(t => t.onclick = () => { show(t.dataset.tab.split('/')[0], t.dataset.tab, true); t.scrollIntoView({block: 'nearest', inline: 'nearest'}); });
  $$('.rtabs').forEach(bar => bar.addEventListener('keydown', ev => {
    if (!['ArrowLeft', 'ArrowRight'].includes(ev.key)) return;
    const ts = [...bar.children], i = ts.findIndex(t => t.getAttribute('aria-selected') === 'true');
    const n = ts[(i + (ev.key === 'ArrowRight' ? 1 : -1) + ts.length) % ts.length]; n.click(); n.focus();
  }));
  const h = decodeURIComponent(location.hash.slice(1)).split('/');
  show(h[0], h.length > 1 ? h.join('/') : null, false);
})();
</script>"""


def band(lv, title, sub, count_txt, crumb=''):
    L = LEVELS[lv]
    cr = f'<p class="crumbs"><a href="{lv}.html">{L["name"]}</a></p>' if crumb else ''
    return (f'<div class="band" style="--c:{L["c"]};--c2:{L["c2"]}"><div class="wrap">{cr}<h1>{e(title)}</h1>'
            + (f'<p>{e(sub)}</p>' if sub else '') + f'<p class="count">{count_txt}</p></div></div>')


def plural(n, w): return f'{n} {w}{"" if n == 1 else "s"}'


def build(data):
    home_of = {}
    for lv, L in LEVELS.items():
        for slug, name, grade in L['subjects']: home_of.setdefault(slug, (lv, name, grade))

    # level pages
    for lv, L in LEVELS.items():
        if lv == 'high':
            t = data['high']
            body = band('high', 'High School', 'High School SOL Test review',
                        f'{plural(len(t), "subject")} · {plural(count(t), "activity").replace("activitys", "activities")}')
            body += f'<div class="wrap subj" style="--c:var(--hi)">{topics_html("high", t, "Subjects")}</div>'
            (ROOT / 'high.html').write_text(page('High School', body, 'high.html', TOC_JS))
            continue
        cards = []
        for slug, name, grade in L['subjects']:
            t = data.get(slug, [])
            icons = [it['icon'] for tp in t for g in tp['groups'] for it in g['items'] if it['icon']][:4]
            th = ''.join(f'<span><img src="{e(i)}" alt="" loading="lazy"></span>' for i in icons) + '<span></span>' * (4 - len(icons))
            n = count(t)
            meta = f'{plural(n, "activity").replace("activitys", "activities")} · {plural(len(t), "topic")}' if n else 'Log in to see activities'
            cards.append(f'<a class="scard" href="{slug}.html" style="--c:{L["c"]}"><div class="thumbs">{th}</div>'
                         f'<div class="body"><h2>{e(name)}</h2><p>{e(grade)}</p><small>{meta}</small></div></a>')
        body = band(lv, L['name'], 'Choose Your Subject', '') + f'<div class="wrap"><div class="subjects">{"".join(cards)}</div></div>'
        (ROOT / f'{lv}.html').write_text(page(L['name'], body, f'{lv}.html'))

    # subject pages
    for slug, (lv, name, grade) in home_of.items():
        t = data.get(slug, [])
        L = LEVELS[lv]
        n = count(t)
        ct = f'{plural(len(t), "topic")} · {plural(n, "activity").replace("activitys", "activities")}' if n else ''
        if slug == 'released':  # covers every level, so navy rather than a level colour
            body = (f'<div class="band" style="--c:#1F4F86;--c2:#123C5C"><div class="wrap"><h1>{e(name)}</h1>'
                    f'<p>{e(grade)}</p><p class="count">{plural(len(t), "subject")} · {plural(n, "test")}</p></div></div>')
        else:
            body = band(lv, name, grade, ct, crumb=True)
        inner = released_html(t) if slug == 'released' else topics_html(slug, t, 'Topics')
        body += f'<div class="wrap subj" style="--c:{"#1F4F86" if slug == "released" else L["c"]}">{inner}</div>'
        cur = 'released.html' if slug == 'released' else f'{lv}.html'
        (ROOT / f'{slug}.html').write_text(page(name, body, cur, RELEASED_JS if slug == 'released' else TOC_JS))

    # home page: same nav and footer
    src = (ROOT / 'tools/index.src.html').read_text()
    (ROOT / 'index.html').write_text(src.replace('<!--#nav-->', nav('')).replace('<!--#footer-->', FOOTER))

    # activity player shell; its content comes from data/content.json
    meta = {slug: dict(level=lv, name=name) for slug, (lv, name, grade) in home_of.items()}
    meta['high'] = dict(level='high', name='High School')
    (ROOT / 'data/subjects.json').write_text(json.dumps(meta))
    body = '''<div class="wrap play" id="play">
  <p class="crumbs" id="crumbs"></p>
  <h1 id="title">Activity</h1>
  <div class="player" id="player">
    <div class="pbar"><span class="t" id="bar-t"></span>
      <a class="pbtn hide-sm" id="open" target="_blank" rel="noopener">Open on SOLpass</a>
      <button class="pbtn" id="fs">Full screen</button></div>
    <div class="screen"><div><img id="icon" alt="" hidden><h2>Game will be here</h2><p id="sub"></p></div></div>
  </div>
  <div class="more" id="more"></div>
</div>'''
    js = '''<script>
(async () => {
  const q = new URLSearchParams(location.search), s = q.get('s'), i = +q.get('i');
  const [data, meta] = await Promise.all(['data/content.json', 'data/subjects.json'].map(u => fetch(u).then(r => r.json())));
  const topics = data[s] || [], m = meta[s] || {name: '', level: 'elementary'};
  const lv = {elementary: ['Elementary School', 'var(--el)'], middle: ['Middle School', 'var(--mi)'], high: ['High School', 'var(--hi)']}[m.level];
  let n = 0, hit, topic;
  for (const tp of topics) for (const g of tp.groups) for (const it of g.items) { if (n++ === i) { hit = it; topic = tp; } }
  const G = ''' + json.dumps(GLYPH) + ''';
  const esc = t => t.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  document.querySelectorAll('.links a, .sheet a').forEach(a => { if (a.getAttribute('href') === m.level + '.html') a.setAttribute('aria-current', 'page'); });
  document.getElementById('play').style.setProperty('--c', lv[1]);
  if (!hit) { document.getElementById('title').textContent = 'Activity not found'; return; }
  const sub = s === 'high' ? '' : ` › <a href="${s}.html">${esc(m.name)}</a>`;
  document.getElementById('crumbs').innerHTML = `<a href="${m.level}.html">${lv[0]}</a>${sub} › ${esc(topic.t)}`;
  document.getElementById('title').textContent = hit.t + (hit.type ? ' – ' + hit.type : '');
  document.title = hit.t + ' – SOLpass';
  document.getElementById('bar-t').textContent = hit.t;
  document.getElementById('sub').textContent = [hit.type, topic.t].filter(Boolean).join(' · ');
  document.getElementById('open').href = hit.url;
  if (hit.icon) { const im = document.getElementById('icon'); im.src = hit.icon; im.hidden = false; }
  const p = document.getElementById('player');
  document.getElementById('fs').onclick = () => document.fullscreenElement ? document.exitFullscreen() : p.requestFullscreen();
  // the rest of this topic
  let k = 0; const cards = [];
  for (const tp of topics) for (const g of tp.groups) for (const it of g.items) {
    const idx = k++; if (tp !== topic || idx === i) continue;
    const ext = it.kind !== 'play', href = ext ? it.url : `play.html?s=${s}&i=${idx}`;
    const th = it.icon ? `<span class="thumb"><img src="${esc(it.icon)}" alt="" loading="lazy"></span>` : `<span class="thumb none">${it.kind === 'pdf' ? G.pdf : G.play}</span>`;
    cards.push(`<a class="item" href="${href}"${ext ? ' target="_blank" rel="noopener"' : ''}>${th}<span class="txt"><b>${esc(it.t)}</b>${it.type ? `<small>${esc(it.type)}</small>` : ''}</span>${ext ? `<span class="kind">${it.kind === 'pdf' ? 'PDF' : 'WEB'}</span>` : ''}</a>`);
  }
  if (cards.length) document.getElementById('more').innerHTML = `<h2>More in ${esc(topic.t)}</h2><div class="items">${cards.join('')}</div>`;
})();
</script>'''
    (ROOT / 'play.html').write_text(page('Activity', body, '', js))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        data = clean(json.load(open(sys.argv[1])))
        (ROOT / 'data/content.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    data = json.loads((ROOT / 'data/content.json').read_text())
    build(data)
    for k, v in data.items(): print(f'{k:12} {len(v):3} topics {count(v):4} items')
