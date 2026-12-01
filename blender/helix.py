# The momentum helix from the zenon.network hero, with its assembly.
# blender -b --factory-startup --python blender/helix.py -- public/models/helix.glb
#
# The shape is measured in helix_shape.py off public/refs/zenon-network/dna_000.png:
# a blue and a green strand as the rails of a twisted ladder, rungs half
# violet and half green every 13 px across its face-on body, the ends rolled
# up with the rungs as spokes, a haze of dust on the rails, and a body riding
# each strand. Each strand is a tube with a soft sheath round it; the rungs
# are tubes; the dust is real grains, so all of it turns as one object.
#
# The assembly: both strands draw on from their left ends, the rungs draw
# across behind the fronts, the dust drifts in onto the rails, and the two
# bodies fly in from off frame, join their strands and ride them to rest.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger_common import V, reset, mat, make, empty, Tube, key, export, triangles, START_SCALE, smooth
import helix_shape as hs

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/helix.glb'
random.seed(1101)

END = 92
scene = reset(END)
M = {
    'strand': mat('M_Strand', (1, 1, 1), 0.0, 0.5),
    'sheath': mat('M_Sheath', (1, 1, 1), 0.0, 0.5),
    'rung': mat('M_Rung', (1, 1, 1), 0.0, 0.5),
    'dust': mat('M_Dust', (1, 1, 1), 0.0, 0.5),
    'blue': mat('M_BeadBlue', (0.1, 0.12, 1.0), 0.0, 0.2, (0.1, 0.12, 1.0), 4.0),
    'green': mat('M_BeadGreen', (0.1, 1.0, 0.2), 0.0, 0.2, (0.1, 1.0, 0.2), 4.0),
}
root = empty('Helix')

W = lambda p: V(*hs.world(p))
DRAW = 50.0


def front_frame(u):
    """The frame the strands' drawing front reaches u (ease-out 1-(1-x)^2)."""
    return DRAW * (1 - math.sqrt(max(0.0, 1 - u)))


# ---- Strands and their sheaths.
strands = Tube()
sheaths = Tube()
for D in (hs.BLUE_D, hs.GREEN_D):
    pts = [W(p) for p, *_ in D]
    us = [u for _, _, u, _ in D]
    cols = [c for *_, c in D]
    taper = lambda u: 0.35 + 0.65 * smooth(min(u, 1 - u) / 0.035)
    strands.add(pts, lambda u: 0.0095 * taper(u), 12, start=0, colors=cols, along=us)
    sheaths.add(pts, lambda u: 0.026 * taper(u), 12, start=0, colors=[tuple(x * 0.5 for x in c) for c in cols], along=us)
strands.build('Strands', [M['strand']], parent=root)
sheaths.build('Sheaths', [M['sheath']], parent=root)

# ---- Rungs, drawn blue end to green end once both rails are drawn past them.
rungs = Tube()
RUNGS = hs.rungs()
rung_start = []
for a, b, ua, ub, ca, cb in RUNGS:
    A, B = W(a), W(b)
    n = 14
    pts = [A.lerp(B, i / n) for i in range(n + 1)]
    cols = []
    for i in range(n + 1):
        t = i / n
        k = smooth((t - 0.42) / 0.16)
        cols.append(tuple(x + (y - x) * k for x, y in zip(ca, cb)))
    st = front_frame(max(ua, ub)) + 3
    rung_start.append(st)
    rungs.add(pts, 0.0068, 8, start=st, colors=cols)
rungs.build('Rungs', [M['rung']], parent=root)

# ---- Dust: grains round the rails and rungs, thicker in the two clouds the
# reference shows (green round the green strand's climb, white-blue on the
# blue strand's crest), faint inside the left roll. Each grain carries a
# seed in u for its drift and its start frame in v.
dust = Tube()
OCT = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
OCT_F = ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))
grains = 0


def grain(c, size, col, start):
    global grains
    seed = random.random()
    rot = Vector((random.random(), random.random(), random.random())).normalized()
    vs = []
    for v in OCT:
        w = v.copy()
        w.rotate(rot.to_track_quat('Z', 'Y'))
        vv = dust.bm.verts.new(c + w * size)
        dust.vdata[vv] = (seed, start / START_SCALE)
        dust.cols[vv] = col
        vs.append(vv)
    for f in OCT_F:
        face = dust.bm.faces.new([vs[i] for i in f])
        face.smooth = False
    grains += 1


def jitter(p, sigma):
    return (p[0] + random.gauss(0, sigma), p[1] + random.gauss(0, sigma), p[2] + random.gauss(0, sigma))


