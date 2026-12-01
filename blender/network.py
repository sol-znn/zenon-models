# The Network: a tiled globe carrying Pillars, Sentinels and Sentries, with
# the links between them, and its assembly.
# blender -b --factory-startup --python blender/network.py -- public/models/network.glb
#
# The globe is a Goldberg tiling (the dual of an icosphere, 12 pentagons and
# 150 hexagons), each tile a bevelled plate with a lit seam. The Pillars stand
# on the twelve pentagons, as towers from the zenon.network art
# (public/refs/zenon-network/network.png): a plinth with a green well, three
# stages ringed by the green-blue-magenta band, two glass plates over the cap.
# Sentinels are dark spheres with a lit eye, Sentries the green cluster round
# an aurora orb, both on sockets in hexagon tiles. Links are arcs: the
# Pillars' backbone along the icosahedron's edges, each Sentinel to its
# nearest Pillar and Sentinel, each Sentry to its nearest Sentinel.
#
# The assembly: a wipe spreads over the globe from the front (the page runs
# it, WIPE_* below), each tile pushes out of the core once the wipe has
# passed it, the nodes rise out of their sockets, and the links draw on from
# the first Pillar outward, each once both its ends stand.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from network_common import (reset, mat, cube, cyl, facing, make, instance, empty, Tube, key, ease_out,
                            export, triangles, lathe, paint, aurora, faces_of)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/network.glb'
random.seed(69)

scene = reset(200)
GREEN = (0.03, 0.85, 0.2)
M = {
    'core': mat('M_Core', (0.01, 0.012, 0.012), 0.4, 0.6),
    'tile': mat('M_Tile', (0.03, 0.034, 0.034), 0.6, 0.35, coat=0.6),
    'seam': mat('M_Seam', (0.0, 0.2, 0.06), 0.0, 0.5, GREEN, 1.0),
    'trim': mat('M_Trim', (0.12, 0.13, 0.13), 0.9, 0.22),
    'socket': mat('M_Socket', (0.004, 0.005, 0.005), 0.2, 0.8),
    'body': mat('M_Body', (0.02, 0.022, 0.022), 0.5, 0.25, coat=1.0),
    'band': mat('M_Band', (1, 1, 1), 0.0, 0.5),
    'well': mat('M_Well', (0.0, 0.3, 0.08), 0.0, 0.4, GREEN, 2.0),
    'glass': mat('M_Glass', (0.5, 0.65, 0.58), 0.0, 0.1),
    'lens': mat('M_Lens', (0.0, 0.3, 0.08), 0.0, 0.4, GREEN, 2.0),
    'orb': mat('M_Orb', (0.0, 0.5, 0.12), 0.1, 0.35, GREEN, 0.6),
    'aurora': mat('M_Aurora', (1, 1, 1), 0.1, 0.3),
    'linkmain': mat('M_LinkMain', (0.2, 0.9, 0.5), 0.0, 0.5, GREEN, 1.0),
    'link': mat('M_Link', (0.1, 0.5, 0.3), 0.0, 0.5, GREEN, 0.6),
}

R_TOP = 1.0
R_BOT = 0.952
R_CORE = 0.958
SINK = 0.085
GAP = 0.045

# The page's wipe, in the model root's frame: a fragment shows once its
# distance along -FRONT is under uIn = WIPE0 + WIPE_RATE * frame. FRONT is
# Blender's front-left-up, so the globe lights from the face the viewer sees.
FRONT = Vector((-0.35, -0.82, 0.45)).normalized()
WIPE0, WIPE_RATE = -1.15, 2.6 / 36.0


def wiped_at(p, margin=0.0):
    """The frame the wipe front passes the point p (+ margin past it)."""
    return (-p.dot(FRONT) + margin - WIPE0) / WIPE_RATE


root = empty('Network')

