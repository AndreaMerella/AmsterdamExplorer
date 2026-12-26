"""A small Amsterdam model kit for Blender: houses, trees, boats, bridges.
Every illustration in the app is built from these parts, so they share one look."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True

_mats = {}
def mat(col, rough=.55, metal=0, emit=0, brick=False, coat=0, bump=0, scale=6, var=.0):
    key = (col, rough, metal, emit, brick, coat, bump, scale, var)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(col); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    if brick:
        tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); cx = n.new('ShaderNodeCombineXYZ')
        l.new(tc.outputs['Object'], sx.inputs[0]); l.new(sx.outputs[0], cx.inputs[0]); l.new(sx.outputs[2], cx.inputs[1])
        t = n.new('ShaderNodeTexBrick'); c = lin(col)
        t.inputs['Color1'].default_value = c
        t.inputs['Color2'].default_value = tuple(x * .72 for x in c[:3]) + (1,)
        t.inputs['Mortar'].default_value = tuple(x * .8 + .07 for x in c[:3]) + (1,)
        for k, v in (('Scale', 1), ('Mortar Size', .012), ('Brick Width', .26), ('Row Height', .1), ('Mortar Smooth', .4)): t.inputs[k].default_value = v
        l.new(cx.outputs[0], t.inputs['Vector']); l.new(t.outputs['Color'], b.inputs['Base Color'])
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .02
        bp.invert = True; l.new(t.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    elif bump or var:
        tc = n.new('ShaderNodeTexCoord'); t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale
        l.new(tc.outputs['Object'], t.inputs['Vector'])
        if bump:
            bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .08
            l.new(t.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
        if var:
            mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; c = lin(col)
            mx.inputs[6].default_value = tuple(x * (1 - var) for x in c[:3]) + (1,)
            mx.inputs[7].default_value = tuple(min(1, x * (1 + var)) for x in c[:3]) + (1,)
            l.new(t.outputs['Fac'], mx.inputs[0]); l.new(mx.outputs[2], b.inputs['Base Color'])
    _mats[key] = m; return m

# ── primitives ────────────────────────────────────────────────────────
class Group:
    """Collects parts under one empty, so a whole house can be moved or scaled."""
    def __init__(s, at=(0, 0, 0), rot=0, scale=1):
        s.e = bpy.data.objects.new('g', None); bpy.context.scene.collection.objects.link(s.e)
        s.e.location = at; s.e.rotation_euler[2] = rot; s.e.scale = (scale,) * 3
    def add(s, me, m, bevel=0, smooth=False, seg=2):
        o = bpy.data.objects.new('p', me); bpy.context.scene.collection.objects.link(o)
        o.parent = s.e; me.materials.append(m)
        if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if bevel:
            b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
        return o
    def box(s, c, d, m, bevel=.02):
        x, y, z = (v / 2 for v in d)
        v = [(c[0]+i*x, c[1]+j*y, c[2]+k*z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        f = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        me = bpy.data.meshes.new('b'); me.from_pydata(v, [], f); return s.add(me, m, bevel)
    def prism(s, pts, y0, y1, m, bevel=.02, axis='y'):
        """Extrude an (x,z) outline between y0 and y1 (or a (y,z) outline along x)."""
        n = len(pts); P = (lambda a, d, z: (a, d, z)) if axis == 'y' else (lambda a, d, z: (d, a, z))
        v = [P(a, y0, z) for a, z in pts] + [P(a, y1, z) for a, z in pts]
        f = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] + [(i, i+n, (i+1) % n + n, (i+1) % n) for i in range(n)]
        me = bpy.data.meshes.new('p'); me.from_pydata(v, [], f)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        return s.add(me, m, bevel)
    def tube(s, pts, r, m, cyclic=False):
        cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        sp.use_cyclic_u = cyclic; cu.materials.append(m)
        o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); o.parent = s.e; return o
    def lathe(s, prof, m, at=(0, 0, 0), n=32, smooth=True):
        """Revolve (radius, z) points around z."""
        v = [(at[0]+r*math.cos(2*math.pi*i/n + math.pi/n), at[1]+r*math.sin(2*math.pi*i/n + math.pi/n), at[2]+z) for r, z in prof for i in range(n)]
        f = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]
        f += [tuple(range(n))[::-1], tuple(range((len(prof)-1)*n, len(prof)*n))]
        me = bpy.data.meshes.new('l'); me.from_pydata(v, [], f)
        o = s.add(me, m, 0, smooth)
        if smooth: 
            e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(40)
        return o
    def cyl(s, at, r, h, m, n=32): return s.lathe([(r*.94, 0), (r, r*.06), (r, h-r*.06), (r*.94, h)], m, at, n)
    def ball(s, at, r, m, sc=(1, 1, 1), rough=0, seed=0, sub=3):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        for v in bm.verts:
            k = 1 + rough * noise.noise(v.co * 1.7 + Vector((seed, 0, 0)))
            v.co = Vector((at[i] + v.co[i] * r * sc[i] * k for i in range(3)))
        me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free(); return s.add(me, m, 0, True)

# ── buildings ─────────────────────────────────────────────────────────
WHITE, GLOW = '#F3E9D8', '#FFB347'
def gable(kind, w, h):
    """Right half of a facade top, from the eave to the centre line."""
    if kind == 'step':
        n = 4; p = [(w, h)]
        for i in range(n):
            x = w * (1 - i / n) ; p += [(x, h + .42 * (i + 1)), (w * (1 - (i + 1) / n) if i < n-1 else 0, h + .42 * (i + 1))]
        return p
    if kind == 'neck':
        return [(w, h), (w, h+.12), (w*.5, h+.2), (w*.5, h+1.35), (w*.58, h+1.42), (0, h+1.85)]
    if kind == 'bell':
        c = [(w, h), (w, h+.15)]
        for i in range(1, 11):
            t = i / 10; c.append((w * (1 - .62 * math.sin(t * math.pi / 2)), h + .15 + 1.1 * (1 - math.cos(t * math.pi / 2))))
        for i in range(1, 7):
            a = i / 6 * math.pi / 2; c.append((w * .38 * math.cos(a), h + 1.25 + .4 * math.sin(a)))
        return c
    if kind == 'spout':
        return [(w, h), (w*.2, h+1.35), (w*.2, h+1.7), (0, h+1.7)]
    return [(w, h), (w, h+.3), (0, h+.3)]          # cornice

def house(g, x, w, h, kind, col, rnd, depth=3, trim=WHITE, floors=3, cols=3, lit=.6, door='#1F4A3C', y=0, detail=True):
    hw = w / 2; half = gable(kind, hw, h)
    out = [(x + a, z) for a, z in half] + [(x - a, z) for a, z in half[::-1] if a > 0]
    g.prism([(x - hw, 0), (x + hw, 0)] + out, y, y + .3, mat(col, .8, brick=True), .015)
    g.box((x, y + depth / 2 + .2, h / 2), (w - .04, depth, h), mat(col, .8, brick=True), .01)
    ridge = h + 1.15 if kind != 'cornice' else h + .5
    g.prism([(x - hw + .02, h - .02), (x + hw - .02, h - .02), (x, ridge)], y + .28, y + depth, mat('#8A3A2B', .7, bump=.5, scale=14, var=.25), .02)
    tm = mat(trim, .5)
    if kind == 'cornice':
        g.box((x, y - .1, h + .2), (w + .16, .5, .14), tm, .03); g.box((x, y - .05, h + .02), (w + .04, .36, .22), tm, .02)
        for i in range(5): g.box((x - hw + .15 + i * (w - .3) / 4, y - .14, h + .06), (.09, .3, .2), tm, .02)
    else:
        g.tube([(a, y + .13, z) for a, z in out], .055, tm)
    if kind == 'neck':
        for s in (-1, 1):   # scrolled shoulders
            g.prism([(x + s * hw * .52, h + .16), (x + s * hw * .97, h + .16), (x + s * hw * .9, h + .42), (x + s * hw * .68, h + .55), (x + s * hw * .6, h + 1.05), (x + s * hw * .52, h + 1.1)], y - .02, y + .2, tm, .03)
        g.prism([(x - hw * .62, h + 1.38), (x + hw * .62, h + 1.38), (x, h + 1.9)], y - .06, y + .3, tm, .02)
    if kind in ('bell', 'step', 'spout'): g.ball((x, y + .13, half[-1][1] + .13), .1, tm)
    # windows shrink towards the attic, as they do on the real houses
    base = 1.35; fh = (h - base) / floors; cw = w / cols
    for f in range(floors):
        wh = fh * (.7 - .05 * f); zc = base + fh * (f + .47)
        for c in range(cols): window(g, x - hw + cw * (c + .5), y, zc, cw * .62, wh, rnd.random() < lit, rnd, trim)
    window(g, x, y, h + (.62 if kind in ('step', 'neck', 'bell') else .5), hw * .42, .5, rnd.random() < lit, rnd, trim) if kind != 'cornice' else None
    # ground floor: door with steps, and a shop-size window
    s = rnd.choice((-1, 1)); dx = x + s * w * .26
    g.box((dx, y - .02, .78), (w * .3 + .14, .12, 1.3), tm, .02)
    g.box((dx, y - .06, .68), (w * .3, .1, 1.02), mat(door, .3, coat=.6), .03)
    g.box((dx, y - .06, 1.28), (w * .28, .08, .14), mat('#FF9A2E', .3, emit=.9), .01)
    g.ball((dx - s * w * .09, y - .13, .68), .03, mat('#E0A83A', .25, 1))
    for i in range(3): g.box((dx, y - .12 - .13 * i, .16 - .05 * i), (w * .4, .3, .1), mat('#A79C95', .8), .02)
    window(g, x - s * w * .2, y, .78, w * .4, .82, True, rnd, trim, 3)
    if detail and kind != 'cornice':   # hoisting beam and hook
        z = h + (1.12 if kind != 'spout' else 1.05); g.box((x, y - .22, z), (.08, .6, .09), mat('#3B2417', .6), .01)
        g.tube([(x, y - .46, z - .04), (x, y - .46, z - .18), (x + .05, y - .46, z - .24), (x + .09, y - .46, z - .18)], .014, mat('#222222', .4, 1))

def window(g, x, y, z, w, h, lit, rnd, trim=WHITE, panes=2):
    t = mat(trim, .45); g.box((x, y - .015, z), (w + .1, .09, h + .1), t, .015)
    glass = mat(rnd.choice(('#FF9A2E', '#FF8A1C', '#FFAE42')), .25, emit=rnd.choice((.45, .7, 1.0))) if lit else mat('#27364F', .06, coat=1)
    g.box((x, y - .05, z), (w, .05, h), glass, 0)
    for i in range(1, panes): g.box((x - w / 2 + w * i / panes, y - .08, z), (.028, .04, h), t, 0)
    g.box((x, y - .08, z + h * .12), (w, .04, .03), t, 0)
    g.box((x, y - .08, z - h / 2 - .07), (w + .2, .2, .06), t, .015)

# ── street life ───────────────────────────────────────────────────────
def leaves(g, blobs, col, rnd, size=.1, dens=420):
    """A crown made of real leaf cards over a soft core, not a green ball."""
    v, f = [], []
    for (cx, cy, cz), r in blobs:
        g.ball((cx, cy, cz), r * .86, mat(col, .9, var=.3, scale=3), rough=.35, seed=cx + cz)
        for _ in range(int(dens * r * r * 2)):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            p = Vector((cx, cy, cz)) + d * r * rnd.uniform(.84, 1.1)
            nrm = (d + Vector([rnd.uniform(-.6, .6) for _ in range(3)])).normalized(); a = nrm.orthogonal().normalized(); b = nrm.cross(a)
            t = rnd.uniform(0, 6.3); a, b = a * math.cos(t) + b * math.sin(t), b * math.cos(t) - a * math.sin(t); s = size * rnd.uniform(.7, 1.3)
            i = len(v); v += [p - a * s, p + b * s * .5, p + a * s, p - b * s * .5]; f.append((i, i+1, i+2, i+3))
    me = bpy.data.meshes.new('lv'); me.from_pydata(v, [], f)
    o = g.add(me, mat(col, .5, var=.45, scale=1.6)); return o

def tree(g, x, y, h, rnd, col='#5E9A32', z=0, size=.1):
    bark = mat('#5B4030', .9, bump=.6, scale=9); k = h / 4.2
    g.tube([(x, y, z), (x + .04*k, y, z + h * .25), (x - .05*k, y, z + h * .55)], .09 * k, bark)
    for a in range(4):
        t = a * 1.6 + rnd.random(); g.tube([(x, y, z + h * .4), (x + math.cos(t) * .55 * k, y + math.sin(t) * .55 * k, z + h * .68)], .045 * k, bark)
    B = [((x, y, z + h * .84), .8 * k)] + [((x + math.cos(a) * .66 * k, y + math.sin(a) * .66 * k, z + h * (.66 + .1 * rnd.random())), .58 * k) for a in [i * 1.256 + rnd.random() * .5 for i in range(5)]]
    leaves(g, B, col, rnd, size * k)

def lamp(g, x, y, z=0, s=1, light=True):
    m = mat('#1E3A32', .35, .4)
    g.lathe([(.1*s, 0), (.1*s, .12*s), (.05*s, .2*s), (.035*s, .4*s), (.03*s, 1.9*s), (.06*s, 1.95*s), (.03*s, 2*s)], m, (x, y, z), 16)
    g.lathe([(.07*s, 0), (.13*s, .26*s)], mat('#FFD58A', .3, emit=6), (x, y, z + 2*s), 6, False)
    g.lathe([(.16*s, 0), (.1*s, .08*s), (.02*s, .14*s), (.02*s, .2*s)], m, (x, y, z + 2.26*s), 6, False)
    if light: point(g, (x, y - .2*s, z + 2.1*s), 14 * s * s, '#FFC070', .12)

def point(g, at, power, col, r=.2):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = power; l.color = lin(col)[:3]; l.shadow_soft_size = r
    o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.parent = g.e; o.location = at

def bollard(g, x, y, z=0, s=1):   # an amsterdammertje, with its three crosses
    g.lathe([(.09*s, 0), (.09*s, .1*s), (.065*s, .14*s), (.055*s, .6*s), (.075*s, .64*s), (.07*s, .72*s), (.01*s, .8*s)], mat('#7E2A22', .45), (x, y, z), 16)

def bike(g, x, y, rot, col, z=0, s=1):
    b = Group((x, y, z), rot, s); b.e.parent = g.e; k = mat('#20202A', .5); f = mat(col, .3, coat=.7)
    for cx in (-.5, .5):
        b.tube([(cx + .32 * math.cos(a), 0, .34 + .32 * math.sin(a)) for a in [i * math.pi / 14 for i in range(28)]], .024, k, True)
        for i in range(6):
            a = i * math.pi / 6; b.tube([(cx - .3*math.cos(a), 0, .34 - .3*math.sin(a)), (cx + .3*math.cos(a), 0, .34 + .3*math.sin(a))], .004, mat('#CCCCCC', .3, 1))
    b.tube([(-.5, 0, .34), (-.2, 0, .82), (-.06, 0, .32), (-.5, 0, .34)], .022, f)
    b.tube([(-.06, 0, .32), (.32, 0, .8), (.5, 0, .34)], .022, f); b.tube([(-.15, 0, .6), (.34, 0, .72)], .02, f)
    b.tube([(.32, 0, .8), (.28, 0, .98), (.26, -.2, 1.0), (.14, -.22, .98)], .018, k); b.tube([(.28, 0, .98), (.26, .2, 1.0), (.14, .22, .98)], .018, k)
    b.box((-.22, 0, .88), (.24, .13, .06), mat('#5A3219', .5), .025)
    b.box((.56, 0, .82), (.26, .32, .2), mat('#A8743A', .8, bump=.8, scale=30), .03)

def boat(g, x, y, rot=0, s=1, col='#23607A', z=0):
    b = Group((x, y, z), rot, s); b.e.parent = g.e; N, M = 24, 8; v, f = [], []
    for i in range(N + 1):
        t = -1 + 2 * i / N; wd = .62 * (1 - abs(t) ** (3.2 if t < 0 else 2.2)) ** .7; top = .5 + .18 * t * t
        for j in range(M + 1):
            a = math.pi * j / M; v.append((t * 2, -math.cos(a) * wd, top - (top + .12) * math.sin(a) ** .55))
    f = [(i*(M+1)+j, (i+1)*(M+1)+j, (i+1)*(M+1)+j+1, i*(M+1)+j+1) for i in range(N) for j in range(M)]
    me = bpy.data.meshes.new('h'); me.from_pydata(v, [], f); o = b.add(me, mat(col, .3, coat=.8), 0, True)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .05
    w = mat('#B87A3C', .4, coat=.5)
    for j in (0, M): b.tube([v[i*(M+1)+j] for i in range(N + 1)], .035, w)
    for tx in (-1.1, -.2, .7): b.box((tx, 0, .4), (.28, .98 if abs(tx) < 1 else .8, .06), w, .02)
    for tx, c in ((-1.1, '#E8476A'), (-.2, '#F6C445'), (.7, '#E8476A')): b.box((tx, 0, .47), (.26, .7, .09), mat(c, .85), .04)
    b.box((0, 0, .1), (2.7, .7, .04), w, .01)
    return b

def bridge(g, L=7, W=2, H=1.7, at=(0, 0, 0), rot=0, arches=3, lights=True, foot=-1):
    """Runs along x. Low brick arches with bulbs around them, as at the Reguliersgracht."""
    b = Group(at, rot); b.e.parent = g.e; hl = L / 2
    top = lambda x: H + .55 * (1 - (x / hl) ** 2)
    n = 40; up = [(hl - L * i / n, top(hl - L * i / n)) for i in range(n + 1)]
    lo = [(-hl, foot)]; span = L * .86 / arches; cs = [(-L * .43 + span * (i + .5)) for i in range(arches)]
    for c in cs:
        r = span * .41; rise = top(c) - .55
        lo += [(c - r, foot)] + [(c - r * math.cos(a), max(foot, rise * math.sin(a))) for a in [math.pi * k / 18 for k in range(19)]] + [(c + r, foot)]
        for s in (-1, 1):
            arc = [(c - (r + .05) * math.cos(a), s * (W / 2 + .03), (rise + .05) * math.sin(a)) for a in [math.pi * k / 18 for k in range(19)]]
            b.tube(arc, .07, mat('#D9CBB3', .7))
            if lights:
                for p in arc[1:-1]: b.ball((p[0] * 1, p[1] + s * .08, p[2]), .042, mat('#FFE0A0', .3, emit=9), sub=1)
    lo += [(hl, foot)]
    b.prism(lo + up, -W / 2, W / 2, mat('#8C3F2D', .8, brick=True), 0)
    st = mat('#D9CBB3', .7); ir = mat('#23443B', .4, .3)
    for s in (-1, 1):
        y = s * (W / 2 - .02); b.tube([(x, y, z + .03) for x, z in up], .09, st)
        b.tube([(x, y, z + .62) for x, z in up], .032, ir); b.tube([(x, y, z + .36) for x, z in up], .018, ir)
        for x, z in up[::3]: b.tube([(x, y, z), (x, y, z + .64)], .026, ir)
    return b, top

def water(size, z=0, at=(0, 0), col='#0F4A5C', wave=.22, scale=1.6, rough=.05):
    me = bpy.data.meshes.new('w'); a = size / 2; X, Y = at
    me.from_pydata([(X-a, Y-a, z), (X+a, Y-a, z), (X+a, Y+a, z), (X-a, Y+a, z)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new('w', me); bpy.context.scene.collection.objects.link(o)
    m = mat(col, rough, bump=wave, scale=scale); me.materials.append(m); return o

def cloud(g, x, y, z, s, rnd, col='#FFD9CF'):
    m = mat(col, 1, emit=.28)          # one big puff, smaller ones tucked round it, a flat underside
    for dx, dz, r in ((0, .75, 1), (-1.05, .45, .72), (1.0, .5, .78), (-1.9, .2, .45), (1.85, .22, .5), (.55, 1.25, .62), (-.5, 1.15, .55), (2.5, .08, .28), (-2.45, .06, .25)):
        g.ball((x + dx*s, y + rnd.uniform(-.25, .25)*s, z + dz*s), r*s*rnd.uniform(.92, 1.08), m, (1, .8, .86), rough=.1, seed=dx*3+x)

def tulip(g, x, y, z, col, h=.4, s=1):
    gr = mat('#4E9A3A', .5); g.tube([(x, y, z), (x, y, z + h * s)], .018 * s, gr)
    g.lathe([(.02, 0), (.085, .05), (.1, .12), (.075, .2), (.05, .23)] if s == 1 else [(a*s, b*s) for a, b in [(.02, 0), (.085, .05), (.1, .12), (.075, .2), (.05, .23)]], mat(col, .4, coat=.3), (x, y, z + h * s), 6, False)
    for k in (-1, 1): g.prism([(x, z), (x + k*.11*s, z + h*.45*s), (x + k*.13*s, z + h*.75*s), (x + k*.05*s, z + h*.4*s)], y - .008, y + .008, gr, 0)

def westertoren(g, x, y, s=1):
    b = Group((x, y, 0), 0, s); b.e.parent = g.e; br = mat('#9A4A35', .8, brick=True); st = mat('#E6D8BE', .6); bl = mat('#2C5FA8', .3, .2, coat=.5); au = mat('#F0B93A', .22, 1); pb = mat('#6E7F8C', .5, .3)
    b.box((0, 0, 4), (2.4, 2.4, 8), br, .03); b.box((0, 0, 8.05), (2.8, 2.8, .25), st, .04)
    for i, (w, z, h) in enumerate(((2, 8.2, 2), (1.55, 10.4, 1.7), (1.1, 12.3, 1.4))):
        b.box((0, 0, z + h / 2), (w, w, h), st if i else br, .03); b.box((0, 0, z + h), (w + .3, w + .3, .2), st, .04)
        for sx in (-1, 1):
            for sy in (-1, 1): b.cyl((sx * w * .5, sy * w * .5, z), .11, h, st, 16); b.ball((sx * w * .56, sy * w * .56, z + h + .28), .13, au)
        for a in range(4):
            q = Group((0, 0, 0), a * math.pi / 2); q.e.parent = b.e; q.box((0, -w / 2 - .02, z + h * .5), (w * .36, .06, h * .62), mat('#2A2238', .4), .02)
            if i == 0:
                d = q.lathe([(.52, 0), (.52, .06)], bl, (0, 0, 0)); d.rotation_euler[0] = math.pi / 2; d.location = (0, -w / 2 - .02, z + h * .55)
                r = q.tube([(.5 * math.cos(t), -w/2 - .1, z + h*.55 + .5 * math.sin(t)) for t in [k * math.pi / 12 for k in range(24)]], .035, au, True)
                q.tube([(0, -w/2 - .11, z + h*.55), (0, -w/2 - .11, z + h*.55 + .36)], .025, au); q.tube([(0, -w/2 - .11, z + h*.55), (.24, -w/2 - .11, z + h*.55 + .1)], .025, au)
    b.lathe([(.62, 0), (.7, .2), (.5, .5), (.34, .62)], pb, (0, 0, 13.8), 8, False)
    b.lathe([(.4, 0), (.42, .1), (.36, .12), (.5, .45), (.46, .6), (.2, .8), (.06, .86)], bl, (0, 0, 14.4), 16)     # the imperial crown
    b.lathe([(.44, 0), (.44, .12)], au, (0, 0, 14.4), 16); b.ball((0, 0, 15.36), .13, au); b.tube([(0, 0, 15.4), (0, 0, 15.9)], .03, au); b.tube([(-.14, 0, 15.72), (.14, 0, 15.72)], .03, au)
    return b

# ── camera, light, render ─────────────────────────────────────────────
def light(sun='#FFC58A', power=4.2, rot=(52, 0, -38), sky='#8A78D8', amb=.55, angle=6, rim=None):
    s = bpy.context.scene; bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = lin(sky); bg.inputs[1].default_value = amb
    for c, p, r in ((sun, power, rot),) + ((rim,) if rim else ()):
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = p; l.color = lin(c)[:3]; l.angle = math.radians(angle)
        o = bpy.data.objects.new('sun', l); s.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in r]

def camera(at, look, lens=50, ortho=None, dof=None):
    s = bpy.context.scene; c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o
    o.location = at; d = Vector(look) - Vector(at); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.lens = lens; c.clip_end = 500
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof[0]; c.dof.aperture_fstop = dof[1]
    return o

def render(path, w, h, samples=64, pct=100, exposure=0, look='AgX - Punchy', threads=0):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 1; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, pct
    s.render.film_transparent = True; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = look; s.view_settings.exposure = exposure
    if threads: s.render.threads_mode = 'FIXED'; s.render.threads = threads
    s.render.filepath = path; bpy.ops.render.render(write_still=True)
