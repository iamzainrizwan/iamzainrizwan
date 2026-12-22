#!/usr/bin/env python3
"""Draws poster/*.svg and README.md from content.toml. Both are overwritten: edit content.toml instead.
Text becomes outlines, so nobody needs the fonts to view the images.

    python3 -m venv ~/.venvs/poster && ~/.venvs/poster/bin/pip install uharfbuzz   # once
    ~/.venvs/poster/bin/python src/build.py
"""
import subprocess, sys, tomllib, uharfbuzz as hb
from html import escape
from pathlib import Path
SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = ROOT / 'poster'
C = tomllib.loads((SRC / 'content.toml').read_text())
NEWS, PLEX = f'{SRC}/fonts/Newsreader.ttf', f'{SRC}/fonts/IBMPlexMono-%s.ttf'
P, W, K, SOFT, MUTED, GREEN = '#a769ff', '#fff', '#000', '#c9c9c9', '#9e9e9e', '#5fe3a1'
_c = {}
def face(path):
    if path not in _c: _c[path] = hb.Face(hb.Blob.from_file_path(path))
    return _c[path]
def text(s, x, y, size, fill=W, font='serif', w=800, track=0, anchor='start'):
    """returns (svg path, advance width); y is the baseline"""
    if font == 'serif':
        f = hb.Font(face(NEWS)); f.set_variations({'wght': w, 'opsz': max(6, min(72, size))})
    else:
        f = hb.Font(face(PLEX % {400: 'Regular', 700: 'Bold'}[w]))
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(f, b)
    k = size / f.face.upem
    total = sum(p.x_advance for p in b.glyph_positions) * k + track * size * len(s)
    if anchor == 'end': x -= total
    cx, d, n = x, [], lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
    assert all(g.codepoint for g in b.glyph_infos), f'missing glyph in {s!r}'
    for g, p in zip(b.glyph_infos, b.glyph_positions):
        ox, oy = cx + p.x_offset * k, y - p.y_offset * k
        pt = lambda a, c: f'{n(ox + a * k)} {n(oy - c * k)}'
        fn = hb.DrawFuncs()
        fn.set_move_to_func(lambda a, c, _: d.append('M' + pt(a, c)))
        fn.set_line_to_func(lambda a, c, _: d.append('L' + pt(a, c)))
        fn.set_quadratic_to_func(lambda a, c, e, g_, _: d.append('Q' + pt(a, c) + ' ' + pt(e, g_)))
        fn.set_cubic_to_func(lambda a, c, e, g_, h, i, _: d.append('C' + pt(a, c) + ' ' + pt(e, g_) + ' ' + pt(h, i)))
        fn.set_close_path_func(lambda _: d.append('Z'))
        f.draw_glyph(g.codepoint, fn, None)
        cx += p.x_advance * k + track * size
    return f'<path fill="{fill}" d="{"".join(d)}"/>', total
_plain = text
def text(s, x, y, size, fill=W, font='serif', w=800, track=0, anchor='start'):
    # newsreader has no arrow, so borrow plex mono's
    if font == 'mono' or '→' not in s: return _plain(s, x, y, size, fill, font, w, track, anchor)
    out, x0 = '', x
    for i, part in enumerate(s.split('→')):
        if i: p, a = _plain('→', x, y, size * .9, fill, 'mono', 400); out += p; x += a
        if part: p, a = _plain(part, x, y, size, fill, 'serif', w, track); out += p; x += a
    return out, x - x0
def rect(x, y, w, h, fill): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'
def runs(parts, x, y, size, **kw):
    """parts: (text, fill, highlighted?) laid end to end"""
    out = []
    for s, fill, hl in parts:
        p, adv = text(s, x, y, size, fill, **kw)
        if hl: out.append(rect(round(x - size * .08, 2), round(y - size * .8, 2), round(adv + size * .16, 2), round(size * 1.12, 2), P))
        out.append(p); x += adv
    return ''.join(out), x
