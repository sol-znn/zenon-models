# NoM's dual ledger as one object, with its assembly.
# blender -b --factory-startup --python blender/ledger_lattice.py -- public/models/ledger-lattice.glb
#
# The meta-DAG is the momentum chain up the middle: hexagonal momentums on a
# shaft, each with a lit seam, standing on a genesis plinth. Round it stand
# the block-lattice's account chains, one per account, each block chained to
# the one before it and tied by a thread to the momentum that confirmed it.
# An account has no block in a momentum it sat out, so its chain skips.
#
# The assembly: the plinth rises, the momentums drop down the shaft one by
# one, oldest first, and the shaft draws up behind them. With each momentum
# the blocks it confirmed drop down their own chains, their chain links draw
# up and their ties draw in to the momentum.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger_common import (V, reset, mat, cube, cyl, facing, make, instance, empty, Tube, key, ease_out,
                           export, triangles)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/ledger-lattice.glb'
random.seed(404)

scene = reset(160)
GREEN = (0.0, 0.83, 0.34)
BLUE = (0.0, 0.38, 0.92)
M = {
    'plate': mat('M_Plate', (0.014, 0.017, 0.017), 0.55, 0.22, coat=1.0),
    'seam': mat('M_Seam', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 3.0),
    'collar': mat('M_Collar', (0.07, 0.08, 0.08), 0.9, 0.2),
    'plinth': mat('M_Plinth', (0.03, 0.034, 0.034), 0.7, 0.3, coat=0.5),
    'shaft': mat('M_Shaft', (0.08, 0.09, 0.09), 0.85, 0.3),
    'block': mat('M_Block', (0.018, 0.024, 0.03), 0.55, 0.24, coat=0.8),
    'slot': mat('M_Slot', (0.0, 0.1, 0.3), 0.0, 0.4, BLUE, 3.0),
    'chain': mat('M_Chain', (0.08, 0.09, 0.09), 0.85, 0.3),
    'tie': mat('M_Tie', (0.0, 0.2, 0.6), 0.0, 0.5, BLUE, 1.0),
}

root = empty('DualLedger')
MCOUNT = 9
H = 3.2
MY = [-H / 2 + i * H / (MCOUNT - 1) for i in range(MCOUNT)]
PR = 0.27
PT = 0.15

# ---- A momentum: two hex slabs with a lit seam between them, recessed
# faces top and bottom, and collars where the shaft passes through.
# Blender's Z is up here, and a flat of the hexagon faces the viewer (-Y).
HEX = Euler((0, 0, math.pi / 6))
bm = bmesh.new()
for z, h in ((-PT * 0.3, PT * 0.4), (PT * 0.3, PT * 0.4)):
    fs = cyl(bm, PR, h, (0, 0, z), 0, 6, HEX)
    for f in facing(fs, 2, 1 if z > 0 else -1):
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.035, depth=-0.012)
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.03, depth=0.0)
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.004, depth=0.006)
    for f in [f for f in fs if abs(f.normal.z) < 0.1]:
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.012, depth=-0.004)
cyl(bm, PR - 0.018, PT * 0.2 + 0.002, (0, 0, 0), 1, 6, HEX)
for s in (-1, 1):
    cyl(bm, 0.045, 0.03, (0, 0, s * (PT / 2 + 0.012)), 2, 32)
    cyl(bm, 0.036, 0.012, (0, 0, s * (PT / 2 + 0.03)), 2, 32)
mom_master = make('MomentumMaster', bm, [M['plate'], M['seam'], M['collar']], bevel=0.006, seg=3)

# ---- The genesis plinth: a wider stepped hex the shaft rises from.
bm = bmesh.new()
fs = cyl(bm, 0.36, 0.08, (0, 0, -0.04), 0, 6, HEX)
for f in facing(fs, 2, 1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.05, depth=-0.012)
for f in [f for f in fs if abs(f.normal.z) < 0.1]:
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.014, depth=-0.006)
cyl(bm, 0.42, 0.05, (0, 0, -0.105), 0, 6, HEX)
cyl(bm, PR + 0.035, 0.016, (0, 0, 0.004), 1, 6, HEX)
cyl(bm, PR + 0.01, 0.03, (0, 0, 0.012), 0, 6, HEX)
cyl(bm, 0.05, 0.05, (0, 0, 0.045), 2, 32)
plinth = make('Genesis', bm, [M['plinth'], M['seam'], M['collar']], bevel=0.008, seg=3)
plinth.parent = root
plinth.location = V(0, MY[0] - 0.2, 0)

# ---- An account block: its outward face (+X) recessed with a lit slot, the
# top and bottom faces recessed, collars for its chain above and below.
BS = 0.19
bm = bmesh.new()
fs = cube(bm, (BS, BS, BS))
out = facing(fs, 0, 1)[0]
bmesh.ops.inset_individual(bm, faces=[out], thickness=0.026, depth=-0.01)
bmesh.ops.inset_individual(bm, faces=[out], thickness=0.012, depth=0.0)
bmesh.ops.inset_individual(bm, faces=[out], thickness=0.004, depth=0.004)
for f in facing(fs, 0, -1) + facing(fs, 1, 1) + facing(fs, 1, -1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.022, depth=-0.006)
for f in facing(fs, 2, 1) + facing(fs, 2, -1):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.03, depth=-0.008)
cube(bm, (0.012, BS * 0.5, 0.022), (BS / 2 - 0.008, 0, -BS * 0.18), 1)
for i in range(3):
    cyl(bm, 0.008, 0.008, (BS / 2 - 0.006, -BS * 0.18 + i * 0.03, BS * 0.2), 2, 16, Euler((0, math.pi / 2, 0)))
