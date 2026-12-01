# The Obelisk: a hex obelisk in floating segments, the core light leaking
# through every seam. A Pillar variant in the faithful Pillar's materials.
# blender -b --factory-startup --python blender/pillar-obelisk.py -- <out.glb> [preview_dir] [frames]
#
# A stepped hex plinth with a lit channel, seven tapering segments, each a
# collared frustum with recessed panels, vents and bolts, a lit seam under
# each, and a pyramidion of glass and metal facets round a green gem. A flat
# face looks at -Y, so the gallery's square-on view is face on.
#
# Assembly, location and rotation only: the plinth rises from below the frame,
# the channel light rises out of its groove, three.js wipes the core and its
# seams up from the plinth, the segments drop along the axis a sixth of a turn
# out and land aligned, the pyramidion's facets fly in round the gem.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'pillar-kit.py')).read())

OUT = argv[0] if argv else 'public/models/pillar-obelisk.glb'
random.seed(7)
END = 166
scene.frame_start, scene.frame_end = 1, END

N = 7
Z0 = 0.29
SEGH = 0.33
GAPH = 0.05
TAPER = 0.075
R0 = 0.42
COLLAR = 0.034
COS30 = math.cos(math.pi / 6)


def r_at(z):
    return R0 - TAPER * (z - Z0)


def face_dirs(k):
    """Face k's outward normal and its horizontal tangent."""
    a = math.pi / 6 + k * math.pi / 3
    return a, Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))


# Plinth: two steps and a bolted collar.
bm = bmesh.new()
fs = hexprism(bm, 0.84, 0.82, 0.0, 0.09)
for f in sides_of(fs, 0.3):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.02, depth=-0.008)
step1 = obj('Step_0', bm, [M['trim']], 0.008)

bm = bmesh.new()
fs = hexprism(bm, 0.7, 0.68, 0.09, 0.17)
top = facing(fs, 2)[0]
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.1, depth=0.0)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.04, depth=-0.022)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.0, depth=0.022)
for f in sides_of(fs, 0.3):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.016, depth=-0.006)
step2 = obj('Step_1', bm, [M['panel']], 0.006)

# The lit channel, in the groove the insets cut. Corner radius of the
# groove's middle: the top face corner radius is 0.8, inset 0.1 then half of
# 0.04, along the apothem.
rg = 0.68 - (0.1 + 0.02) / COS30
bm = bmesh.new()
outer = [Vector(((rg + 0.012 / COS30) * math.cos(k * math.pi / 3), (rg + 0.012 / COS30) * math.sin(k * math.pi / 3), 0)) for k in range(6)]
inner = [Vector(((rg - 0.012 / COS30) * math.cos(k * math.pi / 3), (rg - 0.012 / COS30) * math.sin(k * math.pi / 3), 0)) for k in range(6)]
ov = [bm.verts.new(p + Vector((0, 0, zz))) for zz in (-0.01, 0.01) for p in outer]
iv = [bm.verts.new(p + Vector((0, 0, zz))) for zz in (-0.01, 0.01) for p in inner]
for s in range(6):
    j = (s + 1) % 6
    bm.faces.new((ov[s + 6], ov[j + 6], iv[j + 6], iv[s + 6]))
    bm.faces.new((ov[j], ov[s], iv[s], iv[j]))
    bm.faces.new((ov[s], ov[j], ov[j + 6], ov[s + 6]))
    bm.faces.new((iv[j], iv[s], iv[s + 6], iv[j + 6]))
channel = obj('Channel', bm, [M['ring']], 0.003, 2)
channel.location.z = 0.17 - 0.012

bm = bmesh.new()
fs = hexprism(bm, 0.52, 0.5, 0.17, 0.24, 1)
for k in range(6):
    a, n, t = face_dirs(k)
    for u in (-0.14, 0.14):
        p = n * (0.51 * COS30 + 0.002) + t * u
        cyl(bm, 0.011, 0.012, (p.x, p.y, 0.205), Euler((0, math.pi / 2, a)), 0, 20)
collar = obj('Collar', bm, [M['trim'], M['panel_mid']], 0.006)

