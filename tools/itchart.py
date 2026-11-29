#!/usr/bin/env python3
"""The itch.io page's pictures for release 1.0.0, made from the release's own pictures (docs/media).

Every picture is an HTML page that headless Google Chrome turns into a PNG, as tools/rommap.py does:
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu
    --hide-scrollbars --user-data-dir=<new empty folder> --window-size=W,H --screenshot=OUT.png OUT.html
A new empty profile folder for every render (never your own profile), local files only, and each Chrome
waited for (90 s at most) and gone before the next one starts.

The pictures are the port's own: the five screenshots of docs/media (512 x 424, every MSX pixel 2 x 2),
taken back to the MSX's 256 x 212 and scaled by whole numbers only; the title screen's logo is shown as
it is, on black. The captions use C-BIOS's MSX font (read from a C-BIOS main ROM: CGTABL at 0004h),
6 pixels a character as in the MSX's text mode.

    ~/.venvs/msxports/bin/python tools/itchart.py --cbios ROM --out build/itch [--work DIR]

It writes into --out (docs/ITCHIO.md says where each one goes on itch.io):
    cover_a.png, cover_b.png       630 x 500    the cover, two variants
    banner_a.png                   960 x 280    the theme's banner, two variants
    banner_b.png                   960 x 264
    background.png                 1920 x 640   the theme's background image (no repeat, centred)
    screenshot_01_title.png ...    768 x 636    the gallery: docs/media's five at 3x, square pixels
    theme_preview.png              1920 x 1200  the page in the theme, roughly (stand-in fonts)
    contact_sheet.png              1340 x 2190  all of them on one sheet
"""
import argparse
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / 'docs' / 'media'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
SHOTS = ['01_title', '02_round1_ed209', '03_round4_magnets', '04_round8_robots', '05_round9_last_fight']
PROFILE = 'chrome-profile-'

# The theme's colours: the port's own, as docs/media shows them (MSX palette values).
NAVY = '#002448'     # the ROBOCOP logo's dark-blue shading: the page around the column, the night
BLACK = '#000000'    # the MSX screen: the column
GREY = '#dadada'     # the title screen's text: the page's text
BLUE = '#0091ff'     # the HUD's POWER bar: the links
MAGENTA = '#ff006d'  # the HUD's ENEMY bar
RED = '#da0000'      # ED-209's laser on round 1: the buttons, the accents
WHITE = '#ffffff'
LIGHT = '#b6b6b6'

# The night: round 1's street in the logo's blues, dark to light; its yellow lights stay lit.
NIGHT = np.array([(0x00, 0x00, 0x00), (0x00, 0x00, 0x24), (0x00, 0x24, 0x48), (0x00, 0x24, 0x6d),
                  (0x24, 0x48, 0x6d), (0x24, 0x48, 0x91), (0x48, 0x6d, 0xb6)], np.uint8)


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def msx(name):
    """A docs/media screenshot back at the MSX's 256 x 212 (each MSX pixel is 2 x 2 there)."""
    a = np.asarray(Image.open(MEDIA / f'{name}.png').convert('RGB'))
    m = a[::2, ::2]
    if a.shape != (424, 512, 3) or any((a[dy::2, dx::2] != m).any() for dy in (0, 1) for dx in (0, 1)):
        sys.exit(f'{name}: not a 512 x 424 picture of 2 x 2 MSX pixels')
    return m


def night(a):
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255
    out = NIGHT[np.clip((lum * 0.9 * len(NIGHT)).astype(int), 0, len(NIGHT) - 1)]
    lit = (a[..., 0] >= 0xb6) & (a[..., 1] >= 0x91) & (a[..., 2] <= 0x48)
    out[lit] = a[lit]
    return out


class Art:
    """The pieces the pages lay out, each a PNG at its final size (whole-number scales only)."""

    def __init__(self, work, rom):
        self.dir = work / 'src'
        self.dir.mkdir(parents=True, exist_ok=True)
        self.size = {}
        data = Path(rom).read_bytes()
        base = data[4] | data[5] << 8  # CGTABL: the MSX font's address in the main ROM
        self.font = data[base:base + 2048]
        if len(self.font) != 2048:
            sys.exit(f'{rom}: no MSX font at {base:04X}h')

    def _save(self, name, img, scale):
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        img.save(self.dir / f'{name}.png')
        self.size[name] = img.size

    def pic(self, name, a, scale):
        self._save(name, Image.fromarray(np.ascontiguousarray(a, np.uint8), 'RGB'), scale)

    def text(self, name, parts, scale):
        """parts: [(text, colour), ...] on one line, 6 pixels a character, with a black shadow."""
        n = sum(len(t) for t, _ in parts)
        a = np.zeros((9, 6 * n + 1, 4), np.uint8)
        for d, shadow in ((1, True), (0, False)):
            x = 0
            for text, colour in parts:
                ink = (0, 0, 0, 255) if shadow else (*rgb(colour), 255)
                for ch in text:
                    for y in range(8):
                        bits = self.font[8 * ord(ch) + y]
                        for i in range(6):
                            if bits & (0x80 >> i):
                                a[y + d, x + i + d] = ink
                    x += 6
        self._save(name, Image.fromarray(a, 'RGBA'), scale)

    def w(self, name):
        return self.size[name][0]


