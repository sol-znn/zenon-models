# The Syrius Pillar caught mid-assembly, as a high-detail asset.
# blender -b --factory-startup --python blender/pillar-cage.py -- <out.glb> [preview_dir] [frames]
#
# Built against public/refs/syrius-pillar.png, a frame from the middle of the
# Syrius Pillar clip: a square tower seen corner on, its lower half a dark open
# box under a skin of flat Voronoi struts, its top a crumpled crown of strut
# cells round a green cube core. The big cell facing the viewer is louvred and
# the core shows through its slats; a spike stands up at the right and a dark
# shard hangs at the left. The tower stands corner forward, so the view square
# on in the gallery is the view of the reference.
#
# Materials and bevels are the faithful Pillar's (blender/pillar-kit.py), so the
# two sit together as one family. Parts are keyed on location and rotation only.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'pillar-kit.py')).read())

OUT = argv[0] if argv else 'public/models/pillar-cage.glb'
random.seed(1910)
END = 161
scene.frame_start, scene.frame_end = 1, END

W = 1.0
T = 0.05
GAP = 0.014
BOX = 1.65
TIER = (0.07, 0.86, BOX)
UP = BOX - 1.47
Q = math.pi / 4
M['strut'] = mat('M_Strut', (0.05, 0.058, 0.056), 0.75, 0.28)


def face_frame(k):
    """Face k of the tower, turned so a corner points at -Y (the viewer):
    0 front-right, 1 back-right, 2 back-left, 3 front-left."""
    a = -Q + k * math.pi / 2
    n = Vector((math.cos(a), math.sin(a), 0))
    t = Vector((-math.sin(a), math.cos(a), 0))
    return a, n, t


# Plinth: a grooved square slab, corner forward.
bm = bmesh.new()
fs = cube(bm, (W + 0.06, W + 0.06, 0.07))
for f in sides_of(fs, 0.1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.018, depth=-0.007)
cyl(bm, 0.008, 0.01, (0, 0, 0.0), 'Z', 1, 8)
plinth = obj('Plinth', bm, [M['trim'], M['trim']], 0.008)
plinth.location = (0, 0, 0.035)
plinth.rotation_euler = (0, 0, Q)


def panel(name, depth, w, h, kind, bolts, material):
    bm = bmesh.new()
    fs = cube(bm, (depth, w, h))
    out = facing(fs, 0)[0]
    th = min(0.034, w * 0.16, h * 0.16)
    if kind in ('recess', 'vent'):
        bmesh.ops.inset_individual(bm, faces=[out], thickness=th, depth=-0.01)
    elif kind == 'raised':
        bmesh.ops.inset_individual(bm, faces=[out], thickness=th, depth=0.0)
        bmesh.ops.inset_individual(bm, faces=[out], thickness=0.006, depth=0.007)
    elif kind == 'split':
        bmesh.ops.inset_individual(bm, faces=[out], thickness=th, depth=-0.006)
        bmesh.ops.inset_individual(bm, faces=[out], thickness=th * 0.5, depth=0.004)
    face_x = depth / 2 - (0.01 if kind in ('recess', 'vent') else 0)
    if kind == 'vent':
        lw = w - 2 * th - 0.03
        rows = max(3, int((h - 2 * th - 0.04) / 0.032))
        span = (rows - 1) * 0.032
        for i in range(rows):
            cube(bm, (0.014, lw, 0.011), (face_x + 0.002, 0, -span / 2 + i * 0.032), 1)
    if bolts:
        bx, bz = w / 2 - 0.022, h / 2 - 0.022
        for sy in (-1, 1):
            for sz in (-1, 1):
                cyl(bm, 0.0085, 0.01, (depth / 2 + 0.003, sy * bx, sz * bz), 'X', 1, 24)
    return obj(name, bm, [material, M['trim']], 0.006, SEG)


