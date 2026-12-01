# The Sentry satellite: a relay craft for NoM's planned Sentries, and its
# assembly.
# blender -b --factory-startup --python blender/satellite.py -- public/models/satellite.glb
#
# A hexagonal bus in black blanket and radiator panels, ringed under its top
# deck by the green-blue-magenta band of the zenon.network art, with the ZN
# mark inlaid on its two front faces. Two wings of three panels each, every
# panel a frame of solar cells, ride on yokes from drive hubs on the bus's
# side faces. Under the bus hang the main engine and a high-gain dish turned
# down and forward to the network; on top sit the relay terminal (a gimballed
# telescope with a green lens), two star trackers, two whip antennas and a
# beacon. RCS pods sit on the lower corners.
#
# Everything is built in three.js axes (x right, y up, z toward the viewer)
# and turned into Blender's at the end of each part, so the GLB's front
# faces +Z. Rotations about three's y are Blender z; about x they agree.
#
# The assembly: the craft flies in stowed from behind and to the left, wings
# folded in a fan against its sides and the dish folded up in front. Once it
# stops, the yokes swing out and the panels unfold one after another, the dish
# swings down, the whips slide up out of their sleeves and the terminal turns
# to face the network.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from network_common import reset, mat, make, empty, key, export, triangles, lathe, paint, aurora, faces_of

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/satellite.glb'
random.seed(7)

scene = reset(200)
GREEN = (0.03, 0.85, 0.2)
M = {
    'hull': mat('M_Hull', (0.02, 0.022, 0.022), 0.6, 0.3, coat=0.8),
    'blanket': mat('M_Blanket', (0.012, 0.012, 0.013), 0.7, 0.45),
    'radiator': mat('M_Radiator', (0.55, 0.57, 0.57), 0.8, 0.3),
    'trim': mat('M_Trim', (0.25, 0.26, 0.26), 0.9, 0.22),
    'dark': mat('M_Dark', (0.005, 0.005, 0.005), 0.3, 0.7),
    'band': mat('M_Band', (1, 1, 1), 0.0, 0.5),
    'mark': mat('M_Mark', (0.0, 0.3, 0.08), 0.0, 0.4, GREEN, 1.0),
    'lens': mat('M_Lens', (0.0, 0.3, 0.08), 0.0, 0.4, GREEN, 2.0),
    'beacon': mat('M_Beacon', (0.0, 0.3, 0.08), 0.0, 0.4, GREEN, 2.0),
    'gold': mat('M_Gold', (0.75, 0.52, 0.18), 1.0, 0.28),
    'frame': mat('M_Frame', (0.42, 0.44, 0.45), 0.85, 0.3),
    'cell': mat('M_Cell', (0.02, 0.04, 0.12), 0.4, 0.2),
    'back': mat('M_PanelBack', (0.06, 0.065, 0.065), 0.5, 0.6),
    'strut': mat('M_Strut', (0.08, 0.085, 0.085), 0.7, 0.35),
    'dish': mat('M_Dish', (0.62, 0.64, 0.64), 0.4, 0.4),
    'nozzle': mat('M_Nozzle', (0.1, 0.1, 0.1), 0.9, 0.35),
    'engine': mat('M_Engine', (0.3, 0.3, 0.3), 0.0, 0.4, (1, 1, 1), 1.0),
}

# three.js axes to Blender's: (x, y, z) -> (x, -z, y).
A = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def T(x, y=0.0, z=0.0):
    """A three.js point as a Blender location."""
    if isinstance(x, Vector):
        x, y, z = x
    return Vector((x, -z, y))


def part(name, bm, mats, bevel=0.0, seg=2, angle=30, parent=None, origin=None, smooth=True, closed=True):
    """Turns a bmesh built in three.js axes into an object; origin (three.js)
    becomes the object's pivot. Closed parts get outward normals."""
    if closed:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if origin is not None:
        bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector(origin))
    bmesh.ops.transform(bm, matrix=A, verts=bm.verts)
    ob = make(name, bm, mats, bevel=bevel, seg=seg, angle=angle, parent=parent, smooth=smooth)
    if origin is not None:
        ob.location = T(Vector(origin))
    return ob