CSS = ('html,body{margin:0;padding:0;overflow:hidden;background:#000}'
       '.p{position:relative;overflow:hidden}.a{position:absolute}'
       'img{display:block;image-rendering:pixelated}')


def page(w, h, body, bg=BLACK, css=''):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{css}</style></head><body>'
            f'<div class="p" style="width:{w}px;height:{h}px;background:{bg}">{body}</div></body></html>')


def img(src, x, y, extra=''):
    if '/' not in src:
        src = f'src/{src}.png'
    return f'<img class="a" src="{src}" style="left:{x}px;top:{y}px;{extra}">'


def box(x, y, w, h, bg, extra=''):
    return f'<div class="a" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{bg};{extra}"></div>'


def scan(x, y, w, h, period, alpha):
    """Scanlines: the last row of every MSX line darker (period = the picture's scale)."""
    return box(x, y, w, h, f'repeating-linear-gradient(to bottom,rgba(0,0,0,0) 0 {period - 1}px,'
                           f'rgba(0,0,0,{alpha}) {period - 1}px {period}px)')


def fade(x, y, w, h, towards, steps, colour=BLACK):
    """Solid colour at the start, clear at the end, in hard steps (towards: bottom, top, left, right)."""
    r, g, b = rgb(colour)
    size = h if towards in ('bottom', 'top') else w
    stops = ','.join(f'rgba({r},{g},{b},{1 - k / steps:.3f}) {k * size // steps}px {(k + 1) * size // steps}px'
                     for k in range(steps))
    return box(x, y, w, h, f'linear-gradient(to {towards},{stops})')


def stray(pattern):
    """Stops any process whose command line holds this pattern; returns how many there were."""
    r = subprocess.run(['pgrep', '-f', str(pattern)], capture_output=True, text=True, timeout=10)
    pids = [int(p) for p in r.stdout.split()]
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    return len(pids)


