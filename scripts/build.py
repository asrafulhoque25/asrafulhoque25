"""Build the SVG cards for the GitHub profile README.

Static cards (hero, buttons, terminal, stack) never change; data cards (numbers,
heatmap, months, languages) are redrawn from the GitHub API every night by
.github/workflows/cards.yml. Run locally without a token to use data/sample.json.
"""
import io, json, os, sys, urllib.request, datetime as dt
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / 'assets' / 'cards'
USER = 'asrafulhoque25'

# palette shared with asrafulhoque25.github.io
INK, CARD, LINE, BONE, BONE2, MUTE = '#0a0a0a', '#111111', '#242424', '#f4f2ee', '#c9c7c2', '#8a8884'
ACC, ACC2, GREEN = '#4d6bff', '#8ea2ff', '#3ddc84'
W = 880
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
XB = ROOT / 'assets/fonts/Figtree-ExtraBold.woff2'
SB = ROOT / 'assets/fonts/Figtree-SemiBold.woff2'


# ---------------------------------------------------------------- outlined text
@lru_cache(maxsize=None)
def _font(path):
    f = TTFont(str(path)); f.flavor = None
    buf = io.BytesIO(); f.save(buf)
    font = hb.Font(hb.Face(hb.Blob(buf.getvalue())))
    tt = TTFont(io.BytesIO(buf.getvalue()))
    return font, tt, tt.getGlyphSet(), tt['head'].unitsPerEm


def text_path(s, size, path=XB, tracking=-0.02):
    """Outline text so it renders the same everywhere. Returns (d, width)."""
    font, tt, gs, upm = _font(path)
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
    hb.shape(font, buf, {})
    order, k, pen, x = tt.getGlyphOrder(), size / upm, SVGPathPen(gs), 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gs[order[info.codepoint]].draw(TransformPen(pen, (k, 0, 0, -k, x, 0)))
        x += pos.x_advance * k + tracking * size
    return pen.getCommands(), x


def T(s, x, y, size, fill=BONE, path=XB, anchor='start', tracking=-0.02, extra=''):
    d, w = text_path(s, size, path, tracking)
    if anchor == 'middle': x -= w / 2
    if anchor == 'end': x -= w
    return f'<path d="{d}" fill="{fill}" transform="translate({x:.1f} {y:.1f})"{extra}/>'


def t(s, x, y, size=13, fill=BONE2, family=SANS, weight=400, anchor='start', extra=''):
    """Plain system-font text for small labels."""
    s = s.replace('&', '&amp;').replace('<', '&lt;')
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>')


def card(h, body, w=W, style=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>{style}</style>'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{CARD}" stroke="{LINE}"/>{body}</svg>')


def eyebrow(s, x, y):
    return t(s.upper(), x, y, 11, ACC2, MONO, 600, extra=' letter-spacing="2"')