def box(bm, size, loc=(0, 0, 0), mi=0, rot=None):
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector(loc), rot, Vector(size)))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def strut(bm, a, b, r, mi=0, segs=10):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=d.length,
                                matrix=Matrix.LocRotScale((a + b) / 2, q, None))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def facing(fs, n, tol=0.9):
    n = Vector(n)
    for f in fs:
        f.normal_update()
    return [f for f in fs if f.normal.dot(n) > tol]


Y = Vector((0, 1, 0))
X = Vector((1, 0, 0))
Z = Vector((0, 0, 1))

craft = empty('Sentry')

# ---- The bus. A hexagon with a face on each side (+x, -x) and a corner to
# the front; side faces are framed and carry blanket, radiator or drive.
RB = 0.3
HB = 0.56
AP = RB * math.cos(math.pi / 6)
FACES = [i * 60 for i in range(6)]  # face normal angles from +x toward +z


def dirn(deg):
    a = math.radians(deg)
    return Vector((math.cos(a), 0, math.sin(a)))


def hexring(bm, r, y0, y1, mi=0):
    """A hexagonal prism with faces normal to dirn(FACES)."""
    lo, hi = [], []
    for k in range(6):
        d = dirn(30 + 60 * k) * r
        lo.append(bm.verts.new((d.x, y0, d.z)))
        hi.append(bm.verts.new((d.x, y1, d.z)))
    fs = [bm.faces.new(hi[::-1]), bm.faces.new(lo)]
    for k in range(6):
        fs.append(bm.faces.new((lo[k], lo[(k + 1) % 6], hi[(k + 1) % 6], hi[k])))
    bm.normal_update()
    mid = Vector((0, (y0 + y1) / 2, 0))
    for f in fs:
        f.material_index = mi
        if f.normal.dot(f.calc_center_median() - mid) < 0:
            f.normal_flip()
    bm.normal_update()
    return fs


bm = bmesh.new()
uv = bm.loops.layers.uv.verify()
fs = hexring(bm, RB, -HB / 2, HB / 2, 0)
for f in list(fs):
    n = f.normal
    if abs(n.y) > 0.5:
        continue
    ang = (math.degrees(math.atan2(n.z, n.x)) + 360) % 360
    r = bmesh.ops.inset_individual(bm, faces=[f], thickness=0.022, depth=0.0)
    r = bmesh.ops.inset_individual(bm, faces=[f], thickness=0.004, depth=-0.008)
    if 30 < ang < 150:
        # Blanket, quilted in a grid of shallow pillows.
        f.material_index = 1
        c = f.calc_center_median()
        t = n.cross(Y).normalized()
        w, h = 0.2, 0.4
        sub = bmesh.ops.subdivide_edges(bm, edges=list(f.edges), cuts=3, use_grid_fill=True)
        inner = [g for g in sub['geom_inner'] if isinstance(g, bmesh.types.BMFace)] or [f]
        for g in set(inner) | {f}:
            if g.is_valid:
                g.material_index = 1
        quilt = [g for g in bm.faces if g.material_index == 1 and g.normal.dot(n) > 0.99]
        bmesh.ops.inset_individual(bm, faces=quilt, thickness=0.005, depth=0.004)
    elif 210 < ang < 330:
        f.material_index = 2
    else:
        f.material_index = 0
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.03, depth=-0.004)
bus = part('Bus', bm, [M['hull'], M['blanket'], M['radiator'], M['trim']], bevel=0.004, seg=2, parent=craft)

# Radiator fins on the two back faces.
bm = bmesh.new()
for ang in (240, 300):
    n = dirn(ang)
    t = Y.cross(n).normalized()
    for k in range(9):
        off = (k - 4) * 0.026
        c = n * (AP - 0.008 + 0.006) + t * off
        q = Matrix((t, Y, n)).transposed().to_quaternion()
        box(bm, (0.006, HB - 0.07, 0.012), c, 0, q)
fins = part('Fins', bm, [M['radiator']], bevel=0.0015, seg=1, parent=craft)

