# A ball of plasma after the community image public/refs/plasma/plasma-orb.jpg
# (the archive's 1386669696_rigel-4133178599.jpg), in plasma green: a
# turbulent surface of bright veins over dark cells, a bright limb, a fringe
# of small loops all round and a few taller ones on top.
# blender -b --factory-startup --python blender/plasma_orb.py -- <out.glb> [preview_dir] [frames]
#
# Measured on the reference (1500 x 844): the ball is 618 px across, centred
# at (752, 432); the fringe stands about 5 % of the radius off the limb and the
# tallest loops at the top about 12 %. The vein network repeats roughly ten
# times across the face, with a few darker hollows.
#
# The surface carries the coarse pattern in geometry and UVs: veins stand
# 1.2 % proud and u is the vein's brightness, v the darkness of the hollows.
# The fine veins are too small for vertices and are drawn per fragment by the
# page, which also ignites the surface from one point and spreads it over
# the ball, veins first. The fringe loops carry their height above the
# surface in u, so the page can raise them out of it.
# Five streams spiral in from off frame to that point before it lights; they
# are drawn on and then off along their length (u, from the far end).
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plasma_common import *

OUT, PREVIEW, FRAMES = args('public/models/plasma-orb.glb')
END = 88
scene = setup(END)
random.seed(7)

M = {
    'surf': mat('M_Surface', (0.0, 0.2, 0.12), 0.0, 0.5, (0.3, 0.9, 0.4), 2.0),
    'veil': mat('M_Veil', (0.3, 0.9, 0.4), 0.0, 0.5, (0.3, 0.9, 0.4), 2.0),
    'wisp': mat('M_Wisp', (0.5, 1.0, 0.5), 0.0, 0.5, (0.5, 1.0, 0.5), 4.0),
    'stream': mat('M_Stream', (0.5, 1.0, 0.5), 0.0, 0.5, (0.5, 1.0, 0.5), 4.0),
}

orb = bpy.data.objects.new('Orb', None)
scene.collection.objects.link(orb)


def ridge(p, f, seed):
    n = noise.noise(p * f + Vector((seed, seed * 1.7, seed * 0.3)), noise_basis='PERLIN_ORIGINAL')
    return (1.0 - min(1.0, abs(n) * 2.2)) ** 3


def warp(p, seed):
    return p + Vector((noise.noise(p * 2.2 + Vector((seed, 0, 0))), noise.noise(p * 2.2 + Vector((0, seed, 0))), noise.noise(p * 2.2 + Vector((0, 0, seed))))) * 0.35


def surface(name, radius, subdiv, seed, relief, freq):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    val = {}
    for v in bm.verts:
        n = v.co.normalized()
        q = warp(n, seed)
        vein = max(ridge(q, freq, seed), 0.75 * ridge(q, freq * 2.3, seed + 5.1), 0.45 * ridge(q, freq * 5.1, seed + 9.3))
        hollow = max(0.0, min(1.0, (noise.noise(n * 1.6 + Vector((seed, 2, 3))) - 0.12) * 2.4))
        val[v] = (vein, hollow)
        v.co = n * (radius + relief * vein - relief * 0.8 * hollow)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = val[l.vert]
    return obj(name, bm, [M['surf' if name == 'Surface' else 'veil']], parent=orb)


surf = surface('Surface', 1.0, 8, 3.0, 0.012, 2.6)
veil = surface('Veil', 1.022, 7, 11.0, 0.0, 1.9)

# ---- the fringe: small loops all over, and a few tall ones near the top ----
bm = bmesh.new()
loops = []
for i in range(700):
    p = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    loops.append((p, random.uniform(0.03, 0.09), random.uniform(0.012, 0.05), random.uniform(0.0018, 0.0032)))
for i in range(7):
    a = random.uniform(-0.6, 0.6)
    p = Vector((math.sin(a) * 0.5, random.uniform(-0.4, 0.1), 1.0)).normalized()
    loops.append((p, random.uniform(0.12, 0.22), random.uniform(0.08, 0.13), 0.0045))
for p, L, h, r in loops:
    t = p.cross(Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1)))).normalized()
    ax = p.cross(t).normalized()
    pts, us = [], []
    n = 14
    for k in range(n + 1):
        u = k / n
        a = (u - 0.5) * L
        base = Matrix.Rotation(a, 3, ax) @ p
        lift = h * math.sin(u * math.pi) * (1 + 0.25 * math.sin(u * 9 + L * 40))
        side = ax * 0.012 * math.sin(u * 7 + h * 50)
        q = base * (0.998 + lift) + side
        pts.append(q)
        us.append(min(1.0, (q.length - 0.998) / 0.14))
    rad = [r * (0.55 + 0.45 * math.sin(k / n * math.pi)) for k in range(n + 1)]
    tube(bm, pts, rad, sides=6, uv_along=us)
wisps = obj('Wisps', bm, [M['wisp']], parent=orb)

# ---- streams: spirals from off frame to the ignition point ----
IGN = Vector((-0.45, -0.70, 0.55)).normalized()
e1 = IGN.cross(Vector((0, 0, 1))).normalized()
e2 = IGN.cross(e1).normalized()
streams = []
for i in range(5):
    th0 = i / 5 * TAU + random.uniform(-0.3, 0.3)
    turns = random.uniform(1.4, 2.0)
    pts, us = [], []
    n = 120
    for k in range(n + 1):
        s = k / n
        rad = 1.0 + 3.2 * (1 - s) ** 1.6
        phi = 1.15 * (1 - s) ** 1.2
        th = th0 + turns * (1 - s) ** 1.3
        d = (IGN * math.cos(phi) + (e1 * math.cos(th) + e2 * math.sin(th)) * math.sin(phi)).normalized()
        pts.append(d * rad)
        us.append(s)
    bm = bmesh.new()
    tube(bm, pts, [0.004 + 0.022 * (1 - s) ** 0.7 * s ** 0.2 for s in us], sides=10, uv_along=us)
    streams.append(obj(f'Stream_{i}', bm, [M['stream']]))

ALL = [surf, veil, wisps] + streams
print('triangles', tris(ALL))

# ---- Assembly: the ball turns a little while it lights; the page does the rest ----
orb.rotation_mode = 'XYZ'
key(orb, 1, rot=Euler((0, 0, -0.5)))
key(orb, 36, rot=Euler((0, 0, 0)))
key(orb, END, rot=Euler((0, 0, 0.4)))
for i, s in enumerate(streams):
    s.rotation_mode = 'XYZ'
    key(s, 1, rot=Euler((0, 0, 0.35)))
    key(s, 36, rot=Euler((0, 0, 0)))

export(OUT)
print('wrote', OUT)
preview(scene, PREVIEW, FRAMES, END, cam_loc=(0, -7.0, 0), target=(0, 0, 0), lens=50)
