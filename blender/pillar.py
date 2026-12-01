# The Syrius Pillar as a high-detail hard-surface asset, with its assembly animation.
# blender -b --factory-startup --python blender/pillar.py -- <out.glb> [preview_dir]
#
# Built against the last frame of the Syrius clip (public/refs/syrius-pillar/f082.png):
# a dark square tower of inset panels, a stack of thin plates under the crown,
# a crown of glass and metal slabs round a green core, a lid with a stepped
# window onto the core, and three square rings. Detail is geometry, not maps:
# five-segment bevels with hardened normals on every hard edge, real insets,
# louvres and bolts, a Voronoi strut cage. Past five bevel segments the facets are
# smaller than a pixel at any size the gallery draws, so that is where it stops.
#
# Every part is its own node so three.js can recolour it, and each is keyed on
# the scene timeline: base, core, shell pieces flying in, the plates, the crown
# closing, the lid, then the rings. The cage is the exception: see below.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/pillar.glb'
PREVIEW = os.path.abspath(argv[1]) if len(argv) > 1 else None
random.seed(1910)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
ASSEMBLED = 200
scene.frame_start = 1
scene.frame_end = ASSEMBLED

W = 1.0
BODY = 2.1
CAP = 0.52
TOP = BODY + CAP
GAP = 0.014
T = 0.05
SEG = 5
GREEN = (0.0, 0.83, 0.34)


def mat(name, color, metal=0.5, rough=0.3, emit=None, strength=0.0, alpha=1.0, transmission=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.05
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


M = {
    'panel': mat('M_Panel', (0.03, 0.036, 0.035), 0.55, 0.24, coat=0.6),
    'panel_mid': mat('M_PanelMid', (0.075, 0.085, 0.082), 0.6, 0.32, coat=0.4),
    'post': mat('M_Post', (0.018, 0.02, 0.02), 0.85, 0.3),
    'inner': mat('M_Inner', (0.008, 0.01, 0.01), 0.1, 0.8),
    'glass': mat('M_Glass', (0.3, 0.38, 0.35), 0.0, 0.04, alpha=0.3, transmission=0.9),
    'trim': mat('M_Trim', (0.045, 0.05, 0.05), 0.9, 0.18),
    'core': mat('M_Core', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 8.0),
    'ring': mat('M_Ring', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 6.0),
    'slit': mat('M_Slit', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 3.0),
    'cage': mat('M_Cage', (0.05, 0.058, 0.056), 0.75, 0.28),
}

PARTS = []


def faces_of(verts):
    vs = set(verts)
    return {f for v in vs for f in v.link_faces if all(x in vs for x in f.verts)}


def cube(bm, size, loc=(0, 0, 0), mi=0):
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector(loc), None, Vector(size)))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def cyl(bm, r, depth, loc, axis='X', mi=0, segs=20):
    rot = {'X': Euler((0, math.pi / 2, 0)), 'Y': Euler((math.pi / 2, 0, 0)), 'Z': Euler((0, 0, 0))}[axis]
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=depth,
                                matrix=Matrix.LocRotScale(Vector(loc), rot, None))
    for f in faces_of(ret['verts']):
        f.material_index = mi


def facing(fs, axis, sign=1):
    for f in fs:
        f.normal_update()
    return [f for f in fs if f.normal[axis] * sign > 0.9]


def obj(name, bm, mats, bevel=0.006, seg=SEG, angle=30):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    if bevel:
        b = ob.modifiers.new('Bevel', 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(angle)
        b.use_clamp_overlap = True
        b.harden_normals = True
        b.miter_outer = 'MITER_ARC'
        b.profile = 0.5
    for p in ob.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for mod in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)
    PARTS.append(ob)
    return ob


def place(ob, loc, rot_z=0.0):
    ob.location = loc
    ob.rotation_euler[2] = rot_z
    return ob


# Base: a plinth with a groove round it.
bm = bmesh.new()
fs = cube(bm, (W + 0.05, W + 0.05, 0.07))
for f in [f for f in fs if abs(f.normal.z) < 0.1]:
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.018, depth=-0.007)
base = place(obj('Base', bm, [M['trim']], 0.008), (0, 0, 0.035))