files = {}   # written at the end, so a mistake in content.toml leaves the old poster alone
def save(name, w, h, label, body, css=''):
    files[name] = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
        f'<title>{escape(label)}</title>{f"<style>{css}</style>" if css else ""}{rect(0, 0, w, h, K)}{body}</svg>\n')

# the % mark maps onto itself after half a turn, so it can spin and land where it started
def mark(cx, cy, size):
    s = size / 24
    return (f'<g transform="translate({cx} {cy}) scale({s:.4f})"><g class="m">'
            f'<rect x="-12" y="-12" width="9" height="9" fill="{P}"/><rect x="3" y="3" width="9" height="9" fill="{P}"/>'
            f'<polygon points="-12,12 -8,12 12,-12 8,-12" fill="{W}"/></g></g>')

WINS = [(x['result'], x.get('ticker', x['what'])) for s in C['section'] if s['kind'] == 'wins' for x in s['items']]
def ticker(w, h, size, label, y0=2):
    base = y0 + h / 2 + size * .33
    lab, lw = text(label, 16, base, size, K, 'mono', 700)
    lx = round(16 + lw + 16)
    items, x = [], 0
    for a, b in WINS:
        r, x = runs([(a, P, False)], x, base, size, font='mono', w=700)
        r2, x = runs([(' ' + b, W, False)], x, base, size, font='mono', w=400)
        items.append(r + r2); x += size * 2.6
    belt = ''.join(items); n = 2 if x > w else 3
    copies = ''.join(f'<g transform="translate({i * x:.2f} 0)">{belt}</g>' for i in range(n))
    css = (f'.b{{animation:b {x / 40:.0f}s linear infinite}}@keyframes b{{to{{transform:translateX(-{x:.2f}px)}}}}'
           '.m{animation:m 9s cubic-bezier(.7,0,.2,1) infinite}@keyframes m{0%,88%{transform:rotate(0)}100%{transform:rotate(180deg)}}'
           '@media(prefers-reduced-motion:reduce){.b,.m{animation:none}}')
    svg = (f'<clipPath id="c"><rect x="{lx}" y="{y0}" width="{w - lx - 2}" height="{h}"/></clipPath>'
           f'<g clip-path="url(#c)"><g transform="translate({lx + 20} 0)"><g class="b">{copies}</g></g></g>'
           f'{rect(2, y0, lx - 2, h, P)}{lab}{rect(0, y0 + h, w, 2, W)}')
    return svg, css

B = C['banner']
def headline(line):
    """'like *this* one': the starred part gets the purple block"""
    return [(p, K if i % 2 else W, i % 2) for i, p in enumerate(line.split('*')) if p]
SITE = B['link'].split('//')[-1].strip('/')
LABEL = f"{' '.join(B['name'])}. {' '.join(B['headline']).replace('*', '')} {B['about']}. {SITE}"
def frame(w, h): return rect(0, 0, w, 2, W) + rect(0, 0, 2, h, W) + rect(w - 2, 0, 2, h, W) + rect(0, h - 2, w, 2, W)

# --- banner, desktop: ticker / mark | name / footer
w, h = 848, 424
t, css = ticker(w, 40, 14, '% tail wins')
b = [t, mark(152, 209, 208), rect(302, 44, 2, 332, W)]
b.append(text(B['label'], 334, 82, 13, P, 'mono', 700)[0])
b.append(text(B['name'][0], 329, 168, 108, track=-.035)[0])
b.append(text(B['name'][1], 329, 256, 108, track=-.035)[0])
b.append(runs(headline(B['headline'][0]), 334, 316, 25, w=500)[0])
b.append(runs(headline(B['headline'][1]), 334, 348, 25, w=500)[0])
b.append(rect(0, 376, w, 2, W) + text(B['about'], 24, 405, 14, SOFT, 'mono', 400)[0])
_, tw = text(SITE + ' →', 0, 0, 14, K, 'mono', 700)
b.append(rect(round(w - 48 - tw), 378, round(48 + tw), 46, W) + text(SITE + ' →', w - 24, 405, 14, K, 'mono', 700, anchor='end')[0])
save('banner', w, h, LABEL, ''.join(b) + frame(w, h), css)