def scaled(c, k):
    return tuple(min(0.85, x * k) for x in c)


for D, n, tint in ((hs.BLUE_D, 2400, hs.VIOLET), (hs.GREEN_D, 2000, None)):
    for _ in range(n):
        p, s, u, c = random.choice(D)
        base = c if tint is None or random.random() < 0.55 else tint
        grain(W(jitter(p, 6.5)), random.uniform(0.0035, 0.0075), scaled(base, random.uniform(0.25, 0.75)),
              front_frame(u) + random.uniform(0, 8))
for (a, b, ua, ub, ca, cb), st in zip(RUNGS, rung_start):
    for _ in range(9):
        t = random.random()
        p = tuple(x + (y - x) * t for x, y in zip(a, b))
        grain(W(jitter(p, 2.4)), random.uniform(0.003, 0.0055), scaled(ca if t < 0.5 else cb, random.uniform(0.5, 1.0)),
              st + 10 * t + random.uniform(0, 4))
for _ in range(2000):
    s = random.uniform(18.5, 26.5)
    p, u = hs.at_s(hs.GREEN_D, s)
    grain(W(jitter(p, random.choice((6, 11, 17)))), random.uniform(0.004, 0.009), scaled((0.08, 0.85, 0.12), random.uniform(0.35, 0.95)),
          front_frame(u) + random.uniform(0, 10))
for _ in range(360):
    s = random.uniform(16.4, 18.6)
    p, u = hs.at_s(hs.BLUE_D, s)
    grain(W(jitter(p, 7)), random.uniform(0.004, 0.008), scaled((0.45, 0.5, 0.9), random.uniform(0.4, 0.95)),
          front_frame(u) + random.uniform(0, 8))
for _ in range(420):
    s = random.uniform(4.6, 11.6)
    p, u = hs.at_s(hs.BLUE_D, s)
    k = random.uniform(0.1, 0.95)
    hub = (246.0, 206.0, -64.0)
    q = tuple(h + (x - h) * k for x, h in zip(p, hub))
    grain(W(jitter(q, 4)), random.uniform(0.003, 0.006), scaled((0.12, 0.05, 0.5), random.uniform(0.3, 0.7)),
          front_frame(u) + random.uniform(4, 14))
dust.build('Dust', [M['dust']], parent=root)

# ---- The bodies. Each flies in from off frame on a curve that meets its
# strand along the strand's own direction, then rides the strand to rest.
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.068)
blue = make('BodyBlue', bm, [M['blue']], parent=root)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.082)
green = make('BodyGreen', bm, [M['green']], parent=root)


def rail_path(D, s0, s1, n=80):
    return [W(hs.at_s(D, s0 + (s1 - s0) * i / n)[0]) for i in range(n + 1)]


def bezier(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3)
    return out


def ride(ob, path, f0, f1):
    L = [0.0]
    for a, b in zip(path, path[1:]):
        L.append(L[-1] + (b - a).length)
    total = L[-1]

    def at(d):
        for i in range(1, len(L)):
            if L[i] >= d:
                t = (d - L[i - 1]) / max(1e-9, L[i] - L[i - 1])
                return path[i - 1].lerp(path[i], t)
        return path[-1]

    key(ob, 1, loc=path[0])
    for f in range(f0, f1 + 1):
        u = (f - f0) / (f1 - f0)
        e = 1 - (1 - u) ** 2.6 if u > 0 else 0.0
        key(ob, f, loc=at(total * e))


# Green: in from the left, onto the strand's loose end, down to its rest.
rail = rail_path(hs.GREEN_D, 0.0, 15.0)
tip, nxt = rail[0], rail[3]
d = (nxt - tip).normalized()
start = W((-330, 20, 160))
ride(green, bezier(start, start + Vector((1.2, 0, 0)), tip - d * 0.9, tip)[:-1] + rail, 16, 78)

# Blue: in from the top right, onto the crest of the right roll, round its
# rim and up to its rest.
rail = rail_path(hs.BLUE_D, 37.0, 21.0, 120)
tip, nxt = rail[0], rail[3]
d = (nxt - tip).normalized()
start = W((1340, -260, 120))
ride(blue, bezier(start, start + Vector((-1.0, 0, -0.6)), tip - d * 1.1, tip)[:-1] + rail, 24, END)

export(OUT, colors=True)
print('wrote', OUT, len(RUNGS), 'rungs', grains, 'grains', triangles(), 'triangles')
