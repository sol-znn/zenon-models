# A plasma globe: a sealed glass sphere on a turned base, an electrode in a
# wire cage at its centre and green filaments reaching from it to the glass.
# blender -b --factory-startup --python blender/plasma_lamp.py -- <out.glb> [preview_dir] [frames]
#
# The globe is one sealed unit, as on a real lamp: glass, stem, cage and
# electrode come down together onto the collar. The base rises from below
# first, then the collar comes down onto it. The filaments belong to the
# globe and are revealed from the electrode outward by the page while they
# turn a little; each is its own object with its origin at the centre, so the
# page can let it wander.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plasma_common import *

OUT, PREVIEW, FRAMES = args('public/models/plasma-lamp.glb')
END = 80
scene = setup(END)
random.seed(19)

M = {
    'base': mat('M_Base', (0.02, 0.022, 0.022), 0.6, 0.35),
    'trim': mat('M_Trim', (0.3, 0.32, 0.32), 0.95, 0.22),
    'band': mat('M_Band', (0.0, 0.3, 0.15), 0.0, 0.4, (0.3, 0.94, 0.4), 4.0),
    'rubber': mat('M_Rubber', (0.008, 0.008, 0.008), 0.0, 0.8),
    'glass': mat('M_Glass', (0.1, 0.16, 0.13), 0.0, 0.03),
    'stem': mat('M_Stem', (0.06, 0.065, 0.065), 0.85, 0.3),
    'insul': mat('M_Insul', (0.01, 0.03, 0.02), 0.0, 0.15),
    'cage': mat('M_Cage', (0.4, 0.42, 0.42), 0.95, 0.2),
    'core': mat('M_Core', (0.4, 1.0, 0.5), 0.0, 0.3, (0.4, 1.0, 0.5), 6.0),
    'fil': mat('M_Filament', (0.4, 1.0, 0.5), 0.0, 0.3, (0.4, 1.0, 0.5), 6.0),
    'glow': mat('M_FilGlow', (0.2, 0.9, 0.4), 0.0, 0.3, (0.2, 0.9, 0.4), 2.0),
}

R = 1.0
GT = 0.022
NECK = 0.34


def arc(rad, t0, t1, n):
    return [(rad * math.sin(t0 + (t1 - t0) * i / n), rad * math.cos(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]


# ---- Glass: a sphere with a neck at the bottom, a real wall ----
bm = bmesh.new()
to = math.pi - math.asin(NECK / R)
ti = math.pi - math.asin((NECK - GT) / (R - GT))
prof = arc(R, 0.0, to, 96) + [(NECK, -1.0), (NECK - GT, -1.0)] + list(reversed(arc(R - GT, 0.0, ti, 96)))
lathe(bm, prof, 160)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
glass = obj('Glass', bm, [M['glass']])

# ---- Collar: the ring the neck sits in ----
bm = bmesh.new()
lathe(bm, [(0.33, -0.93), (0.43, -0.93), (0.45, -0.95), (0.45, -0.99), (0.52, -1.0), (0.54, -1.03), (0.54, -1.1), (0.33, -1.1), (0.33, -0.93)], 160,
      mis=[1, 1, 1, 1, 1, 1, 1, 1])
for i in range(24):
    a = i / 24 * TAU
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 0.545, math.sin(a) * 0.545, -1.065)), Euler((0, 0, a)), Vector((0.012, 0.03, 0.05))))
    for f in faces_of(ret['verts']):
        f.material_index = 0
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
collar = bevel(obj('Collar', bm, [M['base'], M['trim']], sharp=40), 0.004, 3)

# ---- Base: turned body, knurled waist, lit groove, rubber foot, a dial ----
bm = bmesh.new()
BP = [(0.0, -1.1), (0.5, -1.1), (0.56, -1.13), (0.585, -1.17), (0.585, -1.185), (0.56, -1.19), (0.56, -1.3), (0.585, -1.305),
      (0.6, -1.32), (0.62, -1.335), (0.62, -1.36), (0.6, -1.365), (0.6, -1.385), (0.62, -1.39), (0.62, -1.41),
      (0.7, -1.49), (0.745, -1.525), (0.745, -1.545), (0.73, -1.55), (0.73, -1.6), (0.0, -1.6)]
