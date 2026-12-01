# The meta-DAG as the whitepaper draws it (Fig. 2, "Consensus algorithm
# visualization", public/refs/ledger/whitepaper-fig2-metadag.png), with its
# assembly.
# blender -b --factory-startup --python blender/ledger_dag.py -- public/models/ledger-dag.glb
#
# Four Pillars, A to D, each a block at the foot of its own thread. Up each
# thread run its events: squares where the Pillar finished its proof of work,
# diamonds where it took in the others' messages, small beads for the
# transactions between. Every Pillar sends to every other Pillar once per
# epoch, so each epoch is a band of twelve links from one thread to a diamond
# on another. Positions are the figure's own pixels (measured at 600 dpi).
#
# The assembly: the Pillars rise from below, their threads draw up, the
# events drop down their threads from above, oldest first, and each link
# draws on once both of its ends are in place.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger_common import (V, reset, mat, cube, cyl, facing, make, instance, empty, Tube, key, ease_out,
                           export, triangles, set_uv_all, START_SCALE)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/ledger-dag.glb'

COLS = [139.5, 372.5, 607.5, 840.5]
SQ = [[79.5, 208.5, 330.5, 472.5, 621.5], [93.5, 210.5, 337.5, 487.5, 621.5],
      [103.5, 202.5, 332.5, 462.5, 621.5], [79.5, 178.5, 297.5, 455.5, 621.5]]
DI = [[172, 276, 411, 552], [170, 297, 433, 570], [167, 277, 399, 558], [141, 245, 411, 569]]
DOT = [[293.5, 308.5, 430, 445, 575.5, 589], [188.5, 315.5, 454, 597],
       [306, 419.5, 437, 575, 589], [157.5, 272, 430.5, 593]]
# (epoch, from pillar, y on its thread, to pillar); the link ends on the
# receiving pillar's diamond for that epoch.
LINKS = [(0, 0, 148.6, 1), (0, 0, 120.6, 2), (0, 0, 99.5, 3), (0, 1, 141.9, 0), (0, 1, 132.7, 2), (0, 1, 120.2, 3),
         (0, 2, 125.0, 0), (0, 2, 141.9, 1), (0, 2, 153.5, 3), (0, 3, 104.4, 0), (0, 3, 124.0, 1), (0, 3, 122.1, 2),
         (1, 0, 260.8, 1), (1, 0, 244.5, 2), (1, 0, 231.4, 3), (1, 1, 235.4, 0), (1, 1, 268.8, 2), (1, 1, 231.1, 3),
         (1, 2, 234.7, 0), (1, 2, 252.8, 1), (1, 2, 245.5, 3), (1, 3, 199.3, 0), (1, 3, 227.6, 1), (1, 3, 217.3, 2),
         (2, 0, 388.6, 1), (2, 0, 374.4, 2), (2, 0, 351.7, 3), (2, 1, 395.6, 0), (2, 1, 359.9, 2), (2, 1, 387.5, 3),
         (2, 2, 354.5, 0), (2, 2, 384.6, 1), (2, 2, 370.4, 3), (2, 3, 330.1, 0), (2, 3, 318.7, 1), (2, 3, 364.6, 2),
         (3, 0, 527.8, 1), (3, 0, 502.7, 2), (3, 0, 491.4, 3), (3, 1, 510.8, 0), (3, 1, 539.7, 2), (3, 1, 545.4, 3),
         (3, 2, 484.5, 0), (3, 2, 519.1, 1), (3, 2, 504.6, 3), (3, 3, 477.5, 0), (3, 3, 486.6, 1), (3, 3, 480.4, 2)]

S = 1 / 230.0
X = lambda px: (px - 490) * S
Y = lambda py: (390 - py) * S
TOP = 45
BASE_TOP, BASE_BOT = 646, 732
BASE = (BASE_BOT - BASE_TOP) * S

scene = reset(140)
GREEN = (0.0, 0.83, 0.34)
M = {
    'base': mat('M_Base', (0.03, 0.034, 0.034), 0.7, 0.3, coat=0.5),
    'trim': mat('M_Trim', (0.06, 0.066, 0.066), 0.9, 0.2),
    'letter': mat('M_Letter', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 3.0),
    'thread': mat('M_Thread', (0.08, 0.09, 0.09), 0.85, 0.3),
    'square': mat('M_Square', (0.012, 0.013, 0.013), 0.5, 0.2, coat=1.0),
    'inlay': mat('M_Inlay', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 2.0),
    'diamond': mat('M_Diamond', (0.05, 0.4, 0.2), 0.3, 0.3, GREEN, 0.3),
    'dot': mat('M_Dot', (0.6, 0.62, 0.62), 0.1, 0.35),
    'link': mat('M_Link', (0.1, 0.5, 0.3), 0.0, 0.5, GREEN, 1.0),
}

root = empty('MetaDAG')

# ---- Pillar blocks: a bevelled block on a plinth, a framed recess on the
# front with the Pillar's letter raised in it, and a collar for the thread.
bm = bmesh.new()
fs = cube(bm, (BASE, BASE, BASE * 0.86), (0, 0, BASE * 0.07))
for f in facing(fs, 1, -1) + facing(fs, 1, 1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.04, depth=-0.012)
for f in facing(fs, 0, 1) + facing(fs, 0, -1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.03, depth=-0.008)
cube(bm, (BASE * 1.08, BASE * 1.08, BASE * 0.12), (0, 0, -BASE * 0.44), 1)
cube(bm, (BASE * 1.02, BASE * 1.02, 0.02), (0, 0, BASE * 0.5 + 0.01), 1)
cyl(bm, 0.03, 0.04, (0, 0, BASE * 0.5 + 0.04), 1, 32)
base_master = make('BaseMaster', bm, [M['base'], M['trim']], bevel=0.008, seg=3)