# ---- The tiling: an icosphere turned off its axes, so no pentagon sits on a
# pole, and its dual.
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((0.42, 0.21, 0.63)).to_matrix())
bm.verts.ensure_lookup_table()
cells = []
for v in bm.verts:
    c = v.co.normalized()
    corners = [f.calc_center_median().normalized() for f in v.link_faces]
    t1 = (corners[0] - c * corners[0].dot(c)).normalized()
    t2 = c.cross(t1)
    corners.sort(key=lambda p: math.atan2(p.dot(t2), p.dot(t1)))
    nb = [e.other_vert(v).co.normalized() for e in v.link_edges]
    cells.append((c, corners, nb))
bm.free()


def plane_pt(c, p, r):
    """p (unit) pushed along its ray onto the plane at distance r along c."""
    return p * (r / p.dot(c))


def tile_mesh(c, corners, kind, sock):
    """One tile, in a frame whose origin is the tile's centre on the plane
    R_TOP. kind 0 plain, 1 slotted, 2 with a boss; sock is the socket
    radius for a node, or 0."""
    o = c * R_TOP
    bm = bmesh.new()
    shr = [(c + (p - c) * (1 - GAP)).normalized() for p in corners]
    top = [bm.verts.new(plane_pt(c, p, R_TOP) - o) for p in shr]
    bot = [bm.verts.new(plane_pt(c, p, R_BOT) * (R_BOT / R_TOP) - o) for p in shr]
    n = len(top)
    ftop = bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for k in range(n):
        bm.faces.new((top[k], bot[k], bot[(k + 1) % n], top[(k + 1) % n]))
    bm.normal_update()
    if ftop.normal.dot(c) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    # The lit seam: a border band, a chamfer down, a flat channel floor that
    # glows, and a straight wall back up to the face.
    bmesh.ops.inset_individual(bm, faces=[ftop], thickness=0.013, depth=0.0)
    bmesh.ops.inset_individual(bm, faces=[ftop], thickness=0.004, depth=-0.006)
    r = bmesh.ops.inset_individual(bm, faces=[ftop], thickness=0.005, depth=0.0)
    for f in r['faces']:
        f.material_index = 1
    bmesh.ops.inset_individual(bm, faces=[ftop], thickness=0.0005, depth=0.006)
    t1 = (corners[0] - c * corners[0].dot(c)).normalized()
    t2 = c.cross(t1)
    rot = Matrix((t1, t2, c)).transposed()
    if kind == 1 and not sock:
        # Three vent slots across the face.
        for i in (-1, 0, 1):
            fs = cube(bm, (0.075, 0.012, 0.01), rot @ Vector((0, i * 0.026, 0.0)), 2, rot=rot)
            for f in fs:
                f.material_index = 2
    if kind == 2 and not sock:
        prof = [(0.0, 0.0), (0.03, 0.0), (0.03, 0.006), (0.024, 0.01), (0.012, 0.01), (0.012, 0.004), (0.0, 0.004)]
        lathe(bm, prof, 32, 2, axis=c)
    if sock:
        # A collar round a dark socket the node rises out of.
        prof = [(sock - 0.004, 0.0005), (sock - 0.004, 0.006), (sock, 0.009), (sock + 0.014, 0.009), (sock + 0.018, 0.0)]
        lathe(bm, prof, 48, 2, axis=c)
        prof = [(0.0, 0.0012), (sock - 0.004, 0.0012)]
        lathe(bm, prof, 48, 3, axis=c)
    return bm, o


# ---- Pick the nodes. Pillars take the twelve pentagons; Sentinels and
# Sentries are spread over hexagons with at least one tile between nodes.
pent = [i for i, (c, cs, nb) in enumerate(cells) if len(cs) == 5]
hexes = [i for i, (c, cs, nb) in enumerate(cells) if len(cs) == 6]
taken = {i: 'P' for i in pent}
SPACE = 0.32
order = hexes[:]
random.shuffle(order)
want = {'S': 22, 'Y': 28}
for i in order:
    c = cells[i][0]
    if any(c.angle(cells[j][0]) < SPACE for j in taken):
        continue
    k = 'S' if sum(1 for v in taken.values() if v == 'S') < want['S'] else 'Y'
    if k == 'Y' and sum(1 for v in taken.values() if v == 'Y') >= want['Y']:
        break
    taken[i] = k