# The box walls, two tiers. The front-left wall of the upper tier is left out,
# so the box stands open onto its shelf as in the reference; the front-left
# wall of the lower tier is a vent, whose slats read as the struts low left.
walls = []
for tier in range(2):
    z0, z1 = TIER[tier], TIER[tier + 1]
    for k in range(4):
        if tier == 1 and k == 3:
            continue
        a, n, t = face_frame(k)
        cuts = [-0.5] + sorted(random.uniform(-0.28, 0.28) for _ in range(random.choice([1, 2]))) + [0.5]
        for c in range(len(cuts) - 1):
            u0, u1 = cuts[c], cuts[c + 1]
            w, h = u1 - u0 - GAP, z1 - z0 - GAP
            proud = random.choice([0, 0, 0.012])
            depth = T + proud
            centre = n * (W / 2 - T / 2 + proud) + t * ((u0 + u1) / 2)
            if tier == 0 and k == 3:
                kind = 'vent'
            else:
                kind = random.choice(['recess', 'recess', 'raised', 'split', 'plain'])
            m = M['panel_mid'] if random.random() < 0.2 else M['panel']
            ob = panel(f'Wall_{len(walls):02d}', depth, w, h, kind, random.random() < 0.45 and w > 0.12, m)
            ob.location = (centre.x, centre.y, (z0 + z1) / 2)
            ob.rotation_euler = (0, 0, a)
            walls.append(ob)

# Inside: back walls of the open tier, the shelf, and a plinth for the
# middle core.
bm = bmesh.new()
fs = cube(bm, (W - 2 * T - 0.004, W - 2 * T - 0.004, 0.03))
for f in facing(fs, 2):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.05, depth=-0.006)
cube(bm, (0.2, 0.2, 0.05), (0, 0, 0.04), 1)
shelf = obj('Shelf', bm, [M['panel_mid'], M['trim']], 0.005)
shelf.location = (0, 0, TIER[1] + 0.015)
shelf.rotation_euler = (0, 0, Q)

# The open tier is lined dark, so it reads as a hollow, as in the reference.
bm = bmesh.new()
L = W - 2 * T - 0.006
for k in (0, 1, 2):
    a, n, t = face_frame(k)
    c = n * (L / 2 - 0.006)
    cube(bm, (0.012, L, BOX - TIER[1] - 0.04), (c.x, c.y, 0), 0, Euler((0, 0, a)).to_quaternion())
liner = obj('Liner', bm, [M['inner']], 0.003, 2)
liner.location.z += (TIER[1] + BOX) / 2
bm = bmesh.new()
cube(bm, (W - 2 * T - 0.01, W - 2 * T - 0.01, TIER[1] - TIER[0] - 0.02))
inner = obj('Inner', bm, [M['inner']], 0)
inner.location = (0, 0, (TIER[0] + TIER[1]) / 2)
inner.rotation_euler = (0, 0, Q)

# The rim round the open top of the box.
bm = bmesh.new()
o, i, th = (W + 0.02) / 2, (W + 0.02) / 2 - 0.055, 0.032
q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
ov = [bm.verts.new((x * o, y * o, zz)) for zz in (-th / 2, th / 2) for x, y in q]
iv = [bm.verts.new((x * i, y * i, zz)) for zz in (-th / 2, th / 2) for x, y in q]
for s in range(4):
    j = (s + 1) % 4
    bm.faces.new((ov[s + 4], ov[j + 4], iv[j + 4], iv[s + 4]))
    bm.faces.new((ov[j], ov[s], iv[s], iv[j]))
    bm.faces.new((ov[s], ov[j], ov[j + 4], ov[s + 4]))
    bm.faces.new((iv[j], iv[s], iv[s + 4], iv[j + 4]))
rim = obj('Rim', bm, [M['trim']], 0.008)
rim.location = (0, 0, BOX + th / 2)
rim.rotation_euler = (0, 0, Q)

# A lit slit low on the front-right face, near the front corner.
F = Vector((0, -W / math.sqrt(2), 0))
R = Vector((W / math.sqrt(2), 0, 0))
a0, n0, t0 = face_frame(0)
c = F.lerp(R, 0.17) + n0 * 0.03
slits = []
bm = bmesh.new()
cube(bm, (0.02, 0.026, 0.3))
slits.append(obj('Slit_0', bm, [M['slit']], 0.004, 3))
bm = bmesh.new()
h = 0.35
for sy, sz, dy, dz in ((0, 1, 0.078, 0.022), (0, -1, 0.078, 0.022), (1, 0, 0.022, h), (-1, 0, 0.022, h)):
    cube(bm, (0.026, dy, dz), (0, sy * 0.028, sz * (h / 2 - 0.011)))
slits.append(obj('SlitFrame_0', bm, [M['trim']], 0.004, 3))
for ob in slits:
    ob.location = (c.x, c.y, 0.5)
    ob.rotation_euler = (0, 0, a0)