# Decks: a top and a bottom plate with bolts round their rim, and the band.
bm = bmesh.new()
hexring(bm, RB + 0.022, HB / 2, HB / 2 + 0.035, 0)
hexring(bm, RB + 0.022, -HB / 2 - 0.035, -HB / 2, 0)
hexring(bm, RB + 0.008, HB / 2 - 0.012, HB / 2, 1)
for k in range(6):
    for s in (-1, 1):
        for u in (-0.35, 0.35):
            d = dirn(30 + 60 * k) * (RB - 0.012)
            e = dirn(30 + 60 * (k + 1)) * (RB - 0.012)
            p = d.lerp(e, 0.5 + u)
            y = HB / 2 + 0.035 if s > 0 else -HB / 2 - 0.035
            lathe(bm, [(0.0, 0.0), (0.009, 0.0), (0.009, 0.004), (0.006, 0.006), (0.0, 0.006)], 6, 1,
                  axis=Y * s, origin=Vector((p.x, y, p.z)))
decks = part('Decks', bm, [M['hull'], M['trim']], bevel=0.003, seg=2, parent=craft)

bm = bmesh.new()
hexring(bm, RB + 0.012, HB / 2 - 0.05, HB / 2 - 0.016, 0)
band = part('Band', bm, [M['band']], bevel=0.002, seg=2, parent=craft)
paint(band, lambda p: aurora(0.5 + p.x / (2.2 * RB) + p.y / (2.2 * RB)))

# The ZN mark, from the archive's zenon_network.svg (48 x 77 units), inlaid on
# the two front faces.
ZN_OUT = [(47.984, 0), (0, 0), (0, 9.434), (30.872, 9.434), (0, 28.627), (0, 39.297), (0, 77), (8.37, 77),
          (8.37, 52.862), (39.469, 77), (48, 77), (48, 29.928), (15.752, 29.928), (47.984, 9.304)]
ZN_HOLE = [(39.469, 39.297), (39.485, 64.459), (8.37, 39.33), (8.37, 39.298)]


def zn_mark(bm, centre, n, height, mi):
    t = Y.cross(n).normalized()
    s = height / 77.0
    q = Matrix((t, Y, n)).transposed()
    tmp = bmesh.new()
    vs_o = [tmp.verts.new(((x - 24) * s, (38.5 - y) * s, 0)) for x, y in ZN_OUT]
    vs_h = [tmp.verts.new(((x - 24) * s, (38.5 - y) * s, 0)) for x, y in ZN_HOLE]
    es = [tmp.edges.new((vs_o[i], vs_o[(i + 1) % len(vs_o)])) for i in range(len(vs_o))]
    es += [tmp.edges.new((vs_h[i], vs_h[(i + 1) % len(vs_h)])) for i in range(len(vs_h))]
    bmesh.ops.triangle_fill(tmp, use_beauty=True, use_dissolve=False, edges=es)
    # Drop the faces inside the hole.
    hx = [(x - 24) * s for x, _ in ZN_HOLE]
    hy = [(38.5 - y) * s for _, y in ZN_HOLE]

    def in_hole(p):
        inside = False
        for i in range(len(hx)):
            j = i - 1
            if (hy[i] > p.y) != (hy[j] > p.y) and p.x < (hx[j] - hx[i]) * (p.y - hy[i]) / (hy[j] - hy[i]) + hx[i]:
                inside = not inside
        return inside
    bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if in_hole(f.calc_center_median())], context='FACES')
    ext = bmesh.ops.extrude_face_region(tmp, geom=tmp.faces[:])
    bmesh.ops.translate(tmp, verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, 0.004))
    for f in tmp.faces:
        f.material_index = mi
    tmp.normal_update()
    me = bpy.data.meshes.new('tmp')
    tmp.to_mesh(me)
    tmp.free()
    me.transform(Matrix.LocRotScale(centre, q, None))
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