def save(name, svg):
    (CARDS / name).write_text(svg, encoding='utf-8')
    print('wrote', name, len(svg) // 1024, 'KB')


# ---------------------------------------------------------------- static cards
def hero():
    logo = json.loads((ROOT / 'assets/brand/logo.json').read_text())
    lx, ly, lw, lh = logo['box']
    s = 150 / lh
    tags = ['Shopify', 'React · Next.js', 'WordPress', 'Webflow', 'AI integrations']
    pills, px = '', 300
    for tg in tags:
        w = 16 + len(tg) * 7.2
        pills += (f'<rect x="{px}" y="196" width="{w:.0f}" height="28" rx="14" fill="none" stroke="{LINE}"/>'
                  + t(tg, px + w / 2, 214.5, 12, BONE2, MONO, 500, 'middle'))
        px += w + 8
    body = (
        # soft cobalt glow behind the logo
        f'<defs><radialGradient id="g" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{ACC}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{ACC}" stop-opacity="0"/></radialGradient></defs>'
        f'<circle cx="150" cy="140" r="150" fill="url(#g)"/>'
        f'<g class="logo" transform="translate({150 - (lx + lw / 2) * s:.1f} {140 - (ly + lh / 2) * s:.1f}) scale({s:.4f})">{logo["body"]}</g>'
        + eyebrow('Full-stack web developer · Dhaka', 300, 70)
        + T("Hi, I'm Md Asraful Hoque", 300, 118, 38)
        + t('I build fast Shopify stores, websites and web apps,', 300, 152, 15, BONE2)
        + t('from Figma to deploy, with AI features that save teams time.', 300, 174, 15, BONE2)
        + pills
        # available badge with a pulsing dot
        + f'<rect x="{W-212}" y="24" width="188" height="30" rx="15" fill="#0f1f16" stroke="#1d3a28"/>'
        + f'<circle class="pulse" cx="{W-194}" cy="39" r="4.5" fill="{GREEN}"/>'
        + t('AVAILABLE FOR WORK', W - 182, 43.5, 11, GREEN, MONO, 600, extra=' letter-spacing="1.2"')
    )
    style = ('.pulse{animation:p 2s infinite;transform-origin:center;transform-box:fill-box}'
             '@keyframes p{0%,100%{opacity:1}50%{opacity:.25}}'
             '.logo{animation:in 1s cubic-bezier(.22,1,.36,1) both}@keyframes in{from{opacity:0}to{opacity:1}}')
    save('hero.svg', card(280, body, style=style))


BUTTONS = [  # file, label, hint, filled
    ('btn-portfolio.svg', 'Portfolio', 'asrafulhoque25.github.io', True),
    ('btn-linkedin.svg', 'LinkedIn', 'in/asrafulhoque25', False),
    ('btn-fiverr.svg', 'Fiverr', 'hire me', False),
    ('btn-blog.svg', 'Blog', 'notes', False),
    ('btn-email.svg', 'Email', 'say hi', False),
]


def buttons():
    for f, label, hint, filled in BUTTONS:
        lw = text_path(label, 15, SB, 0)[1]
        w = int(28 + lw + (10 + len(hint) * 6.6 if hint else 0))
        bg, fg, hc = (ACC, '#ffffff', '#dfe5ff') if filled else (CARD, BONE, MUTE)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="40" viewBox="0 0 {w} 40">'
               f'<rect x="0.5" y="0.5" width="{w-1}" height="39" rx="12" fill="{bg}" stroke="{ACC if filled else LINE}"/>'
               + T(label, 14, 25.5, 15, fg, SB, tracking=0)
               + t(hint, 24 + lw, 25, 11, hc, MONO) + '</svg>')
        save(f, svg)


SERVICES = [  # icon, title, two lines, tags
    ('bag', 'Shopify stores', ['Custom themes in Liquid, from Figma', 'to a fast store that sells.'], ['Liquid', 'Theme 2.0', 'Speed']),
    ('site', 'Business websites', ['WordPress and Webflow sites your team', 'can edit, with clean SEO.'], ['WordPress', 'Webflow', 'SEO']),
    ('app', 'Web apps & dashboards', ['React and Next.js apps, APIs in', 'Laravel or Node, deployed and fast.'], ['Next.js', 'Laravel', 'APIs']),
    ('spark', 'AI integrations', ['Chatbots, AI search and automation', 'with OpenAI, Claude and Gemini.'], ['Chatbots', 'AI search', 'Automation']),
]


def icon(kind, x, y, c):
    """Small line icons drawn in code, 28px box."""
    sw = f'fill="none" stroke="{c}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
    if kind == 'bag':
        return (f'<path {sw} d="M{x+5} {y+10}h18l-1.5 15h-15z"/>'
                f'<path {sw} d="M{x+10} {y+10}v-2.5a4 4 0 0 1 8 0v2.5"/>')
    if kind == 'site':
        return (f'<rect {sw} x="{x+3}" y="{y+5}" width="22" height="18" rx="3"/>'
                f'<path {sw} d="M{x+3} {y+10}h22"/><circle cx="{x+7}" cy="{y+7.6}" r="1" fill="{c}"/>')
    if kind == 'app':
        return (f'<rect {sw} x="{x+3}" y="{y+4}" width="9" height="9" rx="2"/><rect {sw} x="{x+16}" y="{y+4}" width="9" height="9" rx="2"/>'
                f'<rect {sw} x="{x+3}" y="{y+17}" width="9" height="9" rx="2"/><rect x="{x+16}" y="{y+17}" width="9" height="9" rx="2" fill="{c}"/>')
    return (f'<path fill="{c}" d="M{x+13} {y+3}l2.6 7.4 7.4 2.6-7.4 2.6L{x+13} {y+23}l-2.6-7.4L{x+3} {y+13}l7.4-2.6z"/>'
            f'<path fill="{c}" d="M{x+23} {y+19}l1 2.6 2.6 1-2.6 1-1 2.6-1-2.6-2.6-1 2.6-1z"/>')


