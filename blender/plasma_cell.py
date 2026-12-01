# A plasma cell: a glass canister between two machined caps, four rails, and a
# stack of twelve plates on a centre rod that light from the bottom as it
# charges. Plasma on Zenon is used up by transactions and recharges; the page
# runs the stack down a little and back up while it rests.
# blender -b --factory-startup --python blender/plasma_cell.py -- <out.glb> [preview_dir] [frames]
#
# Assembly: the bottom cap rises from below, the rod comes down, the plates
# drop in one by one from above, the glass slides down over them, the rails
# slide down along their length, the top cap lands and the terminal rises
# out of it.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plasma_common import *

OUT, PREVIEW, FRAMES = args('public/models/plasma-cell.glb')
END = 112
scene = setup(END)
random.seed(5)

M = {
    'cap': mat('M_Cap', (0.03, 0.033, 0.033), 0.7, 0.3),
    'trim': mat('M_Trim', (0.3, 0.32, 0.32), 0.95, 0.2),
    'groove': mat('M_Groove', (0.004, 0.004, 0.004), 0.3, 0.7),
    'lit': mat('M_Lit', (0.0, 0.3, 0.15), 0.0, 0.4, (0.3, 0.94, 0.4), 4.0),
    'glass': mat('M_Glass', (0.1, 0.16, 0.13), 0.0, 0.03),
    'rail': mat('M_Rail', (0.05, 0.055, 0.055), 0.8, 0.32),
    'plate': mat('M_Plate', (0.3, 0.9, 0.4), 0.0, 0.4, (0.3, 0.94, 0.4), 3.0),
    'prim': mat('M_PlateRim', (0.05, 0.055, 0.055), 0.9, 0.25),
    'rod': mat('M_Rod', (0.25, 0.27, 0.27), 0.95, 0.2),
}
MATS = list(M.values())
MI = {k: i for i, k in enumerate(M)}

H = 0.86
RG = 0.43


def cap(name, top):
    s = 1 if top else -1
    bm = bmesh.new()
    # (r, z) for the bottom cap, mirrored for the top; z from the glass outward
    P = [(0.0, H - 0.02), (0.4, H - 0.02), (0.4, H), (0.45, H), (0.47, H + 0.02), (0.56, H + 0.03), (0.58, H + 0.05),
         (0.58, H + 0.09), (0.565, H + 0.095), (0.565, H + 0.115), (0.58, H + 0.12), (0.58, H + 0.17),
         (0.565, H + 0.175), (0.565, H + 0.195), (0.58, H + 0.2), (0.58, H + 0.25), (0.56, H + 0.28),
         (0.5, H + 0.3), (0.32, H + 0.3), (0.3, H + 0.32), (0.0, H + 0.32)]
    mis = [MI['cap']] * 6 + [MI['cap'], MI['groove'], MI['groove'], MI['groove'], MI['cap'], MI['lit'], MI['lit'], MI['lit'],
                             MI['cap'], MI['cap'], MI['cap'], MI['cap'], MI['trim'], MI['trim']]
    prof = [(r, s * z) for r, z in P]
    if not top:
        prof = list(reversed(prof))
        mis = list(reversed(mis))
    lathe(bm, prof, 160, mis=mis)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    # bolts on the shoulder, between the rails
    for i in range(8):
        a = (i + 0.5) / 8 * TAU
        c = Vector((math.cos(a) * 0.515, math.sin(a) * 0.515, s * (H + 0.032)))
        ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.026, radius2=0.026, depth=0.022, matrix=Matrix.LocRotScale(c + Vector((0, 0, s * 0.011)), Euler((0, 0, a)), None))
        for f in faces_of(ret['verts']):
            f.material_index = MI['trim']
    # grip flutes round the outside
    for i in range(48):
        a = i / 48 * TAU
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 0.582, math.sin(a) * 0.582, s * (H + 0.22))), Euler((0, 0, a)), Vector((0.012, 0.02, 0.04))))
        for f in faces_of(ret['verts']):
            f.material_index = MI['trim']
    ob = obj(name, bm, MATS, sharp=40)
    return bevel(ob, 0.004, 3)


bottom = cap('CapBottom', False)
topcap = cap('CapTop', True)

# ---- terminal: rises out of the top cap at the end ----
bm = bmesh.new()
T = H + 0.32
lathe(bm, [(0.0, T - 0.08), (0.16, T - 0.08), (0.16, T + 0.04), (0.2, T + 0.06), (0.2, T + 0.09), (0.15, T + 0.1), (0.15, T + 0.12),
           (0.17, T + 0.125), (0.17, T + 0.14), (0.11, T + 0.15), (0.11, T + 0.21), (0.09, T + 0.23), (0.0, T + 0.23)], 96,
      mis=[MI['cap'], MI['cap'], MI['cap'], MI['cap'], MI['cap'], MI['groove'], MI['lit'], MI['lit'], MI['trim'], MI['trim'], MI['trim'], MI['trim']])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