SOCK = {'P': 0.096, 'S': 0.046, 'Y': 0.05}

tiles = []
for i, (c, corners, nb) in enumerate(cells):
    kind = random.choice((0, 0, 0, 1, 2))
    bm_, o = tile_mesh(c, corners, kind, SOCK.get(taken.get(i), 0))
    ob = make(f'Tile_{i:03d}', bm_, [M['tile'], M['seam'], M['trim'], M['socket']], bevel=0.0022, seg=2, angle=25,
              parent=root)
    ob.location = o
    tiles.append((ob, c))

# ---- The core the tiles sit on.
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=R_CORE)
core = make('Core', bm, [M['core']], parent=root)


# ---- Node masters, built standing on +Z with their foot at the origin.
PS = 1.3


def pillar_master():
    bm = bmesh.new()
    W = 0.1
    fs = cube(bm, (W, W, 0.05), (0, 0, 0.025), 0)
    for f in facing(fs, 2, 1):
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.012, depth=0.0)
        r = bmesh.ops.inset_individual(bm, faces=[f], thickness=0.002, depth=-0.006)
        f.material_index = 2
    for f in facing(fs, 0, 1) + facing(fs, 0, -1) + facing(fs, 1, 1) + facing(fs, 1, -1):
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.008, depth=-0.003)
    z = 0.05
    for s in range(3):
        cube(bm, (0.062, 0.062, 0.034), (0, 0, z + 0.017), 0)
        z += 0.034
        fs = cube(bm, (0.086, 0.086, 0.013), (0, 0, z + 0.0065), 1)
        for f in facing(fs, 2, 1) + facing(fs, 2, -1):
            f.material_index = 0
        z += 0.013
    fs = cube(bm, (0.062, 0.062, 0.05), (0, 0, z + 0.025), 0)
    for f in facing(fs, 0, 1) + facing(fs, 0, -1) + facing(fs, 1, 1) + facing(fs, 1, -1):
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.007, depth=-0.002)
    z += 0.05
    bmesh.ops.scale(bm, vec=(PS, PS, PS), verts=bm.verts)
    ob = make('PillarMaster', bm, [M['body'], M['band'], M['well']], bevel=0.0025 * PS, seg=2)
    paint(ob, lambda p: aurora(0.5 + (p.x - p.y) / (0.13 * PS)))
    bm = bmesh.new()
    for h in (0.022, 0.045):
        fs = cube(bm, (0.058, 0.058, 0.005), (0, 0, z + h), 0, rot=Euler((0, 0, math.pi / 4)))
    bmesh.ops.scale(bm, vec=(PS, PS, PS), verts=bm.verts)
    hats = make('PillarHatsMaster', bm, [M['glass']], bevel=0.0015 * PS, seg=2)
    return ob, hats, z * PS


def sentinel_master():
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.04, 0.0), (0.042, 0.004), (0.038, 0.012), (0.022, 0.014), (0.016, 0.03), (0.0, 0.03)]
    lathe(bm, prof, 48, 1)
    S = 0.034
    C = Vector((0, 0, 0.03 + S * 0.86))
    ret = bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=S)
    bmesh.ops.translate(bm, verts=ret['verts'], vec=C)
    # A groove round the sphere's equator.
    prof = [(S * 1.004, -0.0025), (S * 1.03, -0.0012), (S * 1.03, 0.0012), (S * 1.004, 0.0025)]
    lathe(bm, prof, 48, 1, origin=C)
    ob = make('SentinelMaster', bm, [M['body'], M['trim']])
    # The eye looks out sideways and a little up, as the art's does.
    d = Vector((0.0, -math.cos(0.45), math.sin(0.45)))
    bm = bmesh.new()
    prof = [(0.0105, 0.0), (0.016, 0.0), (0.0165, 0.003), (0.0115, 0.0035)]
    lathe(bm, prof, 40, 0, axis=d, origin=C + d * (S - 0.0015))
    ring = make('SentinelRingMaster', bm, [M['aurora']])
    loc = C + d * (S - 0.0015)
    paint(ring, lambda p: aurora(0.5 + (p - loc).x / 0.032 + (p - loc).z / 0.064))
    bm = bmesh.new()
    prof = [(0.0, 0.0028), (0.0075, 0.0022), (0.0108, 0.0)]
    lathe(bm, prof, 40, 0, axis=d, origin=C + d * (S - 0.0015))
    lens = make('SentinelLensMaster', bm, [M['lens']])
    return ob, ring, lens


