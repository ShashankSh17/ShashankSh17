#!/usr/bin/env python3
"""A sky made of visitors.

Someone opens an issue titled "ADD MY STAR". This script reads every open issue, gives each new person one
star, redraws live/sky-N.svg and points the README at it. Standard library only. Nothing from an issue is
used except its number, its exact title and its author.

  python engine/stars.py            settle real issues (needs the gh CLI and GH_TOKEN)
  python engine/stars.py --render   redraw from state.json
"""
import hashlib, json, math, pathlib, random, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE, LIVE, README = ROOT / 'engine/state.json', ROOT / 'live', ROOT / 'README.md'
GLYPHS = json.loads((ROOT / 'engine/glyphs.json').read_text(encoding='utf8'))
TITLE = re.compile(r'ADD MY STAR', re.I)
NAME = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})')
W, H, TINTS = 900, 720, ['#ffd29a', '#a4e4ff', '#d3c2ff', '#ffffff', '#ffb0a0']


def add(s, user, title):
    if not TITLE.fullmatch(title.strip()) or not NAME.fullmatch(user):
        return None
    if user.lower() in (u.lower() for u in s['stars']):
        return 'Your star is already in the sky.'
    s['stars'].append(user)
    return f'You are star number **{len(s["stars"])}**. Look for yourself on [my profile](https://github.com/ShashankSh17) in a minute or so.'


def place(user, taken):
    """The name decides the spot, so nobody can choose or move it."""
    best = None
    for k in range(60):
        h = int(hashlib.sha256(f'{user.lower()}/{k}'.encode()).hexdigest(), 16); x, y = 60 + h % 781, 215 + (h >> 24) % 440
        gap = min((math.hypot(x - a, y - b) for a, b in taken), default=999)
        if best is None or gap > best[0]: best = (gap, x, y)
        if gap > 66: break
    return best[1], best[2]


def width(t, size, font): return sum(GLYPHS[font].get(c, GLYPHS[font][' '])[0] for c in t) * size / 1000


def text(t, x, y, size, font, fill, middle=False):
    x -= width(t, size, font) / 2 if middle else 0; k = size / 1000; out = []; cx = 0
    for c in t:
        adv, d = GLYPHS[font].get(c, GLYPHS[font][' '])
        if d: out.append(f'<path transform="translate({cx} 0)" d="{d}"/>')
        cx += adv
    return f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.5f})">{"".join(out)}</g>'


def anim(attr, vals, dur, begin=0): return f'<animate attributeName="{attr}" values="{";".join(f"{v:g}" for v in vals)}" dur="{dur}s" begin="{begin:g}s" repeatCount="indefinite"/>'