for s in (-1, 1):
    cyl(bm, 0.026, 0.014, (0, 0, s * (BS / 2 + 0.005)), 2, 24)
block_master = make('BlockMaster', bm, [M['block'], M['slot'], M['collar']], bevel=0.007, seg=3)

moms = []
for i, y in enumerate(MY):
    moms.append(instance(f'Momentum_{i}', mom_master, V(0, y, 0), parent=root))

A = 7
chains = []
for c in range(A):
    ang = c / A * math.tau + 0.2
    r = 1.3 + random.random() * 0.35
    blocks = []
    for i in range(MCOUNT):
        if random.random() < 0.3 and not (i == 0 and c % 2 == 0):
            continue
        y = MY[i] + 0.1 + random.random() * 0.16
        p = (math.cos(ang) * r, y, math.sin(ang) * r)
        ob = instance(f'Block_{c}_{i}', block_master, V(*p), (0, 0, -ang), parent=root)
        blocks.append((i, ob, p))
    chains.append((ang, r, blocks))

# ---- The assembly.
DROP_M = 18
landM = []
for i, mo in enumerate(moms):
    home = mo.location.copy()
    hi = V(0, MY[-1] + 2.2, 0)
    s = 12 + i * 6
    key(mo, 1, loc=hi)
    key(mo, s, loc=hi)
    for f in range(s + 1, s + DROP_M + 1):
        key(mo, f, loc=hi.lerp(home, ease_out((f - s) / DROP_M)))
    landM.append(s + DROP_M)

home = plinth.location.copy()
key(plinth, 1, loc=home + V(0, -1.6, 0))
for f in range(2, 22):
    key(plinth, f, loc=(home + V(0, -1.6, 0)).lerp(home, ease_out((f - 1) / 20)))

DROP_B = 20
landB = {}
for c, (ang, r, blocks) in enumerate(chains):
    for i, ob, p in blocks:
        home = ob.location.copy()
        hi = V(p[0], MY[-1] + 2.4, p[2])
        s = landM[i] - 12 + c * 1.2
        f0 = int(s)
        key(ob, 1, loc=hi)
        key(ob, f0, loc=hi)
        for f in range(f0 + 1, int(math.ceil(s + DROP_B)) + 1):
            key(ob, f, loc=hi.lerp(home, ease_out((f - s) / DROP_B)))
        landB[ob.name] = s + DROP_B

# ---- Links. The shaft draws up behind each momentum as it lands.
shaft = Tube()
prev_top = MY[0] - 0.2 + 0.07
for i, y in enumerate(MY):
    bot = y - PT / 2 - 0.036
    pts = [V(0, prev_top + (bot - prev_top) * k / 8, 0) for k in range(9)]
    shaft.add(pts, 0.022, 24, start=landM[i] - 6)
    prev_top = y + PT / 2 + 0.036
shaft_ob = shaft.build('Shaft', [M['shaft']], parent=root)

chain = Tube()
ties = Tube()
end = 0
for c, (ang, r, blocks) in enumerate(chains):
    for k, (i, ob, p) in enumerate(blocks):
        if k:
            j, pob, pp = blocks[k - 1]
            a = V(pp[0], pp[1] + BS / 2 + 0.012, pp[2])
            b = V(p[0], p[1] - BS / 2 - 0.012, p[2])
            st = landB[ob.name] + 1
            chain.add([a.lerp(b, q / 10) for q in range(11)], 0.011, 12, start=st)
            end = max(end, st + 10)
        # The tie leaves the block's inner face and sags a little on its way
        # to the momentum's rim.
        inward = Vector((-math.cos(ang), 0, -math.sin(ang)))
        a = Vector(p) + inward * (BS / 2 + 0.004)
        b = Vector((0, MY[i], 0)) - inward * (PR * 0.92)
        mid = (a + b) / 2 + Vector((0, -0.12, 0))
        pts = []
        for q in range(25):
            u = q / 24
            w = (1 - u) ** 2 * a + 2 * (1 - u) * u * mid + u * u * b
            pts.append(V(w.x, w.y, w.z))
        st = landB[ob.name] + 3
        ties.add(pts, 0.0045, 8, start=st)
        end = max(end, st + 14)
chain_ob = chain.build('Chains', [M['chain']], parent=root)
ties_ob = ties.build('Ties', [M['tie']], parent=root)

for m in (mom_master, block_master):
    bpy.data.objects.remove(m)

END = int(math.ceil(end))
scene.frame_end = END
key(root, 1, loc=(0, 0, 0))
key(root, END, loc=(0, 0, 0))
export(OUT)
print('wrote', OUT, sum(len(b) for _, _, b in chains), 'blocks', triangles(), 'triangles, END', END)