def services():
    """What clients can hire me for: four tiles plus a strip of facts."""
    body = T('What I can build for you', 36, 62, 30) + T('.', 36 + text_path('What I can build for you', 30)[1], 62, 30, ACC)
    tw, th, gx = (W - 72 - 14) / 2, 150, 14
    for i, (ic, title, lines, tags) in enumerate(SERVICES):
        x, y = 36 + (i % 2) * (tw + gx), 88 + (i // 2) * (th + gx)
        hi = i == 0
        body += (f'<rect class="s" style="animation-delay:{i * .12:.2f}s" x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="14" '
                 f'fill="{INK}" stroke="{ACC if hi else LINE}"/>'
                 f'<rect x="{x+20:.1f}" y="{y+20}" width="44" height="44" rx="12" fill="{ACC if hi else "#1a1d2e"}"/>'
                 + icon(ic, x + 28, y + 28, '#ffffff' if hi else ACC2)
                 + T(title, x + 80, y + 49, 20)
                 + t(lines[0], x + 20, y + 92, 13, BONE2) + t(lines[1], x + 20, y + 110, 13, BONE2))
        px = x + 20
        for tg in tags:
            w = 14 + len(tg) * 6.6
            body += (f'<rect x="{px:.1f}" y="{y+122}" width="{w:.0f}" height="20" rx="10" fill="none" stroke="{LINE}"/>'
                     + t(tg, px + w / 2, y + 135.5, 10.5, MUTE, MONO, 500, 'middle'))
            px += w + 6
    # facts strip
    y = 88 + 2 * (th + gx) + 8
    facts = [('2018', 'building for the web since'), ('Sr. Web Dev', 'at Getweb Limited, Dhaka'),
             ('Figma to live', 'design and code, one person'), ('GMT+6', 'works with US, UK, EU')]
    fw = (W - 72) / 4
    body += f'<line x1="36" y1="{y}" x2="{W-36}" y2="{y}" stroke="{LINE}"/>'
    for i, (big, small) in enumerate(facts):
        fx = 36 + i * fw
        body += T(big, fx, y + 40, 22, ACC if i == 0 else BONE) + t(small, fx, y + 62, 11.5, MUTE, MONO)
    style = '.s{animation:f .6s ease both}@keyframes f{from{opacity:.4}to{opacity:1}}'
    save('services.svg', card(y + 88, body, style=style))


STACK = [
    ('Frontend', [('HTML5', '#e34c26'), ('CSS3', '#563d7c'), ('JavaScript', '#f1e05a'), ('TypeScript', '#3178c6'),
                  ('React', '#61dafb'), ('Next.js', '#f4f2ee'), ('Tailwind CSS', '#38bdf8'), ('GSAP', '#88ce02')]),
    ('Commerce & CMS', [('Shopify · Liquid', '#95bf47'), ('WordPress', '#21759b'), ('WooCommerce', '#96588a'),
                        ('Webflow', '#146ef5'), ('ACF', '#00e4bc')]),
    ('Backend', [('PHP', '#777bb4'), ('Laravel', '#ff2d20'), ('Node.js', '#5fa04e'), ('MySQL', '#4479a1'), ('REST APIs', ACC2)]),
    ('AI', [('OpenAI', '#10a37f'), ('Claude', '#d97757'), ('Gemini', '#8e75ff'), ('Chatbots & AI search', ACC2)]),
    ('Tools', [('Figma', '#f24e1e'), ('Git & GitHub', '#f4f2ee'), ('Vercel', '#f4f2ee'), ('VS Code', '#007acc')]),
]


def stack():
    body = T('What I build with', 36, 62, 30) + T('.', 36 + text_path('What I build with', 30)[1], 62, 30, ACC)
    y = 108
    for label, items in STACK:
        body += t(label.upper(), 36, y + 4, 11, MUTE, MONO, 600, extra=' letter-spacing="1.5"')
        x = 200
        for name, col in items:
            w = 34 + len(name) * 7.3
            if x + w > W - 36:          # wrap long rows onto a second line
                x, y = 200, y + 36
            body += (f'<rect x="{x}" y="{y-14}" width="{w:.0f}" height="28" rx="8" fill="{INK}" stroke="{LINE}"/>'
                     f'<circle cx="{x+14}" cy="{y}" r="4" fill="{col}"/>' + t(name, x + 24, y + 4.5, 12, BONE, MONO, 500))
            x += w + 8
        y += 44
    save('stack.svg', card(y + 8, body))


# ---------------------------------------------------------------- data
QUERY = '''query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions
weeks{contributionDays{date contributionCount}}}}}}'''


def api(url, token, data=None):
    req = urllib.request.Request(url, data=data, headers={'Authorization': f'bearer {token}',
                                                          'User-Agent': USER, 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch():
    token = os.environ.get('STATS_TOKEN')
    if not token:
        return json.loads((ROOT / 'data/sample.json').read_text())
    cal = api('https://api.github.com/graphql', token,
              json.dumps({'query': QUERY, 'variables': {'u': USER}}).encode())
    cal = cal['data']['user']['contributionsCollection']['contributionCalendar']
    days = [(d['date'], d['contributionCount']) for w in cal['weeks'] for d in w['contributionDays']]
    langs = {}
    for r in api(f'https://api.github.com/users/{USER}/repos?per_page=100&type=owner', token):
        if r['fork']:
            continue
        for k, v in api(r['languages_url'], token).items():
            langs[k] = langs.get(k, 0) + v
    return {'total': cal['totalContributions'], 'days': days, 'languages': langs,
            'updated': dt.date.today().isoformat()}


def fmt_date(s):
    return dt.date.fromisoformat(s).strftime('%-d %b %Y')


# ---------------------------------------------------------------- data cards
def numbers(d):
    days = d['days']
    months = {}
    for ds, c in days:
        months[ds[:7]] = months.get(ds[:7], 0) + c
    bm = max(months, key=months.get) if months else '2026-01'
    bd = max(days, key=lambda x: x[1]) if days else ('2026-01-01', 0)
    tiles = [(f"{d['total']}", 'contributions in', 'the last year', True),
             (f'{months.get(bm, 0)}', 'my most productive month,', dt.date.fromisoformat(bm + '-01').strftime('%B %Y'), False),
             (f'{bd[1]}', 'my record for a single day,', fmt_date(bd[0]), False)]
    body = T('On GitHub', 36, 58, 30) + t(f"redrawn every night · {fmt_date(d['updated'])}", W - 36, 52, 11, MUTE, MONO, anchor='end')
    tw = (W - 72 - 24) / 3
    for i, (num, a, b, hi) in enumerate(tiles):
        x = 36 + i * (tw + 12)
        body += (f'<rect x="{x:.1f}" y="80" width="{tw:.1f}" height="120" rx="14" fill="{ACC if hi else INK}" stroke="{ACC if hi else LINE}"/>'
                 + T(num, x + 20, 140, 52, '#ffffff' if hi else BONE)
                 + t(a, x + 20, 166, 12, '#dfe5ff' if hi else MUTE, MONO)
                 + t(b, x + 20, 184, 12, '#dfe5ff' if hi else MUTE, MONO))
    save('numbers.svg', card(222, body))


def heat_colour(c, mx):
    if c == 0:
        return '#1a1a1a', MUTE
    f = c / max(mx, 1)
    steps = ['#1e2a66', '#2b3f9c', '#3a55d6', ACC, ACC2]
    return steps[min(4, int(f * 4.999))], '#ffffff' if f < .8 else INK


def heatmap(d):
    days = d['days'][-26 * 7:]
    # start on a Sunday column, like GitHub's calendar
    while days and dt.date.fromisoformat(days[0][0]).weekday() != 6:
        days = days[1:]
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    total = sum(c for _, c in days)
    mx = max((c for _, c in days), default=1)
    cell, gap, x0, y0 = 26, 5, 36, 104
    body = T(str(total), 36, 62, 30, ACC) + T('contributions in the last 6 months', 36 + text_path(str(total), 30)[1] + 10, 62, 22)
    last_m = None
    for wi, wk in enumerate(weeks):
        m = wk[0][0][5:7]
        if m != last_m:
            body += t(dt.date.fromisoformat(wk[0][0]).strftime('%b'), x0 + wi * (cell + gap), 92, 11, MUTE, MONO)
            last_m = m
        for di, (ds, c) in enumerate(wk):
            bg, fg = heat_colour(c, mx)
            x, y = x0 + wi * (cell + gap), y0 + di * (cell + gap)
            body += (f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="6" fill="{bg}"><title>{ds}: {c}</title></rect>')
            if c:
                body += t(str(c), x + cell / 2, y + 17, 10, fg, MONO, 600, 'middle')
    yb = y0 + 7 * (cell + gap) + 14
    body += t('contributions per day', 36, yb, 11, MUTE, MONO)
    lx = W - 36 - 5 * 18 - 40
    body += t('less', lx - 8, yb, 11, MUTE, MONO, anchor='end')
    for i, col in enumerate(['#1a1a1a', '#1e2a66', '#2b3f9c', ACC, ACC2]):
        body += f'<rect x="{lx + i * 18}" y="{yb - 11}" width="13" height="13" rx="3" fill="{col}"/>'
    body += t('more', lx + 5 * 18 + 4, yb, 11, MUTE, MONO)
    save('heatmap.svg', card(yb + 24, body))


def months(d):
    tot = {}
    for ds, c in d['days']:
        tot[ds[:7]] = tot.get(ds[:7], 0) + c
    keys = sorted(tot)[-12:]
    mx = max((tot[k] for k in keys), default=1) or 1
    best = max(keys, key=tot.get) if keys else None
    body = T('Up to', 36, 62, 30) + T(str(tot.get(best, 0)), 36 + text_path('Up to ', 30)[1], 62, 30, ACC)
    body += T('contributions a month', 36 + text_path(f'Up to {tot.get(best, 0)} ', 30)[1], 62, 30)
    bw, gap, base, top = 52, 14.6, 250, 110
    for i, k in enumerate(keys):
        h = max(4, (base - top) * tot[k] / mx)
        x = 36 + i * (bw + gap)
        hi = k == best
        body += (f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{bw}" height="{h:.1f}" rx="7" '
                 f'fill="{ACC if hi else "#262626"}"/>'
                 + t(str(tot[k]), x + bw / 2, base - h - 8, 12, ACC2 if hi else BONE2, MONO, 600, 'middle')
                 + t(dt.date.fromisoformat(k + '-01').strftime('%b'), x + bw / 2, base + 20, 11, MUTE, MONO, anchor='middle'))
    save('months.svg', card(base + 40, body))


LANG_COL = {'JavaScript': '#f1e05a', 'TypeScript': '#3178c6', 'HTML': '#e34c26', 'CSS': '#563d7c', 'SCSS': '#c6538c',
            'PHP': '#4f5d95', 'Liquid': '#95bf47', 'Blade': '#f7523f', 'Python': '#3572a5', 'Vue': '#41b883'}


def languages(d):
    langs = sorted(d['languages'].items(), key=lambda x: -x[1])
    total = sum(v for _, v in langs) or 1
    # languages under 1% are folded into Other so the legend never shows 0%
    big = [(k, v) for k, v in langs if v / total >= 0.01]
    top, rest = big[:7], total - sum(v for _, v in big[:7])
    if rest:
        top.append(('Other', rest))
    body = T('Languages I ship in', 36, 62, 30) + t('by code size · own repos', W - 36, 56, 11, MUTE, MONO, anchor='end')
    x, bw = 36, W - 72
    for name, v in top:
        w = bw * v / total
        body += f'<rect x="{x:.1f}" y="88" width="{max(w - 3, 2):.1f}" height="14" rx="4" fill="{LANG_COL.get(name, "#555")}"/>'
        x += w
    for i, (name, v) in enumerate(top):
        cx, cy = 36 + (i % 4) * 205, 136 + (i // 4) * 26
        body += (f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{LANG_COL.get(name, "#555")}"/>'
                 + t(name, cx + 16, cy, 13, BONE, MONO, 600) + t(f'{v * 100 / total:.0f}%', cx + 24 + len(name) * 8, cy, 12, MUTE, MONO))
    save('languages.svg', card(136 + ((len(top) - 1) // 4) * 26 + 34, body))


if __name__ == '__main__':
    CARDS.mkdir(parents=True, exist_ok=True)
    if '--static' in sys.argv or not (CARDS / 'hero.svg').exists():
        hero(); buttons(); services(); stack()
    d = fetch()
    if os.environ.get('STATS_TOKEN'):
        (ROOT / 'data/stats.json').write_text(json.dumps(d, indent=1))
    numbers(d); heatmap(d); months(d); languages(d)