# Body panels. Local +X is the outward normal, Y the width, Z the height.
ROWS = [0.075, 0.64, 1.21, 1.78]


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
            z = -span / 2 + i * 0.032
            cube(bm, (0.014, lw, 0.011), (face_x + 0.002, 0, z), 1)
    if bolts:
        bx = w / 2 - 0.022
        bz = h / 2 - 0.022
        for sy in (-1, 1):
            for sz in (-1, 1):
                cyl(bm, 0.0085, 0.01, (depth / 2 + 0.003, sy * bx, sz * bz), 'X', 1, 24)
    return obj(name, bm, [material, M['trim']], 0.006, SEG)


panels = []
for face in range(4):
    ang = face * math.pi / 2
    n = Vector((math.cos(ang), math.sin(ang), 0))
    tan = Vector((-math.sin(ang), math.cos(ang), 0))
    inner_cuts = sorted(random.uniform(-0.3, 0.3) for _ in range(random.choice([2, 2, 3])))
    for r in range(len(ROWS) - 1):
        z0, z1 = ROWS[r], ROWS[r + 1]
        cuts = [-0.45] + [c + random.uniform(-0.04, 0.04) for c in inner_cuts] + [0.5]
        for c in range(len(cuts) - 1):
            a, b = cuts[c], cuts[c + 1]
            w, h = b - a - GAP, z1 - z0 - GAP
            if w < 0.07:
                continue
            proud = random.choice([0, 0, 0.012, 0.022])
            depth = T + proud
            centre = n * (W / 2 - T / 2 + proud) + tan * ((a + b) / 2)
            roll = random.random()
            kind = 'vent' if roll < 0.16 and w > 0.18 and h > 0.3 else 'recess' if roll < 0.55 else 'raised' if roll < 0.72 else 'split' if roll < 0.85 else 'plain'
            m = M['panel_mid'] if random.random() < 0.2 else M['panel']
            ob = panel(f'Panel_{len(panels):03d}', depth, w, h, kind, random.random() < 0.4 and w > 0.12, m)
            place(ob, (centre.x, centre.y, (z0 + z1) / 2), ang)
            panels.append(ob)

# Lit slits in framed windows on two faces, as in the Syrius render.
slits = []
for i, (face, off, z0, z1) in enumerate(((1, -0.3, 0.72, 1.12), (2, 0.18, 0.25, 0.55))):
    ang = face * math.pi / 2
    n = Vector((math.cos(ang), math.sin(ang), 0))
    tan = Vector((-math.sin(ang), math.cos(ang), 0))
    c = n * (W / 2 + 0.03) + tan * off
    bm = bmesh.new()
    cube(bm, (0.02, 0.024, z1 - z0))
    slit = place(obj(f'Slit_{i}', bm, [M['slit']], 0.004, 3), (c.x, c.y, (z0 + z1) / 2), ang)
    slits.append(slit)
    bm = bmesh.new()
    h = z1 - z0 + 0.05
    for sy, sz, dy, dz in ((0, 1, 0.075, 0.022), (0, -1, 0.075, 0.022), (1, 0, 0.022, h), (-1, 0, 0.022, h)):
        cube(bm, (0.026, dy, dz), (0, sy * 0.0265, sz * (h / 2 - 0.011)))
    frame = place(obj(f'SlitFrame_{i}', bm, [M['trim']], 0.004, 3), (c.x, c.y, (z0 + z1) / 2), ang)
    slits.append(frame)

# The body's panels meet corner to corner, pinwheel fashion, so the tower has
# no visible posts, as in the render; the list stays for the animation.
posts = []
for i in range(0):
    a = math.pi / 4 + i * math.pi / 2
    r = W / 2 * math.sqrt(2) - 0.06
    PH = 1.8 - 0.075
    bm = bmesh.new()
    cube(bm, (0.085, 0.085, PH))
    for z in (0.62, 1.2):
        cube(bm, (0.094, 0.094, 0.026), (0, 0, z - 0.075 - PH / 2), 1)
    posts.append(place(obj(f'Post_{i}', bm, [M['post'], M['trim']], 0.01, SEG), (math.cos(a) * r, math.sin(a) * r, 0.075 + PH / 2), a))

bm = bmesh.new()
cube(bm, (W - 0.1, W - 0.1, BODY))
inner = place(obj('Inner', bm, [M['inner']], 0), (0, 0, BODY / 2))