# Segments.
segs = []
for i in range(N):
    z0 = Z0 + i * (SEGH + GAPH)
    z1 = z0 + SEGH
    bm = bmesh.new()
    hexprism(bm, r_at(z0) + 0.008, r_at(z0 + COLLAR) + 0.008, z0, z0 + COLLAR, 1)
    hexprism(bm, r_at(z1 - COLLAR) + 0.008, r_at(z1) + 0.008, z1 - COLLAR, z1, 1)
    fs = hexprism(bm, r_at(z0 + COLLAR), r_at(z1 - COLLAR), z0 + COLLAR, z1 - COLLAR, 0)
    sides = sides_of(fs, 0.5)
    vent = (i * 2 + 1) % 6
    lit = (i * 2 + 4) % 6
    for f in sides:
        f.normal_update()
        ang = math.atan2(f.normal.y, f.normal.x)
        k = round((ang - math.pi / 6) / (math.pi / 3)) % 6
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.026, depth=-0.012 if k in (vent, lit) else -0.006)
        if k not in (vent, lit):
            bmesh.ops.inset_individual(bm, faces=[f], thickness=0.012, depth=0.004)
    hm = z0 + COLLAR + 0.026
    hM = z1 - COLLAR - 0.026
    for k in range(6):
        a, n, t = face_dirs(k)
        lean = math.atan(TAPER * COS30)
        rot = Euler((0, -lean, a)).to_quaternion()
        if k == vent:
            rows = 6
            for j in range(rows):
                z = hm + (hM - hm) * (j + 0.5) / rows
                ap = r_at(z) * COS30 - 0.012
                w = 2 * r_at(z) * 0.5 - 0.09
                p = n * (ap + 0.004)
                cube(bm, (0.014, w, 0.012), (p.x, p.y, z), 1, rot)
        if k != lit and k != vent:
            for zz in (hm + 0.012, hM - 0.012):
                ap = r_at(zz) * COS30
                half = r_at(zz) * 0.5 - 0.035
                for sgn in (-1, 1):
                    p = n * (ap + 0.004) + t * sgn * half
                    cyl(bm, 0.0075, 0.01, (p.x, p.y, zz), Euler((0, math.pi / 2 - lean, a)), 1, 20)
    ob = obj(f'Seg_{i}', bm, [M['panel'] if i % 2 == 0 else M['panel_mid'], M['trim']], 0.005)
    segs.append(ob)
    # The lit slit on one face, in its own part so it can glow.
    a, n, t = face_dirs(lit)
    zc = (z0 + z1) / 2
    bm = bmesh.new()
    lean = math.atan(TAPER * COS30)
    cube(bm, (0.012, 0.03, hM - hm - 0.03), (0, 0, 0), 0)
    sl = obj(f'Slit_{i}', bm, [M['slit']], 0.004, 3)
    p = n * (r_at(zc) * COS30 - 0.006)
    sl.location = (p.x, p.y, zc)
    sl.rotation_euler = Euler((0, -lean, a))
    segs.append(sl)

TOPZ = Z0 + N * (SEGH + GAPH) - GAPH
PZ0 = TOPZ + GAPH
PZ1 = PZ0 + 0.62

# The core: a rod up the middle and a lit disc in every seam. three.js wipes
# it on from the plinth.
bm = bmesh.new()
hexprism(bm, 0.09, 0.09, 0.2, PZ0 + 0.05, 0)
for i in range(N):
    zg = Z0 + i * (SEGH + GAPH) + SEGH
    hexprism(bm, r_at(zg) - 0.035, r_at(zg + GAPH) - 0.035, zg - 0.01, zg + GAPH + 0.01, 1)
hexprism(bm, r_at(Z0) - 0.03, r_at(Z0) - 0.03, 0.235, Z0 + 0.01, 1)
core = obj('Core', bm, [M['core'], M['slit']], 0.004, 2, centre=False)