def render(work, name, w, h, html):
    src = work / f'{name}.html'
    src.write_text(html, encoding='utf-8')
    png = work / 'out' / f'{name}.png'
    png.parent.mkdir(exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix=PROFILE, dir=work))
    cmd = [CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={profile}',
           '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync',
           '--disable-background-networking', '--disable-component-update', '--force-color-profile=srgb',
           '--force-device-scale-factor=1', f'--window-size={w},{h}', f'--screenshot={png}', src.as_uri()]
    try:
        subprocess.run(cmd, check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        left = stray(profile)
        shutil.rmtree(profile, ignore_errors=True)
    if left:
        print(f'{name}: {left} Chrome process(es) still running after the render, stopped')
    size = Image.open(png).size
    if size != (w, h):
        sys.exit(f'{name}: Chrome made {size}, not {(w, h)}')
    return png


def main():
    ap = argparse.ArgumentParser(description="The itch.io page's pictures, from docs/media.")
    ap.add_argument('--cbios', required=True, help='a C-BIOS main ROM (cbios_main_msx2+.rom): its MSX font')
    ap.add_argument('--out', required=True, type=Path, help='where the PNGs go (build/itch)')
    ap.add_argument('--work', type=Path, help='the work folder (default: a new temporary one)')
    args = ap.parse_args()
    work = (args.work or Path(tempfile.mkdtemp(prefix='itchart-'))).resolve()
    work.mkdir(parents=True, exist_ok=True)
    art = Art(work, args.cbios)
    title, r1 = msx(SHOTS[0]), msx(SHOTS[1])

    def mid(name, width):
        return (width - art.w(name)) // 2

    # The pieces.
    art.pic('logo', title[36:103, 16:247], 2)      # ROBOCOP and its T.M., as the title screen shows them
    art.pic('tagline', title[9:23, 64:183], 2)     # THE FUTURE OF / LAW ENFORCEMENT
    art.pic('credit', title[187:201, 28:227], 2)   # MSX PORT OF THE ARCADE BY / RODRIGO G.M. GARCIA
    art.pic('hud', r1[203:211], 2)                 # POWER, TIME, ENEMY: the blue and magenta bars
    art.pic('duel_cover', r1[108:200, 46:256], 3)  # round 1: RoboCop against ED-209 and its lasers
    art.pic('duel_banner', r1[100:193, 96:256], 3)
    art.pic('city_cover', night(r1[0:50, 23:233]), 3)  # round 1's street at night
    art.pic('city_left', night(r1[0:80, 10:90]), 3)
    art.pic('city_right', night(r1[0:80, 168:248]), 3)
    art.pic('bg_left', night(r1[0:200, 0:160]), 3)
    art.pic('bg_right', night(r1[0:200, 96:256]), 3)
    machines = [('MSX2', WHITE), (' / ', RED), ('MSX2+', WHITE), (' / ', RED), ('TURBO R', WHITE)]
    art.text('machines2', machines, 2)
    art.text('machines3', machines, 3)
    art.text('unofficial', [('UNOFFICIAL FAN PORT OF THE 1988 ARCADE GAME', LIGHT)], 2)
    art.text('unofficial_b', [('AN UNOFFICIAL FAN PORT', LIGHT)], 2)
    for k, head in enumerate(('ROBOCOP FOR THE MSX', 'THE MACHINES', 'REQUIREMENTS')):
        art.text(f'head{k}', [(head, GREY)], 3)

    # The covers, 630 x 500: A the duel, B the title.
    W, H = 630, 500
    render(work, 'cover_a', W, H, page(W, H, (
        img('duel_cover', 0, 172) + scan(0, 172, W, 276, 3, .35) + fade(0, 172, W, 36, 'bottom', 6)
        + img('logo', mid('logo', W), 14)
        + img('machines2', mid('machines2', W), 458) + img('unofficial', mid('unofficial', W), 480))))
    render(work, 'cover_b', W, H, page(W, H, (
        img('city_cover', 0, 350) + scan(0, 350, W, 150, 3, .35) + fade(0, 350, W, 48, 'bottom', 6)
        + img('tagline', mid('tagline', W), 18) + img('logo', mid('logo', W), 58)
        + img('hud', mid('hud', W), 206) + img('machines3', mid('machines3', W), 234)
        + img('credit', mid('credit', W), 278) + img('unofficial_b', mid('unofficial_b', W), 318))))

    # The banners, 960 wide: A the logo beside the duel, B the logo between the night street's sides.
    W, H = 960, 280
    render(work, 'banner_a', W, H, page(W, H, (
        img('duel_banner', 480, 0) + scan(480, 0, 480, 279, 3, .35) + fade(480, 0, 72, 279, 'right', 8)
        + img('tagline', 240 - art.w('tagline') // 2, 20) + img('logo', 240 - art.w('logo') // 2, 58)
        + img('machines2', 240 - art.w('machines2') // 2, 206)
        + img('unofficial_b', 240 - art.w('unofficial_b') // 2, 236))))
    W, H = 960, 264
    render(work, 'banner_b', W, H, page(W, H, (
        img('city_left', 0, 0) + img('city_right', 720, 0)
        + scan(0, 0, 240, 240, 3, .35) + scan(720, 0, 240, 240, 3, .35)
        + fade(144, 0, 96, 240, 'left', 8) + fade(720, 0, 96, 240, 'right', 8)
        + fade(0, 192, 240, 48, 'top', 6) + fade(720, 192, 240, 48, 'top', 6)
        + img('logo', mid('logo', W), 20) + img('hud', mid('hud', W), 168)
        + img('machines2', mid('machines2', W), 196) + img('unofficial_b', mid('unofficial_b', W), 226))))

    # The background, 1920 x 640: the night street on both sides of itch.io's 960-pixel column.
    W, H = 1920, 640
    render(work, 'background', W, H, page(W, H, (
        img('bg_left', 0, 0) + img('bg_right', 1440, 0)
        + scan(0, 0, 480, 600, 3, .35) + scan(1440, 0, 480, 600, 3, .35)
        + fade(400, 0, 80, 600, 'left', 5, NAVY) + fade(1440, 0, 80, 600, 'right', 5, NAVY)
        + fade(0, 0, 96, 600, 'right', 6, NAVY) + fade(1824, 0, 96, 600, 'left', 6, NAVY)
        + fade(0, 456, W, 144, 'top', 8, NAVY)), bg=NAVY))

    # The gallery: docs/media's five at 3x; Chrome must give back exactly the 3x picture.
    for k, name in enumerate(SHOTS, 1):
        art.pic(f'shot{k}', msx(name), 3)
        png = render(work, f'screenshot_{name}', 768, 636, page(768, 636, img(f'shot{k}', 0, 0)))
        want = np.asarray(Image.open(art.dir / f'shot{k}.png').convert('RGB'))
        got = np.asarray(Image.open(png).convert('RGB'))
        if not np.array_equal(want, got):
            sys.exit(f'{png.name}: Chrome changed {int((want != got).any(axis=2).sum())} pixels')

    # The page in the theme, roughly: itch.io's own fonts stand in as the MSX font and Helvetica.
    W, H = 1920, 1200
    css = (f'.t{{font:16px/1.55 Helvetica,Arial,sans-serif;color:{GREY}}}.t a{{color:{BLUE}}}'
           '.t img{position:static;margin:28px 0 14px}.t ul{padding-left:22px}'
           f'.btn{{display:inline-block;background:{RED};color:#fff;font:bold 15px Helvetica,Arial,sans-serif;'
           'padding:9px 20px;border-radius:3px;margin-top:6px}')
    text = ('<div class="a t" style="left:510px;top:340px;width:580px"><img src="src/head0.png">'
            "<p><b>The whole arcade game on one 2 MiB Konami SCC MegaROM:</b> the arcade's nine rounds in its "
            'order, its ending, and BEST PLAYERS with the name entry.</p>'
            "<p>An unofficial, non-commercial fan port of Data East's 1988 arcade game ROBOCOP to the MSX2, "
            'MSX2+ and MSX turbo R, by Rodrigo G. M. Garcia. The source and the release notes are on '
            '<a href="#">GitHub</a>.</p><img src="src/head1.png"><ul>'
            '<li><b>MSX2 (V9938):</b> the baseline.</li>'
            "<li><b>MSX2+ (V9958):</b> the V9958's scroll registers.</li>"
            '<li><b>The Z80 turbo:</b> hold N at power-on to play without it.</li>'
            "<li><b>MSX turbo R:</b> the R800, about the arcade's pace on most rounds.</li></ul>"
            '<img src="src/head2.png"><p>A 2 MiB Konami SCC MegaROM device.</p>'
            '<div class="btn">Download</div></div>')
    side = ''.join(img(f'out/screenshot_{n}.png', 1130, 340 + k * 250,
                       'width:280px;height:232px;image-rendering:auto') for k, n in enumerate(SHOTS[1:4]))
    render(work, 'theme_preview', W, H, page(W, H, (
        img('out/background.png', 0, 0) + box(480, 40, 960, 1160, BLACK) + img('out/banner_a.png', 480, 40)
        + text + side), bg=NAVY, css=css))

    # The contact sheet.
    def label(x, y, s):
        return f'<div class="a l" style="left:{x}px;top:{y}px">{s}</div>'
    body = (label(30, 18, 'ROBOCOP 1.0.0 on itch.io: the pictures in build/itch (tools/itchart.py)')
            + label(30, 56, 'cover_a.png, 630 x 500: the duel') + label(680, 56, 'cover_b.png, 630 x 500: the title')
            + img('out/cover_a.png', 30, 80) + img('out/cover_b.png', 680, 80)
            + label(30, 606, 'banner_a.png, 960 x 280') + img('out/banner_a.png', 30, 630)
            + label(30, 936, 'banner_b.png, 960 x 264') + img('out/banner_b.png', 30, 960)
            + label(30, 1256, 'theme_preview.png at 1/2 (stand-ins: the MSX font for Press Start 2P, '
                              'Helvetica for Lato)')
            + img('out/theme_preview.png', 30, 1280, 'width:960px;height:600px;image-rendering:auto')
            + label(1010, 1256, 'background.png, 1920 x 640, at 1/6')
            + img('out/background.png', 1010, 1280, 'width:320px;height:107px;image-rendering:auto')
            + label(30, 1930, 'screenshot_*.png, 768 x 636 each, at 1/3: the gallery')
            + ''.join(img(f'out/screenshot_{n}.png', 30 + k * 262, 1954, 'width:256px;height:212px')
                      for k, n in enumerate(SHOTS)))
    swatches = [('Background (BG)', NAVY), ('Column (BG2)', BLACK), ('Text', GREY), ('Link', BLUE),
                ('Button', RED), ('HUD accent (pictures)', MAGENTA)]
    for k, (what, colour) in enumerate(swatches):
        y = 1420 + k * 40
        body += box(1010, y, 30, 30, colour, 'border:1px solid #777') + label(1052, y + 8, f'{what}: {colour}')
    body += label(1010, 1670, 'Fonts: Press Start 2P (headings), Lato (body)')
    render(work, 'contact_sheet', 1340, 2190, page(1340, 2190, body, bg='#1c1c1c',
                                                   css='.l{font:15px/1 Helvetica,Arial,sans-serif;color:#dadada}'))

    args.out.mkdir(parents=True, exist_ok=True)
    for png in sorted((work / 'out').glob('*.png')):
        shutil.copyfile(png, args.out / png.name)
        w, h = Image.open(png).size
        print(f'{png.name:38} {w:4} x {h:<4} {png.stat().st_size:>9,} bytes')
    print(f'Chrome processes left: {stray(f"{work}/{PROFILE}")}')


if __name__ == '__main__':
    main()