bm = bmesh.new()
for ang in (60, 120):
    n = dirn(ang)
    zn_mark(bm, n * (AP - 0.008 + 0.0035) + Y * 0.0, n, 0.23, 0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
mark = part('Mark', bm, [M['mark']], parent=craft, smooth=False)


# Longerons up the six corners, and bolts round every face's frame.
bm = bmesh.new()
for k in range(6):
    c = dirn(30 + 60 * k) * (RB + 0.002)
    strut(bm, c + Y * (-HB / 2), c + Y * (HB / 2), 0.012, 0, 12)
BOLT = [(0.0, 0.0), (0.0058, 0.0), (0.0058, 0.0028), (0.0042, 0.0042), (0.0, 0.0042)]
for ang in FACES:
    n = dirn(ang)
    t = Y.cross(n).normalized()
    hw, hh = RB / 2 - 0.011, HB / 2 - 0.011
    for u, v in ((-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1), (0, -1), (0, 1)):
        lathe(bm, BOLT, 6, 1, axis=n, origin=n * AP + t * u * hw + Y * v * hh)
frame_parts = part('Longerons', bm, [M['trim'], M['trim']], bevel=0.0012, seg=1, parent=craft)

# Avionics boxes on the side faces under the drive hubs, finned.
bm = bmesh.new()
for s in (-1, 1):
    n = X * s
    c = n * (AP - 0.008 + 0.018) + Y * (-0.15)
    box(bm, (0.036, 0.09, 0.15), c, 0)
    for k in range(6):
        box(bm, (0.01, 0.07, 0.004), c + n * 0.022 + Z * (-0.06 + k * 0.024), 1)
    for k in (-1, 1):
        lathe(bm, [(0.0, 0.0), (0.009, 0.0), (0.009, 0.012), (0.0, 0.012)], 12, 1, axis=-Y,
              origin=c + Y * -0.045 + Z * k * 0.04)
avionics = part('Avionics', bm, [M['hull'], M['trim']], bevel=0.002, seg=1, parent=craft)

# Drive hubs on the side faces, which the yokes turn on.
bm = bmesh.new()
for s in (-1, 1):
    lathe(bm, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.02), (0.05, 0.026), (0.05, 0.05), (0.035, 0.056), (0.035, 0.07),
               (0.0, 0.07)], 32, 0, axis=X * s, origin=Vector((s * (AP - 0.008), 0, 0)))
hubs = part('Hubs', bm, [M['trim']], bevel=0.002, seg=1, parent=craft)
HUB = AP - 0.008 + 0.07

# ---- Under the bus: the main engine and RCS pods.
bm = bmesh.new()
prof = [(0.0, -HB / 2 - 0.035), (0.075, -HB / 2 - 0.035), (0.06, -HB / 2 - 0.06), (0.032, -HB / 2 - 0.075),
        (0.034, -HB / 2 - 0.09), (0.05, -HB / 2 - 0.13), (0.075, -HB / 2 - 0.2), (0.082, -HB / 2 - 0.205),
        (0.076, -HB / 2 - 0.2), (0.046, -HB / 2 - 0.13), (0.028, -HB / 2 - 0.09), (0.0, -HB / 2 - 0.085)]
lathe(bm, prof, 48, 0, axis=Y)
for k in (1, 2, 4, 5):
    d = dirn(30 + 60 * k + 30)
    d = dirn(60 * k)
    c = dirn(30 + 60 * k) * (RB - 0.03) + Y * (-HB / 2 - 0.05)
    box(bm, (0.05, 0.03, 0.05), c, 1, Quaternion(Y, -math.radians(30 + 60 * k)))
    for nd in (dirn(30 + 60 * k), -Y, Y.cross(dirn(30 + 60 * k))):
        o = c + nd * 0.022
        lathe(bm, [(0.004, 0.0), (0.006, 0.0), (0.012, 0.022), (0.0105, 0.022), (0.0045, 0.004), (0.0, 0.004)], 12, 0,
              axis=nd, origin=o)
engine = part('Engine', bm, [M['nozzle'], M['hull']], bevel=0.0015, seg=1, parent=craft)
bm = bmesh.new()
lathe(bm, [(0.0, -HB / 2 - 0.09), (0.03, -HB / 2 - 0.095), (0.045, -HB / 2 - 0.13)], 32, 0, axis=Y)
engine_glow = part('EngineGlow', bm, [M['engine']], parent=craft, closed=False)


# The launch adapter ring round the engine, bolted.
bm = bmesh.new()
y0 = -HB / 2 - 0.035
lathe(bm, [(0.15, 0.0), (0.205, 0.0), (0.205, 0.016), (0.196, 0.026), (0.15, 0.026), (0.15, 0.0)], 72, 0, axis=-Y,
      origin=Y * y0)
for k in range(24):
    a = k * math.tau / 24
    lathe(bm, BOLT, 6, 1, axis=-Y, origin=Vector((math.cos(a) * 0.178, y0 - 0.026, math.sin(a) * 0.178)))
adapter = part('Adapter', bm, [M['hull'], M['trim']], bevel=0.0015, seg=1, parent=craft)