def sentry_master():
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.046, 0.0), (0.048, 0.004), (0.044, 0.011), (0.03, 0.012), (0.024, 0.02), (0.0, 0.02)]
    lathe(bm, prof, 48, 0)
    base = make('SentryBaseMaster', bm, [M['body']])
    bm = bmesh.new()
    for x, y, z, r in ((0.0, 0.0, 0.042, 0.024), (0.026, 0.008, 0.05, 0.019), (-0.022, 0.014, 0.052, 0.019),
                       (0.004, 0.022, 0.07, 0.018)):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
        bmesh.ops.translate(bm, verts=ret['verts'], vec=Vector((x, y, z)))
    orbs = make('SentryOrbsMaster', bm, [M['orb']])
    bm = bmesh.new()
    ret = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.02)
    bmesh.ops.translate(bm, verts=ret['verts'], vec=Vector((0.003, -0.02, 0.05)))
    au = make('SentryAuroraMaster', bm, [M['aurora']])
    paint(au, lambda p: aurora(0.2 + (0.07 - p.z) / 0.04 + (p.x - 0.003) / 0.06))
    return [base, orbs, au]


pil, pil_hats, PIL_TOP = pillar_master()
sen = sentinel_master()
sty = sentry_master()
MASTERS = {'P': [pil, pil_hats], 'S': list(sen), 'Y': sty}
HEIGHT = {'P': PIL_TOP + 0.065, 'S': 0.1, 'Y': 0.092}
PORT = {'P': PIL_TOP - 0.03, 'S': 0.06, 'Y': 0.05}

# Each node sits on its tile's face, turned about the tile's normal so the
# Sentinels look different ways.
nodes = []
for i, k in sorted(taken.items()):
    c = cells[i][0]
    q = Vector((0, 0, 1)).rotation_difference(c)
    q = Quaternion(c, random.uniform(0, math.tau)) @ q
    holder = empty(f'Node_{k}_{i:03d}', parent=root)
    holder.rotation_mode = 'QUATERNION'
    holder.rotation_quaternion = q
    home = c * (R_TOP + 0.0005)
    holder.location = home
    for src in MASTERS[k]:
        part = instance(src.name.replace('Master', f'_{i:03d}'), src, (0, 0, 0), parent=holder)
    nodes.append({'i': i, 'k': k, 'c': c, 'ob': holder, 'home': home})

for src in [pil, pil_hats, *sen, *sty]:
    bpy.data.objects.remove(src)

# ---- Assembly keys. Blender frame f + 1 is the page's frame f.
for ob, c in tiles:
    home = ob.location.copy()
    s = max(wiped_at(c, 0.3), 0.0) + 2
    low = home - c * SINK
    key(ob, 1, loc=low)
    key(ob, int(s) + 1, loc=low)
    for f in range(int(s) + 2, int(s) + 16):
        u = (f - 1 - s) / 12
        key(ob, f, loc=low.lerp(home + c * 0.006, ease_out(u)) if u < 1 else (home + c * 0.006).lerp(home, ease_out((u - 1) * 6)))
    key(ob, int(s) + 16, loc=home)
TILES_DONE = max(wiped_at(c, 0.3) for _, c in tiles) + 16