# Pyramidion: a collar, six facets (glass and metal by turns), six ribs, a
# tip, and a gem inside.
bm = bmesh.new()
rb = r_at(PZ0)
hexprism(bm, rb + 0.012, rb + 0.006, PZ0, PZ0 + 0.04, 0)
pcollar = obj('PCollar', bm, [M['trim']], 0.005)
corners = [Vector((rb * math.cos(k * math.pi / 3), rb * math.sin(k * math.pi / 3), PZ0 + 0.04)) for k in range(6)]
tip = Vector((0, 0, PZ1))
facets, ribs = [], []
for k in range(6):
    a, b = corners[k], corners[(k + 1) % 6]
    pts = [a, b, tip]
    c, n = plane_fit(pts)
    if n.dot(Vector((c.x, c.y, 0))) < 0:
        n = -n
    inner = inset_poly(pts, 0.012, n)
    bm = bmesh.new()
    glass = k % 2 == 0
    fs, top = slab(bm, [p - n * 0.006 for p in inner], n, 0.012 if glass else 0.02)
    if not glass:
        bmesh.ops.inset_individual(bm, faces=[top], thickness=0.025, depth=-0.005, use_even_offset=True)
    facets.append(obj(f'Facet_{k}', bm, [M['glass'] if glass else M['panel']], 0.003, 3))
    bm = bmesh.new()
    bar(bm, a, tip, 0.03, 0.03, Vector((a.x, a.y, 0.2)).normalized(), 0, 0.0)
    ribs.append(obj(f'Rib_{k}', bm, [M['trim']], 0.006, 3))
bm = bmesh.new()
hexprism(bm, 0.05, 0.0, PZ1 - 0.07, PZ1 + 0.05, 0)
tipob = obj('Tip', bm, [M['trim']], 0.004, 3)

bm = bmesh.new()
gz = PZ0 + 0.2
hexprism(bm, 0.0, 0.085, gz - 0.13, gz, 0)
hexprism(bm, 0.085, 0.0, gz, gz + 0.16, 0)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
gem = obj('Gem', bm, [M['core']], 0.004, 2)

# Assembly.
for i, ob in enumerate((step1, step2, collar)):
    h = ob.location.copy()
    s = 1 + i * 5
    key(ob, 1, loc=h - Vector((0, 0, 6.5)))
    key(ob, s, loc=h - Vector((0, 0, 6.5)))
    key(ob, s + 18, loc=h + Vector((0, 0, 0.025)))
    key(ob, s + 24, loc=h)
# The channel light rides up inside the step's groove, sunk, then rises.
hc = channel.location.copy()
sunk = hc - Vector((0, 0, 0.03))
for f, z in ((1, -6.5), (6, -6.5), (24, 0.025), (30, 0.0), (34, 0.0)):
    key(channel, f, loc=sunk + Vector((0, 0, z)))
key(channel, 44, loc=hc)

for i in range(N):
    seg, sl = segs[2 * i], segs[2 * i + 1]
    # The slit rides on its segment.
    bpy.context.view_layer.update()
    sl.parent = seg
    sl.matrix_parent_inverse = seg.matrix_world.inverted()
    s = 44 + i * 9
    h = seg.location.copy()
    key(seg, 1, loc=h + Vector((0, 0, 6.5)), rot=(0, 0, math.pi / 3))
    key(seg, s, loc=h + Vector((0, 0, 6.5)), rot=(0, 0, math.pi / 3))
    key(seg, s + 18, loc=h - Vector((0, 0, 0.02)), rot=(0, 0, 0))
    key(seg, s + 23, loc=h, rot=(0, 0, 0))

fly(pcollar, 110, 130, pcollar.location + Vector((0, 0, 6.5)), (0, 0, math.pi / 3), 0.02)
fly(gem, 114, 138, gem.location + Vector((0, 0, 6.5)), (0, 0, 3.0), 0.03)
for k, ob in enumerate(facets):
    h = ob.location.copy()
    d = Vector((h.x, h.y, 0)).normalized()
    s = 124 + k * 3
    fly(ob, s, s + 20, h + d * 6.5 + Vector((0, 0, 2.0)), (0, 0, random.uniform(-2, 2)), 0.02)
for k, ob in enumerate(ribs):
    h = ob.location.copy()
    s = 138 + k * 2
    fly(ob, s, s + 16, h + Vector((0, 0, 6.5)), None, 0.0)
fly(tipob, 146, 164, tipob.location + Vector((0, 0, 6.5)), (0, 0, 2.0), 0.0)

export(OUT)
preview([int(x) for x in (argv[2].split(',') if len(argv) > 2 else [str(END)])], centre_z=1.5, scale=4.0, front=True)