# ---- On the top deck.
TOPY = HB / 2 + 0.035
# Star trackers at the back corners: a box with a baffle tilted up and out.
bm = bmesh.new()
for ang in (225, 315):
    n = dirn(ang)
    c = n * 0.17 + Y * (TOPY + 0.03)
    box(bm, (0.06, 0.06, 0.06), c, 0, Quaternion(Y, -math.radians(ang)))
    ax = (n * 0.5 + Y).normalized()
    lathe(bm, [(0.0, 0.0), (0.022, 0.0), (0.022, 0.012), (0.03, 0.06), (0.026, 0.06), (0.018, 0.016), (0.0, 0.016)],
          24, 0, axis=ax, origin=c + Y * 0.02)
    lathe(bm, [(0.0, 0.017), (0.018, 0.017)], 24, 1, axis=ax, origin=c + Y * 0.02)
trackers = part('Trackers', bm, [M['hull'], M['dark']], bevel=0.003, seg=2, parent=craft)

# Whip sleeves at the back, and the whips, which slide up out of the bus.
WHIPS = [dirn(250) * 0.22, dirn(290) * 0.22]
bm = bmesh.new()
for p in WHIPS:
    lathe(bm, [(0.0, 0.0), (0.016, 0.0), (0.016, 0.02), (0.01, 0.026), (0.01, 0.075), (0.007, 0.08), (0.0, 0.08)],
          16, 0, axis=Y, origin=p + Y * TOPY)
sleeves = part('Sleeves', bm, [M['trim']], bevel=0.0015, seg=1, parent=craft)
whips = []
for i, p in enumerate(WHIPS):
    bm = bmesh.new()
    lathe(bm, [(0.0, -0.2), (0.0045, -0.2), (0.0045, 0.08), (0.0035, 0.3), (0.0085, 0.305), (0.0085, 0.315),
               (0.0, 0.32)], 12, 0, axis=Y, origin=p + Y * TOPY)
    whips.append(part(f'Whip_{i}', bm, [M['trim']], parent=craft, origin=p + Y * TOPY))

# Beacon on the front corner of the top deck.
bm = bmesh.new()
bc = dirn(90) * (RB - 0.03) + Y * TOPY
lathe(bm, [(0.0, 0.0), (0.016, 0.0), (0.016, 0.01), (0.0, 0.01)], 16, 0, axis=Y, origin=bc)
beacon_base = part('BeaconBase', bm, [M['trim']], parent=craft)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.011, matrix=Matrix.Translation(bc + Y * 0.016))
beacon = part('Beacon', bm, [M['beacon']], parent=craft)

# A GPS patch and a sun sensor on the top deck.
bm = bmesh.new()
gp = dirn(150) * 0.19 + Y * TOPY
lathe(bm, [(0.0, 0.0), (0.034, 0.0), (0.034, 0.006), (0.028, 0.01), (0.0, 0.01)], 32, 0, axis=Y, origin=gp)
ss = dirn(30) * 0.19 + Y * TOPY
box(bm, (0.05, 0.026, 0.04), ss + Y * 0.013, 0, Quaternion(Y, -math.radians(30)))
box(bm, (0.03, 0.004, 0.02), ss + Y * 0.027, 1, Quaternion(Y, -math.radians(30)))
sensors = part('Sensors', bm, [M['radiator'], M['dark']], bevel=0.0015, seg=1, parent=craft)

# The relay terminal: a turret, a fork and a telescope that tilts on it.
TUR = Y * TOPY
bm = bmesh.new()
lathe(bm, [(0.0, 0.0), (0.1, 0.0), (0.1, 0.012), (0.085, 0.022), (0.085, 0.04), (0.07, 0.048), (0.0, 0.048)], 48, 0,
      axis=Y, origin=TUR)
turret_base = part('TurretBase', bm, [M['hull']], bevel=0.002, seg=2, parent=craft)
bm = bmesh.new()
lathe(bm, [(0.0, 0.0), (0.062, 0.0), (0.062, 0.02), (0.0, 0.02)], 40, 0, axis=Y, origin=TUR + Y * 0.048)
for s in (-1, 1):
    box(bm, (0.016, 0.1, 0.05), TUR + Y * 0.11 + X * s * 0.068, 0)
    lathe(bm, [(0.0, 0.0), (0.022, 0.0), (0.022, 0.01), (0.0, 0.01)], 20, 1, axis=X * s,
          origin=TUR + Y * 0.13 + X * s * 0.076)
