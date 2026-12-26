"""Turns the raw renders into what the app ships.  python finish.py <renders> <art folder>"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
def sky(size, horizon):
    stops = [(0, (52, 32, 150)), (.38, (122, 74, 196)), (.74, (240, 128, 150)), (1, (255, 190, 130))]
    w, h = size; im = Image.new('RGB', (1, h))
    for y in range(h):
        t = min(1, y / (h * horizon))
        for (a, c), (b, d) in zip(stops, stops[1:]):
            if a <= t <= b: k = (t - a) / (b - a); im.putpixel((0, y), tuple(round(p + (q - p) * k) for p, q in zip(c, d))); break
    return im.resize(size)
for n, hz in (('hero', .56), ('hero-wide', .6)):
    a = Image.open(f'{src}/{n}.png').convert('RGBA'); b = sky(a.size, hz); b.paste(a, (0, 0), a)
    b.save(f'{out}/{n}.webp', quality=84, method=6)
Image.open(f'{src}/map.png').convert('RGB').save(f'{out}/map.webp', quality=82, method=6)
Image.open(f'{src}/skyline.png').save(f'{out}/skyline.webp', quality=86, method=6)
for n in 'centrum canals jordaan museums parks depijp noord'.split():
    a = Image.open(f'{src}/{n}.png'); x0, y0, x1, y1 = a.getbbox(); s = max(x1 - x0, y1 - y0)
    c = Image.new('RGBA', (s, s)); c.paste(a.crop((x0, y0, x1, y1)), ((s - x1 + x0) // 2, s - y1 + y0))   # all stand on one line
    c.resize((400, 400), Image.LANCZOS).save(f'{out}/{n}.webp', quality=86, method=6)