# The plate stack between the body and the crown.
plates = []
for i, z in enumerate((1.81, 1.87, 1.93, 1.99, 2.05)):
    s = W + (0.03 if i % 2 == 0 else -0.01)
    bm = bmesh.new()
    fs = cube(bm, (s, s, 0.044))
    if i % 2 == 0:
        for f in [f for f in fs if abs(f.normal.z) < 0.1]:
            bmesh.ops.inset_individual(bm, faces=[f], thickness=0.012, depth=-0.004)
        for k in range(4):
            ang = k * math.pi / 2
            n = Vector((math.cos(ang), math.sin(ang), 0))
            tan = Vector((-math.sin(ang), math.cos(ang), 0))
            for j in range(11):
                p = n * (s / 2 + 0.001) + tan * (-0.4 + j * 0.08)
                cyl(bm, 0.006, 0.006, (p.x, p.y, 0), 'X' if k % 2 == 0 else 'Y', 1, 24)
    plates.append(place(obj(f'Plate_{i}', bm, [M['panel_mid'] if i % 2 == 0 else M['panel'], M['trim']], 0.006, SEG), (0, 0, z)))

# Crown: glass and metal slabs round the core, irregular as in the render.
CROWN0, CROWN1 = BODY + 0.02, TOP - 0.06
crown = []
for face in range(4):
    ang = face * math.pi / 2
    n = Vector((math.cos(ang), math.sin(ang), 0))
    tan = Vector((-math.sin(ang), math.cos(ang), 0))
    cuts = [-0.44] + sorted(random.uniform(-0.3, 0.3) for _ in range(2)) + [0.44]
    for c in range(len(cuts) - 1):
        a, b = cuts[c], cuts[c + 1]
        w = b - a - GAP
        if w < 0.05:
            continue
        is_glass = (c + face) % 2 == 0
        proud = 0.0 if is_glass else random.choice([0.0, 0.015, 0.03])
        depth = 0.07 + proud
        h = CROWN1 - CROWN0 - (0.0 if is_glass else random.choice([0.0, 0.06]))
        centre = n * (W / 2 - depth / 2 + proud) + tan * ((a + b) / 2)
        bm = bmesh.new()
        fs = cube(bm, (depth, w, h))
        if not is_glass and w > 0.1:
            bmesh.ops.inset_individual(bm, faces=facing(fs, 0), thickness=min(0.025, w * 0.15), depth=-0.006)
        name = f'Glass_{len(crown):02d}' if is_glass else f'Crown_{len(crown):02d}'
        ob = obj(name, bm, [M['glass'] if is_glass else M['panel']], 0.005, SEG)
        crown.append(place(ob, (centre.x, centre.y, CROWN0 + h / 2), ang))

for i in range(4):
    a = math.pi / 4 + i * math.pi / 2
    r = W / 2 * math.sqrt(2) - 0.045
    bm = bmesh.new()
    fs = cube(bm, (0.1, 0.1, CROWN1 - CROWN0))
    for f in [f for f in fs if abs(f.normal.z) < 0.1]:
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.016, depth=-0.005)
    crown.append(place(obj(f'Crown_C{i}', bm, [M['panel_mid']], 0.006, SEG), (math.cos(a) * r, math.sin(a) * r, (CROWN0 + CROWN1) / 2), a))

bm = bmesh.new()
cube(bm, (W - 0.16, W - 0.16, CROWN1 - CROWN0 - 0.02))
glass = place(obj('Glass', bm, [M['glass']], 0.01, 3), (0, 0, (CROWN0 + CROWN1) / 2))

bm = bmesh.new()
cube(bm, (0.32, 0.32, 0.32))
core = place(obj('Core', bm, [M['core']], 0.045, 8), (0, 0, CROWN0 + 0.2))

# Lid: an outer frame, a sunk field, a raised square channel, and a window
# whose floor glows with the core.
bm = bmesh.new()
fs = cube(bm, (W - 0.02, W - 0.02, 0.06))
top = facing(fs, 2)[0]
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.08, depth=-0.012)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.16, depth=0.0)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.03, depth=0.01)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.15, depth=0.0)
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.012, depth=-0.03)
top.material_index = 1
lid = place(obj('Lid', bm, [M['panel'], M['core']], 0.005, SEG), (0, 0, TOP - 0.03))