# The Voronoi strut skin over the box, as on the faithful Pillar. three.js
# wipes it on from the bottom.
CW = W + 0.1
bm = bmesh.new()
rect = [Vector((-CW / 2, 0)), Vector((CW / 2, 0)), Vector((CW / 2, BOX + 0.04)), Vector((-CW / 2, BOX + 0.04))]
for k in range(4):
    a, n, t = face_frame(k)
    for cell in voronoi(seeds_in(CW, BOX + 0.04, 6, 0.36), rect):
        bm.faces.new([bm.verts.new(n * CW / 2 + t * p.x + Vector((0, 0, p.y))) for p in cell])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
cells = bm.faces[:]
bmesh.ops.inset_individual(bm, faces=cells, thickness=0.026, depth=0.0, use_even_offset=True)
bmesh.ops.delete(bm, geom=cells, context='FACES')
struts = obj('Struts', bm, [M['strut']], 0, centre=False)
so = struts.modifiers.new('Solid', 'SOLIDIFY')
so.thickness = 0.03
so.offset = 0
bevel_apply(struts, 0.004, 3, 30)

# The crown: strut cells round the core, crumpled as in the reference.
# Each cell is a ring of half-width strut, so where two cells meet their halves
# make one strut, and each cell can fly in alone.
P = {
    'bot': (0.0, -0.80, 1.55),
    'ml': (-0.50, -0.52, 2.0),
    'mr': (0.50, -0.50, 2.12),
    'tl': (-0.76, -0.30, 2.68),
    'tr': (0.40, -0.47, 2.6),
    'tip': (0.64, -0.22, 3.02),
    'sr': (0.76, 0.02, 2.52),
    'rd': (0.72, 0.0, 1.52),
    'frd': (0.36, -0.37, 1.5),
    'fld': (-0.36, -0.37, 1.5),
    'ld': (-0.72, 0.0, 1.52),
    'lt': (-0.62, 0.06, 2.34),
    'bk': (0.0, 0.74, 2.46),
    'bd': (0.0, 0.72, 1.52),
}
P = {k: Vector(v) + Vector((0, 0, UP)) for k, v in P.items()}
CELLS = [
    ('Louvre', ['bot', 'mr', 'tr', 'tl', 'ml'], 'louvre'),
    ('Spike', ['tr', 'tip', 'sr'], 'panel'),
    ('Right', ['mr', 'frd', 'rd', 'sr', 'tr'], 'panel'),
    ('FrontR', ['bot', 'frd', 'mr'], 'panel'),
    ('BackR', ['rd', 'bd', 'bk', 'sr'], 'louvre'),
    ('BackL', ['bd', 'ld', 'lt', 'bk'], 'open'),
    ('Left', ['ml', 'tl', 'lt', 'ld', 'fld'], 'open'),
    ('FrontL', ['bot', 'ml', 'fld'], 'open'),
]
HALF = 0.026
crown, slats = [], []
for name, keys, fill in CELLS:
    pts, cc, n = flatten([P[k] for k in keys])
    if n.dot(Vector((cc.x, cc.y, 0)) + Vector((0, 0, (cc.z - 2.0 - UP) * 0.6))) < 0:
        n = -n
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new(p) for p in pts])
    bmesh.ops.inset_individual(bm, faces=[face], thickness=HALF, depth=0.0, use_even_offset=True)
    bmesh.ops.delete(bm, geom=[face], context='FACES')
    ob = obj(f'Cell_{name}', bm, [M['cage']], 0)
    so = ob.modifiers.new('Solid', 'SOLIDIFY')
    so.thickness = 0.032
    so.offset = 0
    bevel_apply(ob, 0.004, 3, 30)
    crown.append((ob, n))
    inner_pts = inset_poly(pts, HALF - 0.004, n)
    if fill == 'panel':
        bm = bmesh.new()
        fs, top = slab(bm, [p - n * 0.006 for p in inner_pts], n, 0.022)
        bmesh.ops.inset_individual(bm, faces=[top], thickness=0.03, depth=-0.006, use_even_offset=True)
        ob = obj(f'Shard_{name}', bm, [M['panel']], 0.004, 3)
        crown.append((ob, n))
    elif fill == 'louvre':
        zs = [p.z for p in inner_pts]
        lo, hi = min(zs), max(zs)
        pitch = 0.1
        k = int((hi - lo) / pitch)
        for j in range(1, k + 1):
            z = lo + (hi - lo) * j / (k + 1)
            hits = []
            for i in range(len(inner_pts)):
                p, q2 = inner_pts[i], inner_pts[(i + 1) % len(inner_pts)]
                if (p.z - z) * (q2.z - z) < 0:
                    hits.append(p.lerp(q2, (z - p.z) / (q2.z - p.z)))
            if len(hits) != 2 or (hits[0] - hits[1]).length < 0.08:
                continue
            a, b = hits
            bm = bmesh.new()
            bar(bm, a, b, 0.05, 0.016, n, 0, 0.02)
            ob = obj(f'Slat_{name}_{j:02d}', bm, [M['cage']], 0.004, 3)
            slats.append((ob, (b - a).normalized()))

