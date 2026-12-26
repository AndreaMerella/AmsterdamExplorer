"""Renders the app's illustrations.  python scenes.py <scene|all> <outdir> [percent] [samples]"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

ROW = [('neck','#8E3B2B'),('step','#B5533A'),('bell','#5B3A2E'),('cornice','#C98B4B'),('spout','#7A2E2A'),('neck','#46514F'),('step','#A8452F'),('bell','#D7A566'),('cornice','#6B2F2B'),('neck','#B9693F'),('spout','#4E3630'),('bell','#96402E')]
DOORS = ['#1F4A3C', '#7A1F2B', '#1E3F66', '#2A2A33']

def row(g, x0, n, seed=1, y=0, hs=(5.2, 6.8), start=0, **k):
    r = random.Random(seed); x = x0
    for i in range(n):
        kind, col = ROW[(i + start) % len(ROW)]; w = r.uniform(2.1, 2.75)
        house(g, x + w / 2, w, r.uniform(*hs), kind, col, r, door=r.choice(DOORS), y=y, cols=2 if w < 2.3 else 3, **k); x += w + .02
    return x

def hero():
    """Looking along the canal, as you would from a boat: houses, a lit bridge, the Westertoren."""
    g = Group(); r = random.Random(4)
    row(g, -12, 16, 7, start=10)
    st = mat('#8D7F86', .9, bump=.7, scale=5, var=.2); cap = mat('#CDBFB2', .8); wall = mat('#6B3A30', .9, brick=True)
    g.box((10, -1.5, -.55), (60, 3, 1.1), st, .02); g.box((10, -3.02, -.02), (60, .3, .16), cap, .03); g.box((10, -2.98, -.9), (60, .2, 1.8), wall, 0)
    f = Group((14, -23.5, 0), math.pi); f.e.parent = g.e; row(f, -10, 10, 21, start=3)      # the far bank, beyond the bridge
    g.box((30, -18.6, -.55), (46, 9, 1.1), st, .02)
    water(160, -1.15, (0, -40))
    for x, h in ((-3.2, 4.0), (1.9, 4.6), (6.6, 4.3), (14.5, 4.4), (18.5, 4.6)): tree(g, x, -2.1, h, r, r.choice(('#6BA23A', '#83AE3C', '#93A935')))
    for x in (-.8, 4.4, 12.6): lamp(g, x, -2.6)
    for x in (-3.9, -2.4, -1.6, .2, 1.0, 2.8, 3.6, 5.4): bollard(g, x, -2.75)
    bike(g, -1.9, -2.3, .1, '#D93A3A'); bike(g, .6, -2.3, 3.0, '#2F8FC4'); bike(g, 3.3, -2.35, .15, '#F0B030')
    bridge(g, 13, 2.6, .75, (10.4, -8.9, -.75), math.pi / 2, foot=-.8)
    westertoren(g, 44, 10, 1.45)
    e = Group((47, 6, 0), -math.pi / 2); e.e.parent = g.e; row(e, -4, 17, 31, start=5)   # closes the view at the far end
    b = boat(g, 1.2, -6.9, .5, 1.25, '#C23B4B', -1.32); point(b, (0, 0, 1.2), 8, '#FFC070')
    boat(g, 3.6, -4.2, .05, .95, '#23607A', -1.3)
    for x, y, z, k in ((60, 9, 24, 3.6), (62, 27, 34, 4), (75, 46, 27, 4)):
        c = Group((x, y, z), -math.pi / 2 + .3); cloud(c, 0, 0, 0, k, r)
    light(rot=(60, 0, 35), power=4.2, amb=.55, sky='#8E7BE0', rim=('#FF8FB0', 1.5, (68, 0, -70)))
    camera((-7.8, -13.4, 1.9), (5.6, -4.6, 2.0), 36); return 900, 1500, 90

def hero_wide():
    hero(); c = bpy.context.scene.camera; c.data.lens = 27; c.rotation_euler[0] += .07; c.location = (-10.5, -13.8, 2.2); c.rotation_euler[2] += .02; return 1200, 630, 80

def skyline():
    """Rooftops only: the tab bar hides the street."""
    g = Group(); r = random.Random(2)
    x = row(g, 0, 13, 11, start=0, hs=(3.9, 4.7), floors=2, lit=.7)
    light(rot=(50, 0, -30), power=3.8, amb=.7)
    h = 1600 * 4.35 / x; camera((x / 2, -40, 4.72), (x / 2, 0, 4.72), ortho=x); return 1600, round(h), 96

def base(g, r, top='#7FB04A', side='#8C5A3C', rad=2.6):
    g.lathe([(rad*.9, -.5), (rad*.98, -.4), (rad, -.12), (rad*.985, 0)], mat(side, .8, var=.2), n=64)
    g.lathe([(rad*.985, 0), (rad*.96, .05), (0.01, .05)], mat(top, .95, bump=.4, scale=12, var=.2), n=64)

def dio(p=0): 
    light(rot=(48, 0, -35), power=4, amb=.9, sky='#A99AF0', rim=('#FF9FC0', 2, (60, 0, 140)))
    camera((7, -11, 7.6), (0, 0, 1.55 + p), ortho=6.9); return 480, 480, 80

def d_centrum():      # the Royal Palace on Dam Square
    g = Group(); r = random.Random(1); base(g, r, '#B9A892', '#7E6A60'); s = mat('#E2CFAE', .7, var=.08); t = mat('#F5EAD6', .5); gr = mat('#6FA596', .5, .2)
    g.box((0, .5, 1.1), (3.7, 1.7, 2.1), s, .03); g.box((0, -.35, 1.15), (1.3, .5, 2.2), s, .03); g.box((0, .45, 2.2), (3.9, 1.9, .14), t, .03)
    g.prism([(-.72, 2.25), (.72, 2.25), (0, 2.75)], -.66, .3, t, .02); g.prism([(-1.9, 2.27), (1.9, 2.27), (1.5, 2.7), (-1.5, 2.7)], -.2, 1.2, mat('#5B6B7C', .6), .03)
    for f in (.65, 1.35, 1.9):
        for x in (-1.6, -1.2, -.85, .85, 1.2, 1.6): window(g, x, -.35, f, .17, .36 if f < 1.8 else .2, r.random() < .7, r, '#F5EAD6')
        for x in (-.4, 0, .4): window(g, x, -.6, f, .19, .36 if f < 1.8 else .2, True, r, '#F5EAD6')
    g.cyl((0, .4, 2.6), .52, .3, t); g.cyl((0, .4, 2.9), .4, .6, s)
    for a in range(8): g.cyl((.42*math.cos(a*.785), .4+.42*math.sin(a*.785), 2.9), .05, .6, t, 12)
    g.lathe([(.52, 0), (.52, .06), (.46, .25), (.3, .46), (.12, .56), (.09, .8), (.02, .95)], gr, (0, .4, 3.5)); g.ball((0, .4, 4.5), .08, mat('#F0B93A', .2, 1))
    for x, y in ((-1.5, -1.4), (1.5, -1.4)): lamp(g, x, y, .05, .55)
    bike(g, .7, -1.75, .5, '#D93A3A', .05, .62)
    return dio(.35)

def d_canals():
    g = Group(); r = random.Random(3); rad = 2.6
    g.lathe([(rad*.9, -.5), (rad*.98, -.4), (rad, -.12), (rad*.98, .02)], mat('#8C5A3C', .8, var=.2), n=64)
    g.lathe([(rad*.98, .02), (rad*.95, .03), (.01, .03)], mat('#1E8296', .07, bump=.25, scale=2.4), n=64)
    house(g, -1.0, 1.25, 2.5, 'neck', '#8E3B2B', r, depth=1, y=.95, floors=2, cols=2, detail=False); house(g, .26, 1.25, 2.1, 'step', '#C98B4B', r, depth=1, y=.95, floors=2, cols=2, detail=False, door='#1E3F66')
    g.box((-.3, 1.2, .1), (3.6, 1.3, .3), mat('#A7968E', .9), .04)
    b, _ = bridge(g, 4.3, .8, .75, (0, -.15, .02), 0, 3, foot=-.1); boat(g, -.1, -1.45, -.12, .62, '#D8455A', -.05)
    tree(g, 1.65, 1.2, 2.5, r, '#79AA3C', .1); return dio(.1)

def d_jordaan():
    g = Group(); r = random.Random(8); base(g, r, '#A8907E', '#7E5A4A')
    westertoren(g, .75, .85, .27)
    house(g, -1.05, 1.3, 2.3, 'bell', '#B5533A', r, depth=1.2, y=.1, floors=2, cols=2, detail=False, door='#1E3F66'); house(g, .2, 1.15, 1.9, 'spout', '#D7A566', r, depth=1, y=.1, floors=2, cols=2, detail=False)
    g.box((.35, -1.25, .16), (2.7, .5, .3), mat('#8A5A34', .7, var=.2), .04)
    for i in range(22): tulip(g, -.85 + (i % 11) * .24, -1.35 + (i // 11) * .2, .28, r.choice(('#F0486E', '#FFC93A', '#F27A2C', '#D8409A')), .36, 1.15)
    bike(g, 1.6, -.4, 1.0, '#2F8FC4', .05, .7); return dio(.4)

def d_museums():      # Rijksmuseum: two towers and the passage
    g = Group(); r = random.Random(5); base(g, r, '#86B34C'); b = mat('#A34A34', .8, brick=True); t = mat('#EAD9B8', .6); sl = mat('#4B5670', .5, .1); au = mat('#F0B93A', .25, 1)
    g.box((0, .5, .95), (4.0, 1.2, 1.8), b, .02); g.prism([(-.15, 1.85), (1.15, 1.85), (.8, 2.5), (.2, 2.5)], -2.0, 2.0, sl, .02, axis='x')
    g.box((0, -.16, 1.86), (4.05, .14, .1), t, .02); g.box((0, -.12, 1.05), (4.02, .06, .07), t, .01)
    for x in (-.78, .78):
        g.box((x, .1, 1.35), (.62, .7, 2.6), b, .02)
        for z in (.8, 1.75, 2.65): g.box((x, .1, z), (.68, .76, .08), t, .02)
        g.lathe([(.5, 0), (.32, .5), (.1, 1.15), (.02, 1.35)], sl, (x, .1, 2.68), 4, False); g.ball((x, .1, 4.05), .06, au)
        window(g, x, -.25, 1.3, .26, .5, True, r, '#EAD9B8'); window(g, x, -.25, 2.2, .26, .5, True, r, '#EAD9B8')
    g.prism([(-.48, 1.85), (.48, 1.85), (0, 2.75)], -.2, .5, b, .02); g.tube([(-.5, -.2, 1.87), (0, -.2, 2.78), (.5, -.2, 1.87)], .045, t)
    for x in (-.32, 0, .32):
        a = [(x - .12, .05), (x + .12, .05), (x + .12, .7)] + [(x + .12 * math.cos(k), .7 + .14 * math.sin(k)) for k in (.5, 1, 1.57, 2.1, 2.6)] + [(x - .12, .7)]
        g.prism(a, -.2, -.1, mat('#FF9A2E', .3, emit=.8), 0); g.tube([(p, -.21, z) for p, z in a[2:]], .025, t)
    window(g, 0, -.15, 1.5, .5, .42, True, r, '#EAD9B8', 3)
    for x in (-1.75, -1.35, 1.35, 1.75):
        for z in (.6, 1.45): window(g, x, -.1, z, .22, .46, r.random() < .7, r, '#EAD9B8')
    g.lathe([(.95, 0), (.95, .06), (.86, .07), (.01, .07)], mat('#D9CBB3', .7), (0, -1.4, .04)); g.lathe([(.82, 0), (.82, .05), (.01, .05)], mat('#2BA0B4', .06, bump=.3, scale=3), (0, -1.4, .08))
    for x in (-1.6, 1.6): tree(g, x, -1.15, 1.3, r, '#6BA23A', .05, .16)
    return dio(.3)

def d_parks():
    g = Group(); r = random.Random(6); base(g, r, '#7DB548')
    g.lathe([(1.15, 0), (1.12, .03), (.01, .03)], mat('#2BA0B4', .06, bump=.3, scale=3), (-.75, -1.0, .04))
    for x, y, h, c in ((-1.2, .9, 3.2, '#5E9A32'), (.5, 1.2, 3.8, '#83AE3C'), (1.65, .1, 2.6, '#E0932F')): tree(g, x, y, h, r, c, .03)
    w = mat('#B0703A', .6)
    for i in range(3): g.box((.75, -.75 - i*.11, .42), (1.0, .09, .04), w, .01); g.box((.75, -.6, .56 + i*.12), (1.0, .04, .09), w, .01)
    for x in (.35, 1.15): g.box((x, -.8, .22), (.05, .36, .4), mat('#23443B', .4, .4), .01)
    p = mat('#5FD04A', .45); g.ball((.55, -.62, 1.0), .14, p, (1, 1, 1.35)); g.ball((.53, -.68, 1.2), .1, p); g.ball((.47, -.78, 1.2), .045, mat('#F0453A', .3)); g.prism([(.6, .95), (.66, .92), (.8, .5), (.74, .5)], -.6, -.56, p, .01); g.ball((.485, -.745, 1.235), .02, mat('#111111', .1)); g.ball((.57, -.765, 1.235), .02, mat('#111111', .1))
    for x, y in ((-1.3, -.9), (-.7, -1.4)):   # ducks
        k = mat('#F4EFE4', .6); g.ball((x, y, .17), .15, k, (1.35, .9, .8)); g.ball((x + .16, y - .02, .34), .09, mat('#1F7A52', .35)); g.ball((x + .26, y - .03, .33), .045, mat('#F5A623', .4), (1.4, 1, .5))
    for i in range(26):
        a = r.uniform(3.6, 6.4); q = r.uniform(1.9, 2.35); tulip(g, q*math.cos(a), q*math.sin(a), .03, r.choice(('#F0486E', '#FFC93A', '#FFFFFF')), .2, .85)
    return dio(.25)

def d_depijp():       # a stall on the Albert Cuyp market
    g = Group(); r = random.Random(9); base(g, r, '#B7A08E', '#7E5A4A'); w = mat('#A86A38', .7, var=.15)
    house(g, -.75, 1.5, 2.7, 'cornice', '#96402E', r, depth=.9, y=1.0, floors=2, cols=2, detail=False); house(g, .75, 1.5, 2.9, 'cornice', '#D7A566', r, depth=.9, y=1.0, floors=2, cols=3, detail=False)
    g.box((0, -.65, .42), (3.0, .95, .74), w, .03)
    for x in (-1.45, 1.45):
        for y in (-1.05, -.05): g.box((x, y, 1.05), (.07, .07, 2.0), w, .01)
    for i in range(10):
        x = -1.6 + i * .32; o = g.prism([(-1.45, 1.78), (-.0, 2.3), (.0, 2.36), (-1.45, 1.84)], x, x + .32, mat('#E8413F' if i % 2 else '#FFF6E6', .75), 0, axis='x')
        g.prism([(-1.47, 1.62), (-1.44, 1.62), (-1.44, 1.84), (-1.47, 1.84)], x, x + .32, mat('#E8413F' if i % 2 else '#FFF6E6', .75), .01, axis='x')
    for i in range(3):       # cheeses
        g.lathe([(.02, 0), (.2, .02), (.25, .1), (.2, .18), (.02, .2)], mat('#F5B52E' if i != 1 else '#D93A2E', .35, coat=.5), (-1.12 + .1*(i == 2), -.75 + .0*i, .8 + .2*i))
    def crate(x, c, n=14, rr=.085):
        g.box((x, -.72, .84), (.6, .62, .1), mat('#D9A766', .8), .02)
        for k in range(n): g.ball((x - .21 + (k % 4)*.14, -.94 + (k // 4)*.14, .95 + r.uniform(0, .05)), rr, mat(c, .35, coat=.4), sub=2)
    crate(-.42, '#F58A1F'); crate(.25, '#D9303E'); crate(.92, '#8CBF3A')
    g.tube([(-1.4, -1.2, 1.7)] + [(-1.4 + i*.28, -1.25, 1.62 - .1*math.sin(i/10*math.pi)) for i in range(1, 10)] + [(1.4, -1.2, 1.7)], .01, mat('#222222'))
    for i in range(1, 10): g.ball((-1.4 + i*.28, -1.25, 1.56 - .1*math.sin(i/10*math.pi)), .05, mat('#FFE0A0', .3, emit=8), sub=2)
    point(g, (0, -.8, 1.6), 12, '#FFC070'); bike(g, 1.0, -1.8, .35, '#2F8FC4', .05, .62); return dio(.1)

def d_noord():        # the free ferry over the IJ
    g = Group(); r = random.Random(7); rad = 2.6
    g.lathe([(rad*.9, -.5), (rad*.98, -.4), (rad, -.12), (rad*.98, .02)], mat('#8C5A3C', .8, var=.2), n=64); g.lathe([(rad*.98, .02), (rad*.95, .03), (.01, .03)], mat('#1E8296', .07, bump=.3, scale=2.2), n=64)
    w = mat('#F6F2EA', .35, coat=.5); bl = mat('#1F6FB8', .35, coat=.5)
    H = [(-1.95, -.42), (-1.6, -.72), (1.6, -.72), (1.95, -.42), (1.95, .42), (1.6, .72), (-1.6, .72), (-1.95, .42)]
    def slab(z0, z1, k, m):
        n = 8; v = [(x*k, y*k - .5, z0) for x, y in H] + [(x*k, y*k - .5, z1) for x, y in H]; me = bpy.data.meshes.new('f')
        me.from_pydata(v, [], [tuple(range(n))[::-1], tuple(range(n, 2*n))] + [(i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n)]); g.add(me, m, .04)
    slab(-.1, .3, 1, bl); slab(.3, .42, 1.03, w); slab(1.12, 1.22, .92, w)
    for x in (-1.45, -.75, 0, .75, 1.45):
        for y in (-1.08, .08): g.box((x, y, .77), (.08, .08, .72), w, .01)
    for s in (-1, 1): g.tube([(-1.5, -.5 + s*.66, .72), (1.5, -.5 + s*.66, .72)], .025, mat('#F0B93A', .4)); g.tube([(-1.5, -.5 + s*.66, .57), (1.5, -.5 + s*.66, .57)], .018, w)
    g.box((0, -.5, 1.5), (1.0, .8, .52), w, .06); g.box((0, -.5, 1.55), (1.04, .84, .24), mat('#22384F', .08, coat=1), .03); g.box((0, -.5, 1.8), (1.15, .95, .08), bl, .03)
    g.tube([(0, -.5, 1.84), (0, -.5, 2.5)], .025, w)
    for i, c in enumerate(('#C8202F', '#FFFFFF', '#1F4FA0')): g.box((.26, -.5, 2.42 - i*.1), (.48, .02, .1), mat(c, .7), 0)
    for x, c in ((-1.0, '#D93A3A'), (-.3, '#F0B030'), (.6, '#5FB04A')): bike(g, x, -.85, .1, c, .42, .55)
    # EYE film museum on the far bank
    e = mat('#F4F4F8', .3, coat=.3); q = Group((.35, 1.45, .0), -.12, .85); q.e.parent = g.e
    q.prism([(-2.0, .25), (1.3, .1), (1.95, 1.25), (.5, 1.75), (-.6, 1.1)], -.5, .55, e, .04); q.prism([(-1.2, .48), (1.05, .35), (1.4, .95), (-.2, .82)], -.56, -.4, mat('#FF9A2E', .2, emit=.8), .01)
    g.box((.2, 1.5, .08), (3.1, 1.3, .2), mat('#7DB548', .95, var=.2), .05); return dio(.05)

# The map: ground positions are given in the app's own 400x440 map coordinates.
def citymap():
    g = Group(); r = random.Random(12); E = math.radians(52); k = 1 / 20; K = math.sin(E)
    P = lambda x, y: ((x - 200) * k, (220 - y) * k / K)
    def ribbon(pts, w, z, m, closed=False):
        L, R = [], []
        for i, p in enumerate(pts):
            a = Vector(pts[max(i-1, 0)]); b = Vector(pts[min(i+1, len(pts)-1)]); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * w / 2
            L.append((p[0]+n.x, p[1]+n.y, z)); R.append((p[0]-n.x, p[1]-n.y, z))
        N = len(pts); me = bpy.data.meshes.new('r'); me.from_pydata(L + R, [], [(i, i+N, i+1+N, i+1) for i in range(N-1)]); g.add(me, m)
    land = mat('#6FA24A', .95, bump=.3, scale=.9, var=.16); wat = mat('#1C86A0', .08, bump=.2, scale=1.3); quay = mat('#CDB79C', .85)
    g.box((0, 0, -.5), (40, 50, 1), land, 0)
    ij = [P(x, 98 + 7 * math.sin(x / 48)) for x in range(-60, 470, 10)]; ribbon(ij, 3.5, .012, quay); ribbon(ij, 3.1, .02, wat)
    arcs = []
    for rx, ry in ((66, 58), (87, 77), (108, 96), (129, 115)):
        a0 = math.radians(25); pts = [P(215 + rx * math.cos(t), 146 + ry * math.sin(t)) for t in [a0 * -.9 + (math.pi + 1.8 * a0) * i / 60 for i in range(61)]]
        arcs.append(pts); ribbon(pts, .5, .01, quay); ribbon(pts, .32, .022, wat)
    for a in (40, 90, 138):       # the radial canals that tie the ring together
        t = math.radians(a); ln = [P(215 + (62 + 7 * i) * math.cos(t), 146 + (54 + 6.4 * i) * math.sin(t)) for i in range(11)]; ribbon(ln, .4, .009, quay); ribbon(ln, .24, .021, wat)
    am = [P(*p) for p in ((262, 178), (272, 214), (272, 250), (284, 290), (304, 330), (318, 380), (322, 460))]
    fine = []
    for i in range(len(am) - 1): fine += [tuple(am[i][q] + (am[i+1][q] - am[i][q]) * j / 6 for q in (0, 1)) for j in range(6)]
    ribbon(fine, 1.05, .011, quay); ribbon(fine, .8, .023, wat)
    nodes = [(218,146),(176,232),(106,186),(170,344),(74,302),(276,336),(200,44)]
    def clear(x, y, d=27): return all((x-a)**2 + (y-b)**2 > d*d for a, b in nodes)
    roofs = ['#C4512F', '#A83E2A', '#D97B3C', '#8A3A2B', '#5C4A52']; walls = ['#F0DFC2', '#D98C5F', '#B5533A', '#E8C07A', '#C9695A']
    def tiny(x, y, rot=0, s=1.25):
        X, Y = P(x, y); q = Group((X, Y, 0), rot, s); q.e.parent = g.e; w, d, h = .34, .36, r.uniform(.34, .62)
        q.box((0, 0, h/2), (w, d, h), mat(r.choice(walls), .8), .01); q.prism([(-w/2-.02, h), (w/2+.02, h), (0, h+.24)], -d/2-.02, d/2+.02, mat(r.choice(roofs), .7), .01)
        for wx in (-.08, .08): q.box((wx, -d/2, h*.6), (.07, .02, .11), mat('#FF9A2E', .3, emit=1.2), 0)
    def wet(x, y, m=0):
        if abs(y - 98 - 7*math.sin(x/48)) < 37 + m: return True
        if any(abs(x-a) < 12+m and abs(y-b) < 24 for a, b in ((262,178),(272,214),(272,250),(284,290),(304,330),(311,355),(318,380),(320,420))): return True
        e = [math.hypot((x-215)/rx, (y-146)/ry) for rx, ry in ((66,58),(87,77),(108,96),(129,115))]
        return any(abs(v-1)*rx < 6.5 for v, rx in zip(e, (66,87,108,129))) and y > 120
    pave = mat('#C9B08C', .95, bump=.3, scale=2, var=.12)
    def patch(cx, cy, rx, ry, z=.004):
        pts = [P(cx + rx*(1+.05*math.sin(5*t))*math.cos(t), cy + ry*(1+.05*math.sin(4*t))*math.sin(t)) for t in [i*math.pi/40 for i in range(80)]]
        me = bpy.data.meshes.new('d'); me.from_pydata([(a, b, z) for a, b in pts], [], [tuple(range(79, -1, -1))]); g.add(me, pave)
    patch(215, 176, 172, 128); patch(285, 340, 72, 62, .005); patch(182, 346, 58, 46, .006); patch(150, 20, 120, 28, .004)
    y = 8
    while y < 436:                # terraces in loose rows, broken by water and parks
        x = 4 + r.uniform(0, 6)
        while x < 398:
            d = math.hypot((x-215)/158, (y-160)/140); park = ((x-74)/70)**2 + ((y-300)/48)**2 < 1
            p = .97 if d < 1 else .8 if (math.hypot((x-285)/68, (y-340)/58) < 1 or math.hypot((x-182)/54, (y-346)/42) < 1) else .72 if y < 46 and 40 < x < 265 else .13
            if clear(x, y) and not wet(x, y) and not park:
                if r.random() < p: tiny(x, y, r.uniform(-.06, .06))
                elif r.random() < .4: X, Y = P(x, y); tree(g, X, Y, r.uniform(.7, 1.1), r, r.choice(('#5E9A32', '#83AE3C')), 0, .3)
            x += r.uniform(8.6, 10)
        y += 11.5
    for _ in range(95):           # Vondelpark
        a, q = r.uniform(0, 6.28), r.uniform(.2, 1) ** .5; x, y = 74 + 60*q*math.cos(a), 300 + 38*q*math.sin(a)
        if (x-74)**2 + (y-302)**2 > 28**2 : X, Y = P(x, y); tree(g, X, Y, r.uniform(.75, 1.2), r, r.choice(('#4F8F2E', '#6BA23A', '#83AE3C')), 0, .3)
    for x, y, a, k_, c in ((232, 100, .2, .42, '#1F6FB8'), (112, 100, .1, .34, '#D8455A'), (336, 104, -.1, .34, '#F6C445')): X, Y = P(x, y); boat(g, X, Y, a, k_, c, .03)
    light(rot=(42, 0, -40), power=3.6, amb=.75, sky='#9A8AE8', angle=3); D = 60
    camera((0, -D*math.cos(E), D*math.sin(E)), (0, 0, 0), ortho=22); return 1000, 1100, 64

S = dict(hero=hero, **{"hero-wide": hero_wide}, skyline=skyline, map=citymap, centrum=d_centrum, canals=d_canals, jordaan=d_jordaan, museums=d_museums, parks=d_parks, depijp=d_depijp, noord=d_noord)
if __name__ == '__main__':
    which, out = sys.argv[1], sys.argv[2]; pct = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    for n in (S if which == 'all' else which.split(',')):
        reset(); w, h, sm = S[n](); render(os.path.join(os.path.abspath(out), n + '.png'), w, h, int(sys.argv[4]) if len(sys.argv) > 4 else sm, pct, exposure=.75)
        print('DONE', n, flush=True)