# Nodes rise in order of their distance from the front, Pillars first.
rank = sorted(nodes, key=lambda n: ({'P': 0, 'S': 1, 'Y': 2}[n['k']] * 0.6 + n['c'].angle(FRONT)))
RISE = 16
up_at = {}
for j, n in enumerate(rank):
    s = 40 + j * 0.85
    c, home = n['c'], n['home']
    low = home - c * (HEIGHT[n['k']] + 0.05)
    key(n['ob'], 1, loc=low)
    key(n['ob'], int(s) + 1, loc=low)
    for f in range(int(s) + 2, int(s) + RISE + 2):
        key(n['ob'], f, loc=low.lerp(home, ease_out((f - 1 - s) / RISE)))
    up_at[n['i']] = s + RISE

# ---- Links.
P = [n for n in nodes if n['k'] == 'P']
S = [n for n in nodes if n['k'] == 'S']
Y = [n for n in nodes if n['k'] == 'Y']
links = set()
for a in P:
    for b in sorted(P, key=lambda b: a['c'].angle(b['c']))[1:6]:
        links.add((min(a['i'], b['i']), max(a['i'], b['i']), 'main'))
for a in S:
    b = min(P, key=lambda b: a['c'].angle(b['c']))
    links.add((min(a['i'], b['i']), max(a['i'], b['i']), 'edge'))
    b = min((b for b in S if b is not a), key=lambda b: a['c'].angle(b['c']))
    links.add((min(a['i'], b['i']), max(a['i'], b['i']), 'edge'))
for a in Y:
    b = min(S, key=lambda b: a['c'].angle(b['c']))
    links.add((min(a['i'], b['i']), max(a['i'], b['i']), 'edge'))
by = {n['i']: n for n in nodes}

# Gossip spreads from the Pillar nearest the front: a link starts once its
# source has heard and both ends stand, and its far end hears when it lands.
LINK_DUR = 14
heard = {min(P, key=lambda n: n['c'].angle(FRONT))['i']: 0.0}
start = {}
pending = sorted(links)
while pending:
    best = None
    for l in pending:
        a, b, kind = l
        for s_, t_ in ((a, b), (b, a)):
            if s_ in heard:
                st = max(heard[s_], up_at[s_], up_at[t_]) + 1.5
                if best is None or st < best[0]:
                    best = (st, l, s_, t_)
    if best is None:
        break
    st, l, s_, t_ = best
    start[l] = (st, s_, t_)
    heard[t_] = min(heard.get(t_, 1e9), st + LINK_DUR * 0.7)
    pending.remove(l)


def port(n):
    return n['c'] * (R_TOP + PORT[n['k']])


def arc(a, b, lift, steps):
    pa, pb = port(a), port(b)
    ang = a['c'].angle(b['c'])
    out = []
    for k in range(steps + 1):
        t = k / steps
        d = (a['c'] * math.sin((1 - t) * ang) + b['c'] * math.sin(t * ang)) / math.sin(ang)
        r = pa.length * (1 - t) + pb.length * t + lift * math.sin(math.pi * t)
        out.append(d.normalized() * r)
    return out


main, edge = Tube(), Tube()
END = 0
for l, (st, s_, t_) in start.items():
    a, b = by[s_], by[t_]
    ang = a['c'].angle(b['c'])
    if l[2] == 'main':
        main.add(arc(a, b, 0.015 + 0.02 * ang, 40), 0.0042, 8, start=st)
    else:
        edge.add(arc(a, b, 0.02 + 0.1 * ang, 24), 0.0026, 6, start=st)
    END = max(END, st + LINK_DUR)
main.build('LinksMain', [M['linkmain']], parent=root)
edge.build('Links', [M['link']], parent=root)

END = int(math.ceil(END)) + 1
scene.frame_end = END
key(root, 1, loc=(0, 0, 0))
key(root, END, loc=(0, 0, 0))

export(OUT, colors=True)
print('wrote', OUT, len(tiles), 'tiles', len(P), 'pillars', len(S), 'sentinels', len(Y), 'sentries', len(start), 'links',
      triangles(), 'triangles, END', END, 'tiles done', TILES_DONE)