# The shard hanging at the left, outside the left cell.
pts, cc, n = flatten([Vector((-0.8, -0.34, 2.64 + UP)), Vector((-0.86, -0.16, 1.74 + UP)), Vector((-0.72, -0.02, 2.3 + UP))])
if n.x > 0:
    n = -n
bm = bmesh.new()
fs, top = slab(bm, pts, n, 0.026)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.022, depth=-0.005, use_even_offset=True)
shard = obj('Shard_Hang', bm, [M['panel']], 0.005, 3)

# The core: green cubes balanced on a corner, the big one in the crown, one on
# the shelf and one low in the box. Seen side on a cube on its corner is the
# hexagon of the reference.
tilt = Matrix.Rotation(math.acos(1 / math.sqrt(3)), 4, Vector((1, -1, 0)).normalized())
cores = []
for name, s, z in (('Core', 0.26, 2.0 + UP), ('Core_1', 0.15, TIER[1] + 0.065 + 0.13), ('Core_2', 0.11, 0.42)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=s, matrix=tilt)
    ob = obj(name, bm, [M['core']], s * 0.12, 6)
    ob.location = (0, 0, z)
    cores.append(ob)

tris = triangles()

# Assembly. Everything moves at full size: from off frame, from under the
# plinth, or along its own axis.
key(plinth, 1, loc=(0, 0, -6.5))
key(plinth, 4, loc=(0, 0, -6.5))
key(plinth, 22, loc=(0, 0, 0.065))
key(plinth, 28, loc=(0, 0, 0.035))

for i, ob in enumerate(cores):
    h = ob.location.copy()
    s = 6 + i * 6
    up = Vector((0, 0, 6.5))
    spin = (0, 0, 2.5 + i)
    fly(ob, s, s + 30, h + up, spin, 0.04)

fly(liner, 18, 44, liner.location + Vector((0, 0, 6.5)), None, 0.0)
fly(inner, 14, 40, inner.location + Vector((0, 0, 6.5)), None, 0.0)
fly(shelf, 30, 56, shelf.location + Vector((0, 0, 6.5)), (0, 0, Q + 1.2), 0.03)

for ob in walls + slits:
    h = ob.location.copy()
    d = Vector((h.x, h.y, 0)).normalized()
    side = Vector((1 if h.x >= 0 else -1, 0, 0))
    far = h + (d + side).normalized() * random.uniform(6.5, 7.5) + Vector((0, 0, random.uniform(2.0, 3.0)))
    start = 26 + int(h.z / BOX * 40) + random.randint(0, 12)
    spin = Euler((random.uniform(-2, 2), random.uniform(-2, 2), ob.rotation_euler.z + random.uniform(-2.5, 2.5)))
    fly(ob, start, start + random.randint(28, 36), far, spin, 0.05)

fly(rim, 84, 104, rim.location + Vector((0, 0, 6.5)), (0, 0, Q + 0.6), 0.03)

order = {'FrontL': 0, 'FrontR': 1, 'Left': 2, 'Right': 3, 'BackL': 4, 'BackR': 5, 'Louvre': 6, 'Spike': 7}
for ob, n in crown:
    tag = ob.name.split('_')[1]
    h = ob.location.copy()
    side = Vector((0 if abs(h.x) < 0.15 else math.copysign(1, h.x), 0, 0))
    far = h + side * 4.0 + Vector((0, 0, 6.5))
    s = 92 + order.get(tag, 4) * 5
    spin = Euler((random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), random.uniform(-1.5, 1.5)))
    fly(ob, s, s + 26, far, spin, 0.04)
fly(shard, 124, 148, shard.location + Vector((-6.5, 0, 4.0)), (0.8, -0.6, 1.0), 0.04)

slats.sort(key=lambda s: -s[0].location.z)
for i, (ob, axis) in enumerate(slats):
    sign = 1 if i % 2 == 0 else -1
    s = 122 + i * 1.1
    fly(ob, int(s), int(s) + 18, ob.location + axis * sign * 7.5, None, 0.0)

export(OUT)
print('slats', len(slats), 'walls', len(walls), 'crown', len(crown))
preview([int(x) for x in (argv[2].split(',') if len(argv) > 2 else [str(END)])], centre_z=1.4, scale=4.57, az=0)
