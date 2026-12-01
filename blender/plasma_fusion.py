# A small tokamak: a ring of plasma held in a glass vessel by sixteen D-shaped
# field coils, a central solenoid and two field rings, on four legs. Plasma on
# Zenon comes from fusing QSR; the coils carry a QSR-blue stripe.
# blender -b --factory-startup --python blender/plasma_fusion.py -- <out.glb> [preview_dir] [frames]
#
# The torus axis is Blender Z; the page tilts the whole machine toward the
# camera so the ring reads from the front. Assembly: the legs and base ring
# rise from below, the solenoid rings come down one by one and the coils drop
# in one after another round the ring. A D-coil encircles the vessel, so the
# vessel cannot travel into them: the page sweeps the glass on round the ring
# instead, then lights the plasma the same way while the field rings close
# top and bottom and the strands turn.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plasma_common import *

OUT, PREVIEW, FRAMES = args('public/models/plasma-fusion.glb')
END = 96
scene = setup(END)
random.seed(3)

M = {
    'metal': mat('M_Metal', (0.03, 0.033, 0.033), 0.7, 0.3),
    'trim': mat('M_Trim', (0.3, 0.32, 0.32), 0.95, 0.2),
    'coil': mat('M_Coil', (0.05, 0.055, 0.055), 0.85, 0.28),
    'qsr': mat('M_Qsr', (0.0, 0.1, 0.5), 0.0, 0.4, (0.0, 0.38, 0.92), 3.0),
    'lit': mat('M_Lit', (0.0, 0.3, 0.15), 0.0, 0.4, (0.3, 0.94, 0.4), 4.0),
    'glass': mat('M_Glass', (0.1, 0.16, 0.13), 0.0, 0.03),
    'plasma': mat('M_Plasma', (0.3, 0.94, 0.4), 0.0, 0.4, (0.3, 0.94, 0.4), 4.0),
    'strand': mat('M_Strand', (0.5, 1.0, 0.5), 0.0, 0.4, (0.5, 1.0, 0.5), 5.0),
    'groove': mat('M_Groove', (0.004, 0.004, 0.004), 0.3, 0.7),
}
MATS = list(M.values())
MI = {k: i for i, k in enumerate(M)}

R0 = 0.9
RV = 0.3

# ---- base ring and legs ----
bm = bmesh.new()
ZB = -0.78
lathe(bm, [(0.95, ZB - 0.05), (1.32, ZB - 0.05), (1.34, ZB - 0.03), (1.34, ZB + 0.01), (1.32, ZB + 0.03), (0.95, ZB + 0.03), (0.93, ZB + 0.01),
           (0.93, ZB - 0.03), (0.95, ZB - 0.05)], 192, mis=[MI['metal'], MI['trim'], MI['lit'], MI['trim'], MI['metal'], MI['trim'], MI['metal'], MI['trim']])
for i in range(4):
    a = (i + 0.5) / 4 * TAU
    c = Vector((math.cos(a), math.sin(a), 0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(c * 1.14 + Vector((0, 0, ZB + 0.18)), Euler((0, 0, a)), Vector((0.16, 0.1, 0.34))))
    for f in faces_of(ret['verts']):
        f.material_index = MI['metal']
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(c * 1.14 + Vector((0, 0, ZB + 0.36)), Euler((0, 0, a)), Vector((0.22, 0.14, 0.03))))
    for f in faces_of(ret['verts']):
        f.material_index = MI['trim']
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
base = bevel(obj('Base', bm, MATS, sharp=40), 0.006, 3)

# ---- central solenoid: six stacked rings round a core ----
SOL = []
for i in range(6):
    z0 = -0.5 + i * (1.0 / 6)
    bm = bmesh.new()
    lathe(bm, [(0.1, z0 + 0.005), (0.26, z0 + 0.005), (0.27, z0 + 0.015), (0.27, z0 + 0.075), (0.255, z0 + 0.08), (0.255, z0 + 0.09), (0.27, z0 + 0.095),
               (0.27, z0 + 0.15), (0.26, z0 + 0.162), (0.1, z0 + 0.162), (0.1, z0 + 0.005)], 128,
          mis=[MI['coil'], MI['coil'], MI['coil'], MI['coil'], MI['qsr'] if i % 2 else MI['lit'], MI['coil'], MI['coil'], MI['coil'], MI['coil'], MI['trim']])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    SOL.append(bevel(obj(f'Solenoid_{i}', bm, MATS, sharp=40), 0.004, 3))
bm = bmesh.new()
lathe(bm, [(0.0, -0.6), (0.1, -0.6), (0.1, 0.6), (0.06, 0.66), (0.0, 0.66)], 64, mis=[MI['coil']] * 4)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
core = bevel(obj('Core', bm, MATS, sharp=40), 0.004, 2)

# ---- vessel: a glass torus, a little flattened like a real one ----
bm = bmesh.new()
prof = [(R0 + RV * math.cos(a) * 1.0, RV * 1.25 * math.sin(a)) for a in (i / 64 * TAU for i in range(65))]
lathe(bm, prof, 192, mi=MI['glass'])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
vessel = obj('Vessel', bm, MATS)