# --- banner, phone
w, h = 360, 356
t, css = ticker(w, 34, 12, '% tail wins')
b = [t, mark(309, 90, 56)]
b.append(text(B['name'][0], 17, 122, 76, track=-.035)[0])
b.append(text(B['name'][1], 17, 184, 76, track=-.035)[0])
b.append(runs(headline(B['headline'][0]), 20, 226, 20, w=500)[0])
b.append(runs(headline(B['headline'][1]), 20, 252, 20, w=500)[0])
b.append(rect(0, 274, w, 2, W) + text(B['about_phone'], 20, 300, 12.5, SOFT, 'mono', 400)[0])
b.append(rect(0, 316, w, 40, W) + text(SITE, 20, 341, 14, K, 'mono', 700)[0] + text('→', w - 20, 341, 14, K, 'mono', 700, anchor='end')[0])
save('banner-m', w, h, LABEL, ''.join(b) + rect(0, 0, w, 2, W) + rect(0, 0, 2, h, W) + rect(w - 2, 0, 2, h, W), css)


# ---------- everything under the banner ----------
AMBER = '#ffc46b'
def width(s, size, **kw): return text(s, 0, 0, size, **kw)[1]
def wrap(s, size, maxw, **kw):
    lines, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if cur and width(t, size, **kw) > maxw: lines.append(cur); cur = word
        else: cur = t
    return lines + [cur]
def para(lines, x, y, size, lead, fill, **kw):
    return ''.join(text(l, x, y + j * lead, size, fill, **kw)[0] for j, l in enumerate(lines))
def fit(s, size, maxw, **kw):
    while width(s, size, **kw) > maxw: size -= .5
    return size
def sides(w, h, left=True, right=True, bottom=W, bh=2):
    return rect(0, h - bh, w, bh, bottom) + (rect(0, 0, 2, h, W) if left else '') + (rect(w - 2, 0, 2, h, W) if right else '')

DOTS = {'green': GREEN, 'amber': AMBER}
md = []   # (file, width, alt, link)
def tiles(rows, size, h, mh):
    """two to a row. every tile in a section is as tall as the one with the most text"""
    if len(rows) % 2: sys.exit(f"content.toml: tiles sit in pairs, but there's an odd number here: {', '.join(r['name'] for r in rows)}")
    X, MX = (24, 22), (20, 14)
    dl = [wrap(r['text'], 16, 424 - X[i % 2] - 26, w=400) for i, r in enumerate(rows)]
    ml = [wrap(r.get('phone', r['text']), 14, 180 - MX[i % 2] - 12, w=400) for i, r in enumerate(rows)]
    first = lambda r: (48 if 'status' in r else 27) + size * .78 + 31
    h = max([h] + [round(first(r) + (len(l) - 1) * 22 + (62 if 'stack' in r else 19)) for r, l in zip(rows, dl)])
    mh = max([mh] + [66 + 17 * (len(l) - 1) + 13 for l in ml])
    for i, r in enumerate(rows):
        left = i % 2 == 0; name, link = r['name'], r.get('link'); f = 't-' + name.replace('/', ''); alt = f"{name}: {r['text']}"
        w, x, ly = 424, X[i % 2], first(r); ny = ly - 31
        b = [rect(0, 0, w, h, K)]
        if 'status' in r: b += [rect(x, 27, 8, 8, DOTS[r.get('dot', 'green')]), text(r['status'], x + 16, 35.5, 12.5, MUTED, 'mono', 400)[0]]
        if link: b.append(text('→', w - 24, 36 if 'status' in r else ny - 4, 16, P, 'mono', 700, anchor='end')[0])
        b.append(text(name, x - 1, ny, fit(name, size, w - x - 50, track=-.03), W, track=-.03)[0])
        b.append(para(dl[i], x, ly, 16, 22, SOFT, w=400))
        if 'stack' in r: b.append(text(r['stack'], x, h - 26, 12.5, MUTED, 'mono', 400)[0])
        save(f, w, h, alt, ''.join(b) + sides(w, h, left))
        w, x = 180, MX[i % 2]
        ns = fit(name, 29 if 'status' in r else 24, 160 - x - 10, track=-.03)
        b = [rect(0, 0, w, mh, K), text(name, x - 1, 41, ns, W, track=-.03)[0], para(ml[i], x, 66, 14, 17, SOFT, w=400)]
        if link: b.append(text('→', w - 12, 40, 13, P, 'mono', 700, anchor='end')[0])
        save(f + '-m', w, mh, alt, ''.join(b) + sides(w, mh, left))
        md.append((f, '50%', alt, link))
