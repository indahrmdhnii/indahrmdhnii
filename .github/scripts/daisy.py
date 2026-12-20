"""Loves me, loves me not: a tiny community game for this profile README.

Anyone can open an issue titled `daisy|pluck`. A GitHub Action runs this script,
which plucks one petal, redraws assets/daisy.svg and rewrites the DAISY section
of README.md. The last petal of a round decides: loves me, or loves me not.

Usage: python daisy.py pluck <github-login>
       python daisy.py render
"""
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
STATE = os.path.join(ROOT, 'game', 'daisy.json')
SVG = os.path.join(ROOT, 'assets', 'daisy.svg')
README = os.path.join(ROOT, 'README.md')
REPO = 'indahrmdhnii/indahrmdhnii'


def round_size(n):
    # 5 to 9 petals, changing each round so the outcome is a little surprise
    return 5 + (n * 3) % 5


def fresh():
    return {'round': 1, 'petals': round_size(1), 'left': round_size(1), 'plucks': [], 'players': {},
            'history': [], 'total': 0}


def load():
    try:
        with open(STATE) as f:
            return json.load(f)
    except FileNotFoundError:
        return fresh()


def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, 'w') as f:
        json.dump(st, f, indent=1)
        f.write('\n')


def pluck(st, user):
    user = re.sub(r'[^A-Za-z0-9-]', '', user)[:39] or 'someone'
    idx = st['petals'] - st['left']  # 0-based petal being plucked
    word = 'loves me' if idx % 2 == 0 else 'loves me not'
    st['left'] -= 1
    st['total'] += 1
    st['players'][user] = st['players'].get(user, 0) + 1
    now = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    st['plucks'].insert(0, {'user': user, 'word': word, 'round': st['round'], 'date': now})
    del st['plucks'][12:]
    ended = None
    if st['left'] <= 0:
        ended = {'round': st['round'], 'result': word, 'by': user, 'date': now}
        st['history'].insert(0, ended)
        del st['history'][10:]
        st['round'] += 1
        st['petals'] = st['left'] = round_size(st['round'])
    return word, ended


# ------------------------------------------------------------------ drawing
def petal_path(cx, cy, ang, length, width):
    a = math.radians(ang)
    tip = (cx + math.cos(a) * length, cy + math.sin(a) * length)
    base = (cx + math.cos(a) * 18, cy + math.sin(a) * 18)
    n = (-math.sin(a) * width, math.cos(a) * width)
    mid = (cx + math.cos(a) * length * .6, cy + math.sin(a) * length * .6)
    return (f'M{base[0]:.1f},{base[1]:.1f} '
            f'Q{mid[0]+n[0]:.1f},{mid[1]+n[1]:.1f} {tip[0]:.1f},{tip[1]:.1f} '
            f'Q{mid[0]-n[0]:.1f},{mid[1]-n[1]:.1f} {base[0]:.1f},{base[1]:.1f}Z')