# ---- plasma: a bright core ring and helical strands round it ----
bm = bmesh.new()
prof = [(R0 + 0.15 * math.cos(a), 0.19 * math.sin(a)) for a in (i / 48 * TAU for i in range(49))]
lathe(bm, prof, 192, mi=MI['plasma'])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (0.0, 0.0)
plasma = obj('Plasma', bm, MATS)
bm = bmesh.new()
for s in range(6):
    ph = s / 6 * TAU
    pts = []
    n = 400
    for k in range(n + 1):
        t = k / n * TAU
        q = ph + t * 3.0
        rr = 0.2 + 0.02 * math.sin(t * 7 + s)
        pts.append(Vector(((R0 + rr * math.cos(q)) * math.cos(t), (R0 + rr * math.cos(q)) * math.sin(t), rr * 1.2 * math.sin(q))))
    tube(bm, pts, [0.0065] * (n + 1), sides=6, mi=MI['strand'], uv_along=[k / n for k in range(n + 1)], cap=False)
strands = obj('Strands', bm, MATS)

# ---- sixteen D-shaped coils ----
D = []
for k in range(60):
    a = -math.pi / 2 + k / 59 * math.pi
    D.append((0.5 + 0.86 * math.cos(a), 0.62 * math.sin(a)))
D = [(0.5, -0.62)] + D + [(0.5, 0.62)]
loop = D + [(0.5, z) for z in [0.62 - i * 0.124 for i in range(1, 10)]]
COILS = []
for c in range(16):
    a = c / 16 * TAU
    rot = Matrix.Rotation(a, 3, 'Z')
    bm = bmesh.new()
    pts = [rot @ Vector((r, 0, z)) for r, z in loop]
    # a rectangular section swept round the D: a box per segment, bevelled after
    for i in range(len(pts)):
        p0, p1 = pts[i], pts[(i + 1) % len(pts)]
        mid = (p0 + p1) / 2
        d = (p1 - p0)
        L = d.length
        if L < 1e-6:
            continue
        side = rot @ Vector((0, 1, 0))
        up = d.normalized().cross(side).normalized()
        m = Matrix((d.normalized(), side, up)).transposed().to_4x4()
        m.translation = mid
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((L + 0.012, 0.075, 0.055, 1)))
        for f in faces_of(ret['verts']):
            f.material_index = MI['coil']
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Translation((0, 0, 0.026)) @ Matrix.Diagonal((L + 0.012, 0.03, 0.01, 1)))
        for f in faces_of(ret['verts']):
            f.material_index = MI['qsr']
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)
    COILS.append((obj(f'Coil_{c:02d}', bm, MATS, sharp=40), a))

# ---- two poloidal field rings ----
PF = []
for s in (1, -1):
    bm = bmesh.new()
    z = s * 0.7
    lathe(bm, [(1.0, z - 0.04), (1.18, z - 0.04), (1.2, z - 0.02), (1.2, z + 0.02), (1.18, z + 0.04), (1.0, z + 0.04), (0.98, z + 0.02), (0.98, z - 0.02), (1.0, z - 0.04)], 192,
          mis=[MI['coil'], MI['coil'], MI['lit'], MI['coil'], MI['coil'], MI['coil'], MI['trim'], MI['coil']])
    for i in range(16):
        a = (i + 0.5) / 16 * TAU
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 1.09, math.sin(a) * 1.09, z + s * 0.045)), Euler((0, 0, a)), Vector((0.05, 0.03, 0.012))))
        for f in faces_of(ret['verts']):
            f.material_index = MI['trim']
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    PF.append((bevel(obj(f'Ring_{"T" if s > 0 else "B"}', bm, MATS, sharp=40), 0.004, 3), s))

for ob, _ in COILS:
    bevel(ob, 0.006, 2)

ALL = [base, core, vessel, plasma, strands] + SOL + [c for c, _ in COILS] + [r for r, _ in PF]
print('triangles', tris(ALL))


def fly(ob, f0, f1, off, over=0.02):
    h = ob.location.copy()
    key(ob, 1, loc=h + off)
    key(ob, f0, loc=h + off)
    key(ob, f1 - 5, loc=h - off.normalized() * over)
    key(ob, f1, loc=h)


fly(base, 1, 20, Vector((0, 0, -6.5)))
fly(core, 6, 24, Vector((0, 0, -6.5)), 0.0)
for i, s in enumerate(SOL):
    fly(s, 8 + i * 3, 24 + i * 3, Vector((0, 0, 6.0)), 0.01)
for c, (ob, a) in enumerate(COILS):
    f0 = 24 + c * 2
    fly(ob, f0, f0 + 18, Vector((0, 0, 6.0)), 0.015)
for ob, s in PF:
    fly(ob, 74, 92, Vector((0, 0, s * 7.0)), 0.015)
strands.rotation_mode = 'XYZ'
key(strands, 1, rot=Euler((0, 0, -1.2)))
key(strands, 66, rot=Euler((0, 0, -1.2)))
key(strands, END, rot=Euler((0, 0, 0)))

export(OUT)
print('wrote', OUT)
preview(scene, PREVIEW, FRAMES, END, cam_loc=(0, -7.5, 4.0), target=(0, 0, 0), lens=50)