def full(name, alt, link, d, m, css='', mcss=''):
    save(name, 848, d[0], alt, rect(0, 0, 848, d[0], K) + d[1], css); save(name + '-m', 360, m[0], alt, rect(0, 0, 360, m[0], K) + m[1], mcss)
    md.append((name, '100%', alt, link))
def head(title, note='', top=False, mnote=None):
    def one(w, h, x, size, ns, note):
        b = text(title, x - 1, h / 2 + size * .27, size, track=-.03)[0]
        if note: b += text(note, w - x, h / 2 + ns * .33, ns, MUTED, 'mono', 400, anchor='end')[0]
        return h, b + sides(w, h) + (rect(0, 0, w, 2, W) if top else '')
    full('h-' + title, f'{title} {note}'.strip(), None, one(848, 72, 24, 34, 13, note), one(360, 54, 20, 25, 11, mnote or note))

def wins(sec):
    items = sec['items']
    def one(w, cols, cw, ch, x0, y0, big, small, lead):
        b = text(sec['title'], x0, y0, 13, K, 'mono', 700)[0]
        for i, r in enumerate(items):
            x, y = x0 + (i % cols) * cw, y0 + 24 + (i // cols) * ch
            b += rect(x, y, cw - 16, 2, K) + text(r['when'], x, y + 22, 12, K, 'mono', 400)[0]
            b += text(r['result'], x - 1, y + 24 + big, fit(r['result'], big, cw - 20, track=-.03), K, track=-.03)[0]
            b += para(wrap(r['what'], small, cw - 20, w=400), x, y + 48 + big, small, lead, K, w=400)
        h = y0 + -(-len(items) // cols) * ch + (18 if cols == 2 else 4)
        return h, rect(0, 0, w, h, W) + b
    full('wins', f"{sec['title']}. " + '. '.join(f"{r['when']} {r['result']}, {r['what']}" for r in items), None,
         one(848, 4, 204, 160, 24, 36, 36, 16, 20), one(360, 2, 166, 124, 20, 32, 28, 14, 17))
def table(sec):
    b, y = '', 38
    for r in sec['items']:
        ls = wrap(r['text'], 18, 672, w=400)
        b += text(r['name'], 24, y, 14, P, 'mono', 700)[0] + para(ls, 152, y, 18, 23, W, w=400); y += 33 + 23 * (len(ls) - 1)
    b += text(sec['footer'], 24, y + 8, 12.5, MUTED, 'mono', 400)[0]; dh = y + 32
    m, y = '', 30
    for r in sec['items']:
        ls = wrap(r['text'], 15, 320, w=400)
        m += text(r['name'], 20, y, 12, P, 'mono', 700)[0] + para(ls, 20, y + 20, 15, 18, W, w=400); y += 20 + 18 * len(ls) + 12
    ls = wrap(sec['footer'], 11, 320, font='mono', w=400); m += para(ls, 20, y + 2, 11, 16, MUTED, font='mono', w=400); mh = y + 2 + 16 * len(ls) + 8
    full(sec['title'], f"{sec['title']}. " + '. '.join(f"{r['name']}: {r['text']}" for r in sec['items']) + '. ' + sec['footer'].lstrip('# '), None,
         (dh, b + sides(848, dh)), (mh, m + sides(360, mh)))
def listing(sec):
    for i, r in enumerate(sec['items']):
        n, t, link, last = r['name'], r['text'], r.get('link'), i == len(sec['items']) - 1
        e = lambda w, h: (rect(0, h - 1, w, 1, '#262626') if not last else rect(0, h - 2, w, 2, W)) + rect(0, 0, 2, h, W) + rect(w - 2, 0, 2, h, W)
        d = text(n, 24, 29, fit(n, 19, 236, track=-.02), track=-.02)[0] + text(t, 270, 29, fit(t, 16, 526, w=400), SOFT, w=400)[0]
        ls = wrap(t, 14, 312, w=400); mh = 52 + 17 * (len(ls) - 1) + 8
        m = text(n, 20, 26, 17, track=-.02)[0] + para(ls, 20, 45, 14, 17, SOFT, w=400)
        if link: d += text('→', 824, 29, 15, P, 'mono', 700, anchor='end')[0]; m += text('→', 342, 26, 13, P, 'mono', 700, anchor='end')[0]
        full('a-' + n, f'{n}: {t}', link, (46, d + e(848, 46)), (mh, m + e(360, mh)))

tiles(C['featured'], 46, 222, 118)
SPLIT = len(md)   # the secret line goes here: it has to be real text so it can be copied
for i, sec in enumerate(C['section']):
    if sec['kind'] != 'wins': head(sec['title'], sec.get('note', ''), top=i == 0, mnote=sec.get('note_phone'))
    if sec['kind'] == 'tiles': tiles(sec['items'], 32, 154, 118)
    else: {'wins': wins, 'table': table, 'list': listing}[sec['kind']](sec)

# uptime: six digits as <use href="#dN">, so .github/scripts/uptime.py only has to swap the numbers
STATUS = C['status']
def uptime(w, h, x0, big, sx, sy, vert):
    defs = ''.join(f'<g id="d{n}">{text(str(n), 0, 0, big, K, "mono", 700)[0]}</g>' for n in range(10))
    dw = width('0', big, font='mono', w=700); y = 48 + big * .72; x = x0
    b = f'<defs>{defs}</defs>' + rect(0, 0, w, h, P) + text('uptime', x0, 34, 13, K, 'mono', 700)[0]
    for unit in ('years', 'months', 'days'):
        for _ in range(2): b += f'<use href="#d0" x="{x:.2f}" y="{y:.2f}"/>'; x += dw * .95
        b += text(unit, x + 5, y, big * .28, K, 'mono', 700)[0]; x += width(unit, big * .28, font='mono', w=700) + big * .42
    # a status too long for one line drops to a smaller size and wraps
    fits = width(STATUS, 24) <= w - sx - 20
    status = text(STATUS, sx, sy + 38, 24, K)[0] if fits else para(wrap(STATUS, 18, w - sx - 20), sx, sy + 32, 18, 21, K)
    if vert: b += rect(sx - 24, 0, 2, h, W)
    else: b += rect(0, sy - 30, w, 2, W)
    b += text('tail -f status.log', sx, sy, 13, K, 'mono', 700)[0] + status
    return h, b + sides(w, h)
full('uptime', f'uptime. status: {STATUS}', None, uptime(848, 124, 24, 58, 548, 34, True), uptime(360, 190, 20, 44, 20, 128, False))

def img(f, w, alt, link):
    pic = f'<picture><source media="(max-width: 700px)" srcset="poster/{f}-m.svg"><img src="poster/{f}.svg" width="{w}" align="top" alt="{escape(alt)}"></picture>'
    return f'<a href="{link}">{pic}</a>' if link else pic
top = img('banner', '100%', LABEL, B['link']) + ''.join(img(*t) for t in md[:SPLIT])
OUT.mkdir(exist_ok=True)
for old in OUT.glob('*.svg'): old.unlink()
for name, svg in files.items(): (OUT / f'{name}.svg').write_text(svg)
(ROOT / 'README.md').write_text(f'<p>{top}</p>\n\n{C["secret"]}\n\n<p>{"".join(img(*t) for t in md[SPLIT:])}</p>\n')
# the uptime digits start at 00: fill in today's, like the nightly action does
subprocess.run([sys.executable, ROOT / '.github/scripts/uptime.py'], cwd=ROOT, check=True)