def square_ring(name, outer, width, thick, z):
    bm = bmesh.new()
    o, i = outer / 2, outer / 2 - width
    q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ov = [bm.verts.new((x * o, y * o, zz)) for zz in (-thick / 2, thick / 2) for x, y in q]
    iv = [bm.verts.new((x * i, y * i, zz)) for zz in (-thick / 2, thick / 2) for x, y in q]
    for s in range(4):
        t = (s + 1) % 4
        bm.faces.new((ov[s + 4], ov[t + 4], iv[t + 4], iv[s + 4]))
        bm.faces.new((ov[t], ov[s], iv[s], iv[t]))
        bm.faces.new((ov[s], ov[t], ov[t + 4], ov[s + 4]))
        bm.faces.new((iv[t], iv[s], iv[s + 4], iv[t + 4]))
    return place(obj(name, bm, [M['ring']], 0.009, SEG), (0, 0, z))


rings = [square_ring(f'Ring_{i}', 1.5, 0.075, 0.04, z) for i, z in enumerate((1.84, 1.96, 2.08))]

# The Voronoi cage: a skin of flat struts hugging the tower, as in the Syrius
# clip. It stays at full size; three.js wipes it on from the bottom and
# dissolves it upward behind the landing panels, so it is not keyed here.
CW = W + 0.13


def voronoi(seeds, rect):
    cells = []
    for i, s in enumerate(seeds):
        cell = rect
        for j, o in enumerate(seeds):
            if i == j:
                continue
            mid = (s + o) / 2
            n = o - s
            out = []
            for k in range(len(cell)):
                a, b = cell[k], cell[(k + 1) % len(cell)]
                da, db = (a - mid).dot(n), (b - mid).dot(n)
                if da <= 0:
                    out.append(a)
                if (da <= 0) != (db <= 0):
                    out.append(a.lerp(b, da / (da - db)))
            cell = out
            if len(cell) < 3:
                break
        if len(cell) >= 3:
            cells.append(cell)
    return cells


def seeds_in(w, h, n, gap):
    pts = []
    tries = 0
    while len(pts) < n and tries < 5000:
        tries += 1
        p = Vector((random.uniform(-w / 2, w / 2), random.uniform(0, h)))
        if all((p - q).length > gap for q in pts):
            pts.append(p)
    return pts


bm = bmesh.new()
H = TOP + 0.02
rect = [Vector((-CW / 2, 0)), Vector((CW / 2, 0)), Vector((CW / 2, H)), Vector((-CW / 2, H))]
for face in range(4):
    ang = face * math.pi / 2
    n3 = Vector((math.cos(ang), math.sin(ang), 0))
    t3 = Vector((-math.sin(ang), math.cos(ang), 0))
    for cell in voronoi(seeds_in(CW, H, 26, 0.17), rect):
        bm.faces.new([bm.verts.new(n3 * CW / 2 + t3 * p.x + Vector((0, 0, p.y))) for p in cell])
toprect = [Vector((-CW / 2, -CW / 2)), Vector((CW / 2, -CW / 2)), Vector((CW / 2, CW / 2)), Vector((-CW / 2, CW / 2))]
tops = [Vector((random.uniform(-CW / 2, CW / 2), random.uniform(-CW / 2, CW / 2))) for _ in range(9)]
for cell in voronoi(tops, toprect):
    bm.faces.new([bm.verts.new((p.x, p.y, H)) for p in cell])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
cells = bm.faces[:]
bmesh.ops.inset_individual(bm, faces=cells, thickness=0.024, depth=0.0, use_even_offset=True)
bmesh.ops.delete(bm, geom=cells, context='FACES')
cage = obj('Cage', bm, [M['cage']], 0)
so = cage.modifiers.new('Solid', 'SOLIDIFY')
so.thickness = 0.03
so.offset = 0
bv = cage.modifiers.new('Bevel', 'BEVEL')
bv.width = 0.004
bv.segments = 3
bv.limit_method = 'ANGLE'
bv.harden_normals = True
bpy.context.view_layer.objects.active = cage
cage.select_set(True)
for mod in list(cage.modifiers):
    bpy.ops.object.modifier_apply(modifier=mod.name)
cage.select_set(False)

for ob in PARTS:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    ob.select_set(False)

tris = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in PARTS)