mis = [0, 0, 1, 1, 1, 0, 1, 1, 0, 0, 2, 2, 2, 0, 0, 0, 1, 1, 3, 3]
lathe(bm, BP, 192, mis=mis)
for i in range(120):
    a = i / 120 * TAU
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 0.566, math.sin(a) * 0.566, -1.245)), Euler((0, 0, a)), Vector((0.016, 0.009, 0.1))))
    for f in faces_of(ret['verts']):
        f.material_index = 1
# a dial on the front of the flare, and a lit pip beside it
dial = Matrix.LocRotScale(Vector((0.0, -0.69, -1.452)), Euler((math.radians(90 - 41), 0, 0)), None)
ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.062, radius2=0.062, depth=0.03, matrix=dial)
for f in faces_of(ret['verts']):
    f.material_index = 0
dial2 = dial @ Matrix.Translation((0, 0, 0.04))
ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.045, radius2=0.04, depth=0.06, matrix=dial2)
for f in faces_of(ret['verts']):
    f.material_index = 1
for i in range(20):
    a = i / 20 * TAU
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=dial2 @ Matrix.LocRotScale(Vector((math.cos(a) * 0.045, math.sin(a) * 0.045, 0)), Euler((0, 0, a)), Vector((0.008, 0.008, 0.05))))
    for f in faces_of(ret['verts']):
        f.material_index = 1
ret = bmesh.ops.create_cube(bm, size=1.0, matrix=dial2 @ Matrix.LocRotScale(Vector((0, 0.022, 0.031)), None, Vector((0.007, 0.03, 0.006))))
for f in faces_of(ret['verts']):
    f.material_index = 2
for sx in (-1, 1):
    pip = Matrix.LocRotScale(Vector((sx * 0.16, -0.672, -1.455)), Euler((math.radians(90 - 41), 0, 0)), None)
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.014, radius2=0.012, depth=0.014, matrix=pip)
    for f in faces_of(ret['verts']):
        f.material_index = 2 if sx > 0 else 1
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
base = bevel(obj('Base', bm, [M['base'], M['trim'], M['band'], M['rubber']], sharp=40), 0.003, 3)

# ---- Stem: a rod from the neck to the electrode, with insulator discs ----
bm = bmesh.new()
SP = [(0.0, -1.0), (0.07, -1.0), (0.07, -0.97), (0.03, -0.95), (0.026, -0.3), (0.05, -0.2), (0.0, -0.17)]
lathe(bm, SP, 48, mis=[0, 0, 0, 0, 0, 0])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
for z in (-0.82, -0.68, -0.54):
    lathe(bm, [(0.0, z + 0.012), (0.075, z + 0.012), (0.085, z + 0.004), (0.085, z - 0.004), (0.075, z - 0.012), (0.0, z - 0.012)], 64, mi=1)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
stem = bevel(obj('Stem', bm, [M['stem'], M['insul']], sharp=40), 0.003, 2)

# ---- Electrode: a dimpled glowing ball inside a geodesic wire cage ----
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=5, radius=0.105)
for v in bm.verts:
    n = v.co.normalized()
    v.co = n * (0.105 + 0.006 * noise.noise(n * 9.0))
core = obj('Core', bm, [M['core']])
bm = bmesh.new()
ico = bmesh.new()
bmesh.ops.create_icosphere(ico, subdivisions=2, radius=0.165)
for e in ico.edges:
    a, b = e.verts[0].co, e.verts[1].co
    pts = [(a.lerp(b, t)).normalized() * 0.165 for t in (i / 6 for i in range(7))]
    tube(bm, pts, [0.0045] * 7, sides=8)
for v in ico.verts:
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.009, matrix=Matrix.Translation(v.co))
ico.free()
cage = obj('Cage', bm, [M['cage']])

# ---- Filaments ----
FIL = []
dirs = []
while len(dirs) < 17:
    d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    if d.z < -0.45 or any(d.angle(o) < 0.48 for o in dirs):
        continue
    dirs.append(d)