fork = part('Fork', bm, [M['hull'], M['trim']], bevel=0.002, seg=2, parent=craft, origin=TUR)
TEL = TUR + Y * 0.13
bm = bmesh.new()
prof = [(0.0, -0.07), (0.04, -0.07), (0.05, -0.06), (0.05, 0.07), (0.056, 0.075), (0.056, 0.1), (0.05, 0.1),
        (0.046, 0.085), (0.0, 0.085)]
lathe(bm, [(p[0], p[1], 0) for p in prof], 40, 0, axis=Z, origin=TEL)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    off = Vector((math.cos(a), math.sin(a), 0)) * 0.05
    box(bm, (0.012, 0.012, 0.09), TEL + off + Z * 0.0, 1, Quaternion(Z, a))
tele = part('Telescope', bm, [M['hull'], M['trim']], bevel=0.002, seg=2, parent=fork, origin=TEL)
tele.location = T(TEL - TUR)
bm = bmesh.new()
lathe(bm, [(0.0, 0.088), (0.03, 0.087), (0.046, 0.084)], 40, 0, axis=Z, origin=TEL)
lens = part('Lens', bm, [M['lens']], parent=tele, origin=TEL, closed=False)
lens.location = (0, 0, 0)

# ---- The dish: a paraboloid with a rolled rim, ribs behind, a feed on a
# tripod, a hub, and the arm it swings down on.
DISH_HINGE = Vector((0, -HB / 2 - 0.03, AP + 0.02))
AX = Vector((0, -0.62, 0.78)).normalized()
GIM = DISH_HINGE + Vector((0, -0.17, 0.12))
DR, DF = 0.25, 0.17
DD = DR * DR / (4 * DF)
VTX = GIM + AX * 0.05
bm = bmesh.new()
prof = []
N = 18
for i in range(N + 1):
    r = DR * i / N
    prof.append((r, r * r / (4 * DF), 0))
prof += [(DR + 0.006, DD + 0.002, 0), (DR + 0.008, DD - 0.006, 0)]
for i in range(N, -1, -1):
    r = DR * i / N
    prof.append((r, r * r / (4 * DF) - 0.01 - 0.006 * (1 - i / N), 0))
lathe(bm, prof, 64, 0, axis=AX, origin=VTX)
for f in bm.faces:
    if f.calc_center_median().dot(AX) - VTX.dot(AX) - 0.0 > 0 and len(f.verts) == 4:
        pass
dish_mats = [M['dish'], M['strut'], M['trim'], M['gold']]
u0 = AX.cross(X).normalized()
v0 = AX.cross(u0)
for k in range(12):
    a = k * math.tau / 12
    d = u0 * math.cos(a) + v0 * math.sin(a)
    pts = []
    for i in range(7):
        r = 0.03 + (DR - 0.04) * i / 6
        pts.append(VTX + d * r + AX * (r * r / (4 * DF) - 0.022))
    for p, q in zip(pts, pts[1:]):
        strut(bm, p, q, 0.005, 1, 6)
lathe(bm, [(0.0, -0.06), (0.05, -0.06), (0.06, -0.03), (0.06, -0.01), (0.0, -0.01)], 32, 1, axis=AX, origin=VTX)
FEED = VTX + AX * DF

# Panel seams on the dish face: two rings and twelve radial lines.
for rr in (0.09, 0.175):
    prof = []
    for i in range(9):
        th = math.pi * i / 8
        prof.append((rr + 0.0022 * math.cos(th), rr * rr / (4 * DF) + 0.0022 * math.sin(th) - 0.0004, 2))
    lathe(bm, prof, 96, 2, axis=AX, origin=VTX)
for k in range(12):
    a = k * math.tau / 12 + math.tau / 24
    d = u0 * math.cos(a) + v0 * math.sin(a)
    pts = [VTX + d * r + AX * (r * r / (4 * DF) + 0.0006) for r in [0.035 + (DR - 0.045) * i / 6 for i in range(7)]]
    for p, q in zip(pts, pts[1:]):
        strut(bm, p, q, 0.0016, 2, 6)