def draw(s):
    r = random.Random(7); n = len(s['stars']); b = [f'<rect width="{W}" height="{H}"/>', f'<ellipse cx="520" cy="430" rx="560" ry="210" fill="url(#neb)" transform="rotate(-16 520 430)"/>']
    for i in range(260):
        o = r.uniform(.15, .7); b.append(f'<circle cx="{r.uniform(4, W - 4):.0f}" cy="{r.uniform(4, H - 4):.0f}" r="{r.choice([.7, .9, 1.2, 1.6])}" fill="{r.choice(TINTS)}" opacity="{o:.2f}">{anim("opacity", [o, .06, o], round(r.uniform(3, 9), 1), -i % 7) if i % 6 == 0 else ""}</circle>')
    b.append(text('A sky made of visitors', 48, 112, 58, 'm3', '#fff'))
    pts = []
    for u in s['stars']: pts.append(place(u, pts))
    for i, (x, y) in enumerate(pts[1:], 1):
        a, c = min(pts[:i], key=lambda q: math.hypot(q[0] - x, q[1] - y)); b.append(f'<path d="M{a} {c}L{x} {y}" stroke="#fff" stroke-opacity=".32" stroke-width="1.4"/>')
    boxes = []
    for i in range(n - 1, -1, -1):
        x, y = pts[i]; new = i == n - 1; t = i % 5; k = 6.5 if new else 3.6 + i % 3 * .7; u = '@' + s['stars'][i]
        b.append(f'<circle cx="{x}" cy="{y}" r="{k * 6}" fill="url(#g{t})">{anim("r", [k * 4, k * 7, k * 4], round(2.6 + i % 5 * .5, 1), -(i % 7) * .4)}</circle><path d="M{x - k * 5} {y}H{x + k * 5}M{x} {y - k * 5}V{y + k * 5}" stroke="{TINTS[t]}" stroke-width="1" stroke-opacity=".5"/><circle cx="{x}" cy="{y}" r="{k * .6:.1f}" fill="#fff"/>')
        z = 26 if new else 20; w = width(u, z, 'm5'); lx = min(max(x, w / 2 + 14), W - 14 - w / 2); box = (lx - w / 2, y + 14, lx + w / 2, y + 42)
        if all(box[2] < q[0] or box[0] > q[2] or box[3] < q[1] or box[1] > q[3] for q in boxes): boxes.append(box); b.append(text(u, lx, y + 38, z, 'm5', '#fff' if new else TINTS[t], True))
    if not n: b.append(f'<circle cx="450" cy="420" r="70" fill="url(#g0)">{anim("r", [46, 100, 46], 3.2)}</circle><circle cx="450" cy="420" r="30" fill="none" stroke="#ffd29a" stroke-width="2" stroke-dasharray="5 9">{anim("stroke-dashoffset", [0, -28], 2)}</circle>' + text('The first star is yours', 450, 510, 30, 'm5', '#fff', True))
    defs = ''.join(f'<radialGradient id="g{i}"><stop stop-color="{c}" stop-opacity=".9"/><stop offset=".3" stop-color="{c}" stop-opacity=".22"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c in enumerate(TINTS)) + '<radialGradient id="neb"><stop stop-color="#5a3fb8" stop-opacity=".34"/><stop offset=".5" stop-color="#1f3f8f" stop-opacity=".16"/><stop offset="1" stop-opacity="0"/></radialGradient>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>A sky made of visitors. {n} so far.</title><defs>{defs}</defs>{"".join(b)}</svg>'


def publish(s):
    """Each drawing gets a new file name, because GitHub caches images by address."""
    LIVE.mkdir(exist_ok=True); name = f'sky-{s["version"]}.svg'; (LIVE / name).write_text(draw(s), encoding='utf8')
    for f in sorted(LIVE.glob('sky-*.svg'), key=lambda f: int(re.search(r'\d+', f.name)[0]))[:-4]: f.unlink()
    if README.exists(): README.write_text(re.sub(r'live/sky-\d+\.svg', 'live/' + name, README.read_text(encoding='utf8')), encoding='utf8')
    STATE.write_text(json.dumps(s, indent=1), encoding='utf8')


def sh(*a): return subprocess.run(a, check=True, capture_output=True, text=True, cwd=ROOT).stdout


def main():
    s = json.loads(STATE.read_text(encoding='utf8')) if STATE.exists() else dict(version=1, stars=[])
    if '--render' in sys.argv: return publish(s)
    issues = sorted(json.loads(sh('gh', 'issue', 'list', '--state', 'open', '--limit', '200', '--json', 'number,title,author')), key=lambda i: i['number'])
    replies = [(i['number'], r) for i in issues if (r := add(s, i['author']['login'], i['title']))]
    if not replies: return print('No new stars.')
    s['version'] += 1; publish(s); sh('git', 'add', '-A', 'live', 'engine/state.json', 'README.md')
    sh('git', '-c', 'user.name=Star keeper', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com', 'commit', '-m', f'{len(s["stars"])} stars')
    sh('git', 'pull', '--rebase'); sh('git', 'push')
    for number, reply in replies: sh('gh', 'issue', 'close', str(number), '--comment', reply)


if __name__ == '__main__':
    main()