for i, d in enumerate(dirs):
    side = d.cross(Vector((0.3, 0.2, 1))).normalized()
    up = d.cross(side).normalized()
    end = (Matrix.Rotation(random.uniform(-0.25, 0.25), 3, up) @ Matrix.Rotation(random.uniform(-0.25, 0.25), 3, side) @ d).normalized()
    ph = random.uniform(0, 10)
    amp = random.uniform(0.03, 0.07)
    r0, r1 = 0.165, R - GT - 0.004
    n = 46

    def at(u, extra=Vector((0, 0, 0))):
        dirn = d.slerp(end, u) if hasattr(d, 'slerp') else (d.lerp(end, u)).normalized()
        dirn = dirn.normalized()
        rad = r0 + (r1 - r0) * u
        w = math.sin(u * math.pi)
        off = side * (math.sin(u * 4.4 + ph) * amp * w + noise.noise(Vector((u * 5, ph, 0))) * 0.006 * w)
        off += up * (math.cos(u * 3.6 + ph * 1.7) * amp * 0.8 * w + noise.noise(Vector((ph, u * 5, 1))) * 0.006 * w)
        p = dirn * rad + off + extra
        return p.normalized() * min(p.length, r1) if p.length > r1 else p

    us = [i2 / (n - 1) for i2 in range(n)]
    pts = [at(u) for u in us]
    ua = [(p.length - r0) / (r1 - r0) for p in pts]
    bm = bmesh.new()
    # a bright thread inside a soft sheath, thinning toward the glass
    tube(bm, pts, [0.0085 * (1 - u) + 0.0042 * u for u in us], sides=10, mi=0, uv_along=ua)
    tube(bm, pts, [0.03 * (1 - u) + 0.016 * u for u in us], sides=12, mi=1, uv_along=ua)
    # it frays into two branches near the glass
    fork = int(n * random.uniform(0.6, 0.75))
    tips = [pts[-1]]
    for b in range(2):
        a = b * math.pi + random.uniform(-0.8, 0.8)
        spread = (side * math.cos(a) + up * math.sin(a)) * random.uniform(0.07, 0.15)
        bp = [pts[fork]]
        for k in range(1, 17):
            u = k / 16
            q = pts[fork].lerp(pts[-1] + spread, u) + (side * math.sin(u * 3.5 + b * 2) + up * math.cos(u * 3 + b)) * 0.006 * math.sin(u * math.pi)
            bp.append(q.normalized() * min(q.length, r1))
        bp[-1] = bp[-1].normalized() * r1
        ub = [(p.length - r0) / (r1 - r0) for p in bp]
        tube(bm, bp, [0.0045 * (1 - 0.5 * k / 16) for k in range(17)], sides=8, mi=0, uv_along=ub)
        tube(bm, bp, [0.016 * (1 - 0.3 * k / 16) for k in range(17)], sides=10, mi=1, uv_along=ub)
        tips.append(bp[-1])
    ob = obj(f'Filament_{i:02d}', bm, [M['fil'], M['glow']])
    FIL.append((ob, d))

ALL = [glass, collar, base, stem, core, cage] + [f for f, _ in FIL]
print('triangles', tris(ALL))

# ---- Assembly ----
def fly(ob, f0, f1, off, over=0.02):
    h = ob.location.copy()
    key(ob, 1, loc=h + off)
    key(ob, f0, loc=h + off)
    key(ob, f1 - 6, loc=h - off.normalized() * over)
    key(ob, f1, loc=h)


fly(base, 1, 22, Vector((0, 0, -4.2)))
fly(collar, 10, 30, Vector((0, 0, 4.4)), 0.015)
for ob in [glass, stem, core, cage] + [f for f, _ in FIL]:
    fly(ob, 24, 52, Vector((0, 0, 4.6)), 0.015)
for ob, d in FIL:
    axis = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    turn = random.uniform(0.12, 0.22)
    ob.rotation_mode = 'QUATERNION'
    q0 = Matrix.Rotation(-turn, 4, axis).to_quaternion()
    ob.rotation_quaternion = q0
    ob.keyframe_insert('rotation_quaternion', frame=1)
    ob.keyframe_insert('rotation_quaternion', frame=52)
    ob.rotation_quaternion = (1, 0, 0, 0)
    ob.keyframe_insert('rotation_quaternion', frame=END)

export(OUT)
print('wrote', OUT)
preview(scene, PREVIEW, FRAMES, END, cam_loc=(0, -8.0, 0.4), target=(0, 0, -0.3), lens=50)