for k in range(3):
    a = k * math.tau / 3 + math.pi / 2
    d = u0 * math.cos(a) + v0 * math.sin(a)
    rim = VTX + d * (DR - 0.01) + AX * (DD - 0.004)
    strut(bm, rim, FEED - AX * 0.02, 0.0042, 2, 8)
lathe(bm, [(0.0, -0.05), (0.018, -0.05), (0.018, -0.02), (0.03, 0.0), (0.03, 0.006), (0.0, 0.006)], 24, 3, axis=-AX,
      origin=FEED + AX * 0.03)
strut(bm, DISH_HINGE, GIM, 0.014, 2, 12)
strut(bm, GIM - AX * 0.0, VTX - AX * 0.06, 0.02, 2, 12)
lathe(bm, [(0.0, -0.025), (0.026, -0.025), (0.026, 0.025), (0.0, 0.025)], 20, 2, axis=X, origin=DISH_HINGE)
dish = part('Dish', bm, dish_mats, bevel=0.0012, seg=1, angle=40, parent=craft, origin=DISH_HINGE)
bm = bmesh.new()
lathe(bm, [(0.0, 0.0), (0.016, 0.0)], 24, 0, axis=AX, origin=FEED + AX * 0.031 - AX * 0.0)
feed_glow = part('Feed', bm, [M['lens']], parent=dish, origin=DISH_HINGE, closed=False)
feed_glow.location = (0, 0, 0)
DISH_FEED = FEED

# ---- Wings. Each panel is a frame round a grid of cells; its pivot is its
# inner edge, where it hinges on the panel before it (or the yoke).
PW, PH, PT = 0.4, 0.66, 0.016
COLS, ROWS = 5, 9
YOKE = 0.2
GAP = 0.02


def panel_bm(s):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    x0 = s * (GAP / 2)
    cx = x0 + s * PW / 2
    fs = box(bm, (PW, PH, PT), (cx, 0, 0), 0)
    for f in facing(fs, -Z):
        f.material_index = 2
    F = 0.014
    for y in (-1, 1):
        box(bm, (PW, F, PT + 0.008), (cx, y * (PH / 2 - F / 2), 0), 0)
    for x in (-1, 1):
        box(bm, (F, PH - 2 * F, PT + 0.008), (cx + x * (PW / 2 - F / 2), 0, 0), 0)
    cw = (PW - 2 * F) / COLS
    ch = (PH - 2 * F) / ROWS
    for i in range(COLS):
        for j in range(ROWS):
            x = cx - PW / 2 + F + cw * (i + 0.5)
            y = -PH / 2 + F + ch * (j + 0.5)
            cf = box(bm, (cw - 0.004, ch - 0.004, 0.003), (x, y, PT / 2 + 0.0015), 1)
            for f in facing(cf, Z):
                for lp in f.loops:
                    p = lp.vert.co
                    lp[uvl].uv = (0.5 + (p.x - x) / (cw - 0.004) * s, 0.5 + (p.y - y) / (ch - 0.004))
    # Ribs across the back.
    for y in (-0.16, 0.0, 0.16):
        box(bm, (PW - 0.03, 0.012, 0.01), (cx, y, -PT / 2 - 0.005), 2)
    # Hinge knuckles at the inner edge.
    for y in (-1, 1):
        lathe(bm, [(0.0, -0.025), (0.009, -0.025), (0.009, 0.025), (0.0, 0.025)], 12, 3, axis=Y,
              origin=Vector((0, y * (PH / 2 - 0.06), 0)))
    return bm


def yoke_bm(s):
    bm = bmesh.new()
    tip = Vector((s * YOKE, 0, 0))
    for y in (-1, 1):
        strut(bm, Vector((0, 0, 0)), tip + Vector((0, y * (PH / 2 - 0.06), 0)), 0.008, 0, 10)
    strut(bm, tip + Vector((0, -(PH / 2 - 0.06), 0)), tip + Vector((0, PH / 2 - 0.06, 0)), 0.007, 0, 10)
    strut(bm, Vector((s * 0.02, 0, 0)), tip, 0.009, 0, 10)
    lathe(bm, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.03), (0.0, 0.03)], 20, 1, axis=X * s)
    return bm