terminal = bevel(obj('Terminal', bm, MATS, sharp=40), 0.004, 3)

# ---- glass ----
bm = bmesh.new()
lathe(bm, [(RG, -H - 0.01), (RG, H + 0.01), (RG - 0.02, H + 0.01), (RG - 0.02, -H - 0.01), (RG, -H - 0.01)], 160, mi=MI['glass'])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
glass = obj('Glass', bm, MATS)

# ---- rod ----
bm = bmesh.new()
lathe(bm, [(0.0, -H), (0.045, -H), (0.045, H), (0.0, H)], 48, mi=MI['rod'])
for z in (-H + 0.04, H - 0.04):
    lathe(bm, [(0.0, z - 0.03), (0.08, z - 0.03), (0.08, z + 0.03), (0.0, z + 0.03)], 48, mi=MI['trim'])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
rod = bevel(obj('Rod', bm, MATS, sharp=40), 0.003, 2)

# ---- plates: a lit disc in a dark rim, with radial ribs ----
PLATES = []
NP = 12
for i in range(NP):
    z = -H + 0.13 + i * (2 * H - 0.26) / (NP - 1)
    bm = bmesh.new()
    # a dark hub with spokes, and a lit band round its edge between two flanges
    lathe(bm, [(0.05, z - 0.016), (0.3, z - 0.016), (0.3, z + 0.016), (0.05, z + 0.016), (0.05, z - 0.016)], 128, mi=MI['prim'])
    lathe(bm, [(0.295, z - 0.021), (0.362, z - 0.021), (0.368, z - 0.015), (0.368, z + 0.015), (0.362, z + 0.021), (0.295, z + 0.021), (0.295, z - 0.021)], 128, mi=MI['plate'])
    for dz in (-0.027, 0.027):
        lathe(bm, [(0.285, z + dz - 0.006), (0.385, z + dz - 0.006), (0.385, z + dz + 0.006), (0.285, z + dz + 0.006), (0.285, z + dz - 0.006)], 128, mi=MI['prim'])
    for k in range(12):
        a = k / 12 * TAU
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, z)), Euler((0, 0, a)), Vector((0.24, 0.014, 0.05))))
        for f in faces_of(ret['verts']):
            f.material_index = MI['prim']
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    ob = bevel(obj(f'Plate_{i:02d}', bm, MATS, sharp=40), 0.003, 2)
    PLATES.append(ob)

# ---- rails at the four diagonals, with slots ----
RAILS = []
for i in range(4):
    a = (i + 0.5) / 4 * TAU
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 0.49, math.sin(a) * 0.49, 0)), Euler((0, 0, a)), Vector((0.08, 0.1, 2 * H + 0.06))))
    for f in faces_of(ret['verts']):
        f.material_index = MI['rail']
    for k in range(7):
        z = -0.6 + k * 0.2
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((math.cos(a) * 0.531, math.sin(a) * 0.531, z)), Euler((0, 0, a)), Vector((0.006, 0.05, 0.12))))
        for f in faces_of(ret['verts']):
            f.material_index = MI['lit'] if k % 3 == 1 else MI['groove']
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    RAILS.append((bevel(obj(f'Rail_{i}', bm, MATS, sharp=40), 0.006, 3), a))

ALL = [bottom, topcap, terminal, glass, rod] + PLATES + [r for r, _ in RAILS]
print('triangles', tris(ALL))


def fly(ob, f0, f1, off, over=0.02):
    h = ob.location.copy()
    key(ob, 1, loc=h + off)
    key(ob, f0, loc=h + off)
    key(ob, f1 - 5, loc=h - off.normalized() * over)
    key(ob, f1, loc=h)


fly(bottom, 1, 20, Vector((0, 0, -4.2)))
fly(rod, 10, 30, Vector((0, 0, 4.4)), 0.0)
for i, p in enumerate(PLATES):
    fly(p, 18 + i * 3, 34 + i * 3, Vector((0, 0, 4.6)), 0.012)
fly(glass, 48, 68, Vector((0, 0, 4.6)), 0.0)
for r, a in RAILS:
    fly(r, 52 + RAILS.index((r, a)) * 3, 72 + RAILS.index((r, a)) * 3, Vector((0, 0, 4.6)), 0.015)
fly(topcap, 66, 86, Vector((0, 0, 4.2)), 0.015)
# the terminal rides down inside the top cap, then rises out of it
terminal.parent = topcap
key(terminal, 1, loc=Vector((0, 0, -0.24)))
key(terminal, 88, loc=Vector((0, 0, -0.24)))
key(terminal, 106, loc=Vector((0, 0, 0.012)))
key(terminal, END, loc=Vector((0, 0, 0)))
export(OUT)
print('wrote', OUT)
preview(scene, PREVIEW, FRAMES, END, cam_loc=(0, -8.0, 0.6), target=(0, 0, 0), lens=50)