def render(st):
    W, H = 1200, 330
    cx, cy = 230, 165
    total, left = st['petals'], st['left']
    # 3D clay daisy, same look as the daisy icon on indahworks.site
    live, ghost = '', ''
    for i in range(total):
        ang = i * 360 / total
        el = f'<ellipse cx="{cx}" cy="{cy-62}" rx="21" ry="48" transform="rotate({ang:.1f} {cx} {cy})"'
        if i < total - left:  # already plucked: ghost outline
            ghost += el + ' fill="none" stroke="#EABEC3" stroke-width="2.2" stroke-dasharray="5 6"/>'
        else:
            live += el + ' fill="#FFFFFF"/>'
    stem = (f'<path d="M{cx} {cy+30} C{cx-4} {cy+80} {cx-10} {cy+115} {cx-22} {H-6}" fill="none" stroke="#7DBE73" stroke-width="11" stroke-linecap="round"/>'
            f'<path d="M{cx-12} {cy+118} C{cx-52} {cy+92} {cx-86} {cy+104} {cx-98} {cy+128} C{cx-62} {cy+142} {cx-30} {cy+136} {cx-12} {cy+118} Z" fill="#8CCB7E"/>')
    art = f'{stem}<g class="sway">{live}<circle cx="{cx}" cy="{cy}" r="36" fill="#F6C453"/><circle cx="{cx-8}" cy="{cy-8}" r="21" fill="#FFD976"/></g>'
    petals = (f'{ghost}<g stroke-linejoin="round" stroke-linecap="round">'
              f'<g stroke="#F3D9DF" stroke-width="10" filter="url(#lift)">{art}</g>'
              f'<g filter="url(#clay)">{art}</g></g>')
    nxt = 'loves me' if (total - left) % 2 == 0 else 'loves me not'
    last = st['plucks'][0] if st['plucks'] else None
    last_line = (f'Last pluck: @{last["user"]} → “{last["word"]}”' if last else 'No petals plucked yet. Be the first!')
    hist = st['history'][0] if st['history'] else None
    hist_line = (f'Round {hist["round"]} ended on “{hist["result"]}” (last petal by @{hist["by"]})' if hist else 'Every round has 5 to 9 petals. The last one decides.')
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Daisy with {left} of {total} petals left">
<style>
.t{{font-family:'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif}} .m{{font-family:'Courier New',Consolas,monospace;font-weight:700}}
.sway{{transform-origin:{cx}px {cy}px;animation:sw 4s ease-in-out infinite}} @keyframes sw{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(2.5deg)}}}}
.beat{{transform-origin:center;transform-box:fill-box;animation:bt 1.6s ease-in-out infinite}} @keyframes bt{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.12)}}}}
</style>
<defs><filter id="clay" x="-25%" y="-25%" width="150%" height="150%" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="2.6" result="bump"/>
<feSpecularLighting in="bump" surfaceScale="5" specularConstant="0.9" specularExponent="38" lighting-color="#ffffff" result="spec"><feDistantLight azimuth="225" elevation="48"/></feSpecularLighting>
<feComposite in="spec" in2="SourceAlpha" operator="in" result="specIn"/>
<feOffset in="SourceAlpha" dx="-2.2" dy="-2.8" result="up"/>
<feComposite in="SourceAlpha" in2="up" operator="out" result="rim"/>
<feGaussianBlur in="rim" stdDeviation="1.6" result="rimBlur"/>
<feFlood flood-color="#3A1F2A" flood-opacity="0.38"/>
<feComposite in2="rimBlur" operator="in" result="shade0"/>
<feComposite in="shade0" in2="SourceAlpha" operator="in" result="shade"/>
<feComposite in="SourceGraphic" in2="specIn" operator="arithmetic" k1="0" k2="1" k3="0.75" k4="0" result="lit"/>
<feMerge><feMergeNode in="lit"/><feMergeNode in="shade"/></feMerge></filter>
<filter id="lift" x="-25%" y="-25%" width="150%" height="160%" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="3" result="b"/><feOffset in="b" dy="4" result="o"/>
<feFlood flood-color="#8B5A65" flood-opacity="0.35"/><feComposite in2="o" operator="in" result="drop"/>
<feSpecularLighting in="b" surfaceScale="3" specularConstant="0.5" specularExponent="12" lighting-color="#ffffff" result="s"><feDistantLight azimuth="225" elevation="55"/></feSpecularLighting>
<feComposite in="s" in2="SourceAlpha" operator="in" result="sIn"/>
<feComposite in="SourceGraphic" in2="sIn" operator="arithmetic" k2="1" k3="0.4" result="lit"/>
<feMerge><feMergeNode in="drop"/><feMergeNode in="lit"/></feMerge></filter></defs>
<rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="26" fill="#FFF5F7" stroke="#EABEC3" stroke-width="3"/>
{petals}
<g transform="translate(420 62)">
  <text class="m" font-size="15" fill="#C2607A" letter-spacing="2">ROUND {st["round"]} · {left} / {total} PETALS LEFT</text>
  <text y="62" class="t" font-size="40" font-weight="800" fill="#4E3945">Next petal says:</text>
  <text y="112" class="t" font-size="40" font-weight="800" fill="#C2607A">“{nxt}” <tspan class="beat" fill="#C2607A">{"♥" if nxt == "loves me" else "♡"}</tspan></text>
  <text y="160" class="t" font-size="18" fill="#8B5A65">{esc(last_line)}</text>
  <text y="190" class="t" font-size="16" fill="#8B5A65" font-style="italic">{esc(hist_line)}</text>
  <text y="236" class="m" font-size="13" fill="#C2607A">{st["total"]} PETALS PLUCKED BY {len(st["players"])} PLAYER{"S" if len(st["players"]) != 1 else ""} SO FAR</text>
</g>
</svg>
'''
    with open(SVG, 'w') as f:
        f.write(svg)


def readme_section(st):
    link = (f'https://github.com/{REPO}/issues/new?title=daisy%7Cpluck'
            '&body=Just+press+%22Create%22+and+a+petal+will+be+plucked+in+about+a+minute+%F0%9F%8C%BC')
    rows = '\n'.join(f'| @{p["user"]} | {p["word"]} | {p["round"]} |' for p in st['plucks'][:5]) or '| be the first! | | |'
    top = sorted(st['players'].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    medals = ['🥇', '🥈', '🥉']
    top_line = ' · '.join(f'{medals[i]} @{u} ({n})' for i, (u, n) in enumerate(top)) or 'nobody yet, the crown is waiting'
    return f'''<!-- DAISY:START -->
<p align="center"><img src="assets/daisy.svg" width="100%" alt="Daisy game: round {st["round"]}, {st["left"]} of {st["petals"]} petals left"></p>

<p align="center"><a href="{link}"><b>🌼 Pluck a petal</b></a> &nbsp;·&nbsp; it opens an issue, just press <i>Create</i> and the daisy updates in about a minute</p>

| Recent plucks | Petal said | Round |
|:--|:--|:--:|
{rows}

**Top pluckers:** {top_line}
<!-- DAISY:END -->'''


def write_readme(st):
    with open(README) as f:
        text = f.read()
    new = re.sub(r'<!-- DAISY:START -->.*?<!-- DAISY:END -->', lambda _: readme_section(st), text, flags=re.S)
    with open(README, 'w') as f:
        f.write(new)


if __name__ == '__main__':
    st = load()
    if len(sys.argv) > 2 and sys.argv[1] == 'pluck':
        word, ended = pluck(st, sys.argv[2])
        msg = f'You plucked a petal and it said: **{word}** 🌼'
        if ended:
            msg += f'\n\nThat was the last petal of round {ended["round"]}! The daisy says **{ended["result"]}** {"💖" if ended["result"] == "loves me" else "🥀"} A new daisy has bloomed.'
        out = os.environ.get('GITHUB_OUTPUT')
        if out:
            with open(out, 'a') as f:
                f.write('message<<EOF\n' + msg + '\nEOF\n')
        print(msg)
    save(st)
    render(st)
    write_readme(st)