FONT = bpy.data.fonts.load(os.path.join(HERE, 'fonts', 'SpaceGrotesk-Bold.ttf'))


def letter(ch):
    cu = bpy.data.curves.new('L_' + ch, 'FONT')
    cu.body = ch
    cu.font = FONT
    cu.size = 0.17
    cu.extrude = 0.006
    cu.bevel_depth = 0.0015
    cu.bevel_resolution = 2
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('Ltmp', cu)
    scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    me.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
    lo = bpy.data.objects.new('Letter_' + ch, me)
    scene.collection.objects.link(lo)
    lo.data.materials.append(M['letter'])
    for p in lo.data.polygons:
        p.use_smooth = False
    return lo


bases = []
for c, x in enumerate(COLS):
    b = instance(f'Pillar_{"ABCD"[c]}', base_master, V(X(x), Y((BASE_TOP + BASE_BOT) / 2), 0), parent=root)
    lo = letter('ABCD'[c])
    lo.parent = b
    lo.location = V(0, BASE * 0.07, BASE / 2 - 0.009)
    bases.append(b)

# ---- Threads: drawn up from the Pillar, so u runs bottom to top.
THREAD_START = [22 + 3 * c for c in range(4)]
tube = Tube()
for c, x in enumerate(COLS):
    y0, y1 = Y(BASE_TOP) + 0.06, Y(TOP)
    pts = [V(X(x), y0 + (y1 - y0) * i / 24, 0) for i in range(25)]
    tube.add(pts, 0.0075, 16, start=THREAD_START[c])
threads = tube.build('Threads', [M['thread']], parent=root)

# ---- Events.
SQS = 28 * S
bm = bmesh.new()
fs = cube(bm, (SQS, SQS, SQS))
for f in facing(fs, 1, -1) + facing(fs, 1, 1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.016, depth=-0.006)
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.012, depth=0.0)
    f.material_index = 1
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.006, depth=0.0)
    f.material_index = 0
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.004, depth=-0.003)
sq_master = make('SquareMaster', bm, [M['square'], M['inlay']], bevel=0.005, seg=3)

DS = 18 * S / math.sqrt(2)
bm = bmesh.new()
fs = cube(bm, (DS, DS * 0.9, DS), rot=Euler((0, math.pi / 4, 0)))
for f in facing(fs, 1, -1) + facing(fs, 1, 1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.008, depth=0.004)
di_master = make('DiamondMaster', bm, [M['diamond']], bevel=0.004, seg=3)

bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=6.5 * S)
dot_master = make('DotMaster', bm, [M['dot']])

events = []
for c, x in enumerate(COLS):
    for y in SQ[c]:
        events.append((y, c, 'Sq', sq_master))
    for y in DI[c]:
        events.append((y, c, 'Di', di_master))
    for y in DOT[c]:
        events.append((y, c, 'Tx', dot_master))
events.sort(key=lambda e: (-e[0], e[1]))

DROP = 18
FIRST = 34
GAP = 1.15
landed = {}
objs = []
for i, (y, c, kind, src) in enumerate(events):
    ob = instance(f'{kind}_{"ABCD"[c]}_{int(y)}', src, V(X(COLS[c]), Y(y), 0), parent=root)
    s = FIRST + i * GAP
    landed[(c, y)] = s + DROP
    home = ob.location.copy()
    hi = V(X(COLS[c]), Y(TOP) + 1.7, 0)
    f0 = int(math.floor(s))
    key(ob, 1, loc=hi)
    key(ob, f0, loc=hi)
    for f in range(f0 + 1, int(math.ceil(s + DROP)) + 1):
        u = ease_out((f - s) / DROP)
        key(ob, f, loc=hi.lerp(home, u))
    objs.append(ob)

for i, b in enumerate(bases):
    home = b.location.copy()
    low = home + V(0, -2.2, 0)
    s = 1 + 4 * i
    key(b, 1, loc=low)
    for f in range(s, s + 22):
        key(b, f, loc=low.lerp(home, ease_out((f - s) / 20)))

# ---- Links: each starts once its diamond and the event below its source
# point have landed, and draws from the sender to the receiver.
tube = Tube()
end = 0
for (k, s_, ys, t) in LINKS:
    yt = DI[t][k]
    below = max((y for (c, y) in landed if c == s_ and y >= ys), default=SQ[s_][-1])
    st = max(landed[(t, yt)], landed[(s_, below)]) + 2
    a = V(X(COLS[s_]), Y(ys), 0)
    b = V(X(COLS[t]), Y(yt), 0)
    # A shallow bow toward the viewer: square on the links are the figure's
    # straight lines, and turned they stand off the plane of the threads.
    bow = 0.05 + 0.04 * ((k * 7 + s_ * 3 + t) % 4) / 3
    pts = [a.lerp(b, i / 16) + V(0, 0, bow * math.sin(math.pi * i / 16)) for i in range(17)]
    tube.add(pts, 0.0032, 8, start=st)
    end = max(end, st)
links = tube.build('Links', [M['link']], parent=root)

for m in (base_master, sq_master, di_master, dot_master):
    bpy.data.objects.remove(m)

LINK_DUR = 14
END = int(math.ceil(end + LINK_DUR))
scene.frame_end = END
# The clip must run to the last link, so the root carries a still key at END.
key(root, 1, loc=(0, 0, 0))
key(root, END, loc=(0, 0, 0))

export(OUT)
print('wrote', OUT, len(events), 'events', len(LINKS), 'links', triangles(), 'triangles, END', END)