DELTA = math.radians(9)
wings = []
for s in (-1, 1):
    side = 'R' if s > 0 else 'L'
    yk = part(f'Yoke_{side}', yoke_bm(s), [M['strut'], M['trim']], bevel=0.0015, seg=1, parent=craft)
    yk.location = T(s * HUB, 0, 0)
    chain = [yk]
    parent = yk
    for k in range(3):
        p = part(f'Panel_{side}{k}', panel_bm(s), [M['frame'], M['cell'], M['back'], M['strut']], bevel=0.0012, seg=1,
                 angle=40, parent=parent)
        p.location = T(s * (YOKE if k == 0 else PW + GAP), 0, 0)
        chain.append(p)
        parent = p
    # Stowed: the yoke folds forward, the panels fan back and forth beside the
    # bus, each a little further out. Angles are about three's y (Blender z),
    # mirrored for the left wing.
    stow = [-math.pi / 2, math.pi - DELTA, -(math.pi - 2 * DELTA), math.pi - 2 * DELTA]
    wings.append((s, chain, [a * s for a in stow]))

# ---- Assembly.
for ob in [o for o in bpy.data.objects if o.type == 'MESH' and o.data.users > 0]:
    ob.rotation_mode = 'XYZ'

ARRIVE = 40
start = T(-4.4, 2.1, -3.2)
for f in range(1, ARRIVE + 1):
    u = (f - 1) / (ARRIVE - 1)
    e = 1 - (1 - u) ** 2.2
    craft.location = start.lerp(Vector((0, 0, 0)), e)
    craft.rotation_euler = Euler((0.35 * (1 - e) ** 2, -0.5 * (1 - e) ** 2, 0.9 * (1 - e) ** 2))
    craft.keyframe_insert('location', frame=f)
    craft.keyframe_insert('rotation_euler', frame=f)


def swing(ob, axis, a0, a1, f0, f1, base=None):
    """A joint turning from a0 to a1 between frames f0 and f1, with a small
    overshoot as it latches."""
    base = Euler(base or (0, 0, 0))
    def at(a):
        e = base.copy()
        e[axis] = base[axis] + a
        return e
    ob.rotation_euler = at(a0)
    ob.keyframe_insert('rotation_euler', frame=1)
    ob.keyframe_insert('rotation_euler', frame=f0)
    n = f1 - f0
    for f in range(f0 + 1, f1 + 5):
        u = (f - f0) / n
        u = min(1.0, u)
        e = u * u * (3 - 2 * u)
        ob.rotation_euler = at(a0 + (a1 - a0) * e)
        ob.keyframe_insert('rotation_euler', frame=f)


DEPLOY = ARRIVE + 2
for s, chain, stow in wings:
    swing(chain[0], 2, stow[0], 0.0, DEPLOY, DEPLOY + 18)
    for k in range(1, 4):
        f0 = DEPLOY + 10 + (k - 1) * 12
        swing(chain[k], 2, stow[k], 0.0, f0, f0 + 20)
WINGS_DONE = DEPLOY + 10 + 2 * 12 + 24

# The dish folds up in front of the bus and swings down.
DISH_STOW = math.radians(-112)
swing(dish, 0, DISH_STOW, 0.0, DEPLOY + 6, DEPLOY + 34)

# The telescope looks back while stowed and turns to the front; it tilts down
# toward the network.
swing(fork, 2, math.pi, 0.0, DEPLOY + 30, DEPLOY + 58)
swing(tele, 0, math.radians(-70), math.radians(-28), DEPLOY + 44, DEPLOY + 66)

# Whips slide up out of their sleeves.
for i, w in enumerate(whips):
    home = w.location.copy()
    low = home + T(0, -0.24, 0)
    key(w, 1, loc=low)
    key(w, DEPLOY + 40 + i * 5, loc=low)
    for f in range(DEPLOY + 41 + i * 5, DEPLOY + 60 + i * 5):
        u = (f - DEPLOY - 40 - i * 5) / 18
        key(w, f, loc=low.lerp(home, 1 - (1 - min(1, u)) ** 3))

END = max(WINGS_DONE, DEPLOY + 66 + 4, DEPLOY + 65)
scene.frame_end = END
key(craft, END, loc=(0, 0, 0))

export(OUT, colors=True)
print('wrote', OUT, triangles(), 'triangles, END', END, 'arrive', ARRIVE, 'deploy', DEPLOY)