def key(ob, f, loc=None, rot=None, scl=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert('rotation_euler', frame=f)
    if scl is not None:
        ob.scale = scl if hasattr(scl, '__len__') else (scl, scl, scl)
        ob.keyframe_insert('scale', frame=f)


TINY = 0.0001

key(base, 1, scl=(TINY, TINY, TINY))
key(base, 16, scl=(1.06, 1.06, 1))
key(base, 24, scl=1)

home = core.location.copy()
key(core, 1, loc=(0, 0, 1.0), scl=TINY)
key(core, 14, scl=1.25)
key(core, 22, scl=1.0, loc=(0, 0, 1.05))
key(core, 120, loc=(0, 0, 1.15))
key(core, 150, loc=home)

for ob in panels + posts + slits:
    h = ob.location.copy()
    r0 = ob.rotation_euler.copy()
    d = Vector((h.x, h.y, 0)).normalized() if h.xy.length > 1e-3 else Vector((1, 0, 0))
    far = h + d * random.uniform(1.6, 2.6) + Vector((0, 0, random.uniform(0.6, 1.6)))
    start = 18 + int(min(h.z, BODY) / BODY * 55) + random.randint(0, 14)
    land = start + random.randint(32, 46)
    spin = Euler((random.uniform(-2.5, 2.5), random.uniform(-2.5, 2.5), r0.z + random.uniform(-3, 3)))
    key(ob, 1, loc=far, rot=spin, scl=TINY)
    key(ob, start, loc=far, rot=spin, scl=TINY)
    key(ob, start + 6, scl=0.7)
    key(ob, land - 6, loc=h + d * 0.05, rot=r0)
    key(ob, land, loc=h, scl=1.0)

key(inner, 1, scl=(TINY, TINY, TINY))
key(inner, 20, scl=(0.3, 0.3, 0.05))
key(inner, 70, scl=(1, 1, 1))


for i, ob in enumerate(plates):
    h = ob.location.copy()
    s = 98 + i * 6
    key(ob, 1, loc=h + Vector((0, 0, 0.9)), scl=TINY)
    key(ob, s, loc=h + Vector((0, 0, 0.9)), scl=TINY)
    key(ob, s + 5, scl=(1.15, 1.15, 1))
    key(ob, s + 18, loc=h, scl=1.0)

for i, ob in enumerate(crown):
    h = ob.location.copy()
    d = Vector((h.x, h.y, 0)).normalized()
    s = 118 + (i * 7) % 22
    key(ob, 1, loc=h + d * 0.7, scl=TINY)
    key(ob, s, loc=h + d * 0.7, scl=TINY)
    key(ob, s + 4, scl=(1, 1, 0.3))
    key(ob, s + 20, loc=h, scl=1.0)

key(glass, 1, scl=TINY)
key(glass, 118, scl=TINY)
key(glass, 120, scl=(1, 1, 0.05))
key(glass, 146, scl=1)

lh = lid.location.copy()
key(lid, 1, loc=lh + Vector((0, 0, 1.2)), scl=TINY)
key(lid, 146, loc=lh + Vector((0, 0, 1.2)), scl=TINY)
key(lid, 150, scl=0.9)
key(lid, 160, loc=lh - Vector((0, 0, 0.02)), scl=1.0)
key(lid, 166, loc=lh)

for i, rg in enumerate(rings):
    h = rg.location.copy()
    s = 150 + i * 9
    key(rg, 1, loc=h + Vector((0, 0, 1.4)), scl=TINY)
    key(rg, s, loc=h + Vector((0, 0, 1.4)), scl=TINY)
    key(rg, s + 4, scl=0.6)
    key(rg, s + 20, loc=h - Vector((0, 0, 0.06)), scl=1.08)
    key(rg, s + 30, loc=h, scl=1.0)

bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format='GLB',
    export_apply=True,
    export_yup=True,
    export_animations=True,
    export_animation_mode='SCENE',
    export_force_sampling=True,
    export_frame_range=True,
    export_extras=False,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16,
    export_draco_normal_quantization=12,
    export_draco_texcoord_quantization=12,
)
print('wrote', OUT, len(PARTS), 'parts', len(panels), 'panels', tris, 'triangles')

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (1, 1, 1, 1)
    bg.inputs['Strength'].default_value = 0.7
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 3.6
    scene.collection.objects.link(cam)
    cam.location = (6, -6, 6.6 + 1.2)
    cam.rotation_euler = (math.radians(54.7), 0, math.radians(45))
    scene.camera = cam
    for name, loc, e in (('Key', (4, -2, 6), 4.0), ('Fill', (-4, -3, 2), 1.2), ('Rim', (-2, 5, 4), 2.5)):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = e
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.view_settings.view_transform = 'AgX'
    for f in [int(x) for x in (argv[2].split(',') if len(argv) > 2 else ['200'])]:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(PREVIEW, f'f{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)
