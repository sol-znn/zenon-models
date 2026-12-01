# The Monument: a heavy hex tower of stacked plates, each lit at its edge,
# crowned by a hovering gem. A Pillar variant in the faithful Pillar's
# materials.
# blender -b --factory-startup --python blender/pillar-monument.py -- <out.glb> [preview_dir] [frames]
#
# A stepped plinth, a dark spine, nine hex plates turning a little each, each
# split by a lit groove (every third in QSR blue, as the design had it), a
# cradle of six prongs on the top plate, and a gem of glass round a green core
# under a hovering hex ring. A flat face looks at -Y.
#
# Assembly, location and rotation only: the plinth rises from below the
# frame, three.js draws the spine up, the plates drop along the axis and turn
# into place, the gem comes down into its cradle, the ring drops round it.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'pillar-kit.py')).read())

OUT = argv[0] if argv else 'public/models/pillar-monument.glb'
random.seed(61)
END = 170
scene.frame_start, scene.frame_end = 1, END

NP = 9
BASE = 0.17
THK = 0.2
GAPP = 0.04
TWIST = 0.035
COS30 = math.cos(math.pi / 6)


def face_dirs(k):
    a = math.pi / 6 + k * math.pi / 3
    return a, Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))


# Plinth.
bm = bmesh.new()
fs = hexprism(bm, 0.92, 0.9, 0.0, 0.1)
for f in sides_of(fs, 0.3):
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.022, depth=-0.008)
step1 = obj('Step_0', bm, [M['trim']], 0.008)
bm = bmesh.new()
fs = hexprism(bm, 0.8, 0.78, 0.1, BASE)
top = facing(fs, 2)[0]
bmesh.ops.inset_individual(bm, faces=[top], thickness=0.06, depth=-0.01)
for k in range(6):
    a, n, t = face_dirs(k)
    for u in (-0.22, 0.0, 0.22):
        p = n * (0.79 * COS30 + 0.002) + t * u
        cyl(bm, 0.011, 0.012, (p.x, p.y, 0.135), Euler((0, math.pi / 2, a)), 1, 20)
step2 = obj('Step_1', bm, [M['panel'], M['trim']], 0.006)

# The spine the plates are threaded on.
TOPZ = BASE + GAPP + NP * (THK + GAPP) - GAPP
bm = bmesh.new()
hexprism(bm, 0.3, 0.26, BASE - 0.01, TOPZ - 0.02, 0)
spine = obj('Spine', bm, [M['inner']], 0.004, 2, centre=False)

plates = []
for i in range(NP):
    z0 = BASE + GAPP + i * (THK + GAPP)
    r = 0.66 - i * 0.032 + random.uniform(-0.012, 0.012)
    lit = M['slit2'] if i % 3 == 2 else M['slit']
    bm = bmesh.new()
    lo = hexprism(bm, r - 0.01, r, z0, z0 + 0.085, 0)
    hexprism(bm, r - 0.028, r - 0.028, z0 + 0.085, z0 + 0.115, 2)
    hi = hexprism(bm, r, r - 0.014, z0 + 0.115, z0 + THK, 0)
    for f in sides_of(lo, 0.5) + sides_of(hi, 0.5):
        f.normal_update()
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.018, depth=-0.006)
    ftop = facing(hi, 2)[0]
    bmesh.ops.inset_individual(bm, faces=[ftop], thickness=0.05, depth=-0.012)
    bmesh.ops.inset_individual(bm, faces=[ftop], thickness=0.02, depth=0.006)
    # Bolts round the top, at the corners and mid faces.
    rt = r - 0.014 - 0.025
    for k in range(12):
        a = k * math.pi / 6
        rr = rt if k % 2 == 0 else rt * COS30
        cyl(bm, 0.011, 0.012, (rr * math.cos(a), rr * math.sin(a), z0 + THK + 0.004), 'Z', 1, 20)
    # A vent on one face of the upper slab, every other plate.
    if i % 2 == 0:
        a, n, t = face_dirs((i * 2 + 4) % 6)
        for j in range(3):
            z = z0 + 0.135 + j * 0.02
            p = n * ((r - 0.007) * COS30 - 0.004)
            cube(bm, (0.012, r * 0.55, 0.009), (p.x, p.y, z), 1, Euler((0, 0, a)).to_quaternion())
    if i == NP - 1:
        # The cradle: six prongs leaning out, then in, round the gem.
        ztop = z0 + THK
        for k in range(6):
            a = k * math.pi / 3
            d = Vector((math.cos(a), math.sin(a), 0))
            p0 = d * 0.26 + Vector((0, 0, ztop - 0.01))
            p1 = d * 0.36 + Vector((0, 0, ztop + 0.22))
            p2 = d * 0.28 + Vector((0, 0, ztop + 0.5))
            bar(bm, p0, p1, 0.04, 0.03, d, 1, 0.03)
            bar(bm, p1, p2, 0.04, 0.03, d, 1, 0.03)
            cyl(bm, 0.022, 0.03, p1, Euler((0, math.pi / 2, a)), 1, 20)
    ob = obj(f'Plate_{i}', bm, [M['panel'] if i % 2 == 0 else M['panel_mid'], M['trim'], lit], 0.005)
    ob.rotation_euler.z = i * TWIST
    plates.append(ob)

# The gem: a glass hex bipyramid round a green core, hovering in its cradle.
GZ = TOPZ + 0.6
bm = bmesh.new()
hexprism(bm, 0.0, 0.25, GZ - 0.36, GZ, 0)
hexprism(bm, 0.25, 0.0, GZ, GZ + 0.48, 0)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
dup = [f for f in bm.faces if len(f.verts) == 6]
bmesh.ops.delete(bm, geom=dup, context='FACES_ONLY')
gem = obj('Gem', bm, [M['glass']], 0.008, 3, angle=20)
bm = bmesh.new()
hexprism(bm, 0.0, 0.14, GZ - 0.2, GZ, 0)
hexprism(bm, 0.14, 0.0, GZ, GZ + 0.27, 0)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
dup = [f for f in bm.faces if len(f.verts) == 6]
bmesh.ops.delete(bm, geom=dup, context='FACES_ONLY')
gcore = obj('GemCore', bm, [M['core']], 0.004, 2)

# A hex ring round the gem, as the Pillar's rings sit round its crown.
bm = bmesh.new()
ro, ri, th = 0.5, 0.45, 0.03
ov = [bm.verts.new((ro * math.cos(k * math.pi / 3), ro * math.sin(k * math.pi / 3), zz)) for zz in (-th / 2, th / 2) for k in range(6)]
iv = [bm.verts.new((ri * math.cos(k * math.pi / 3), ri * math.sin(k * math.pi / 3), zz)) for zz in (-th / 2, th / 2) for k in range(6)]
for s in range(6):
    j = (s + 1) % 6
    bm.faces.new((ov[s + 6], ov[j + 6], iv[j + 6], iv[s + 6]))
    bm.faces.new((ov[j], ov[s], iv[s], iv[j]))
    bm.faces.new((ov[s], ov[j], ov[j + 6], ov[s + 6]))
    bm.faces.new((iv[j], iv[s], iv[s + 6], iv[j + 6]))
ring = obj('Ring', bm, [M['ring']], 0.007, 3)
ring.location = (0, 0, GZ - 0.02)

# Assembly.
for i, ob in enumerate((step1, step2)):
    h = ob.location.copy()
    s = 1 + i * 5
    key(ob, 1, loc=h - Vector((0, 0, 6.5)))
    key(ob, s, loc=h - Vector((0, 0, 6.5)))
    key(ob, s + 18, loc=h + Vector((0, 0, 0.025)))
    key(ob, s + 24, loc=h)

for i, ob in enumerate(plates):
    h = ob.location.copy()
    rz = ob.rotation_euler.z
    s = 30 + i * 9
    key(ob, 1, loc=h + Vector((0, 0, 6.5)), rot=(0, 0, rz + math.pi / 3))
    key(ob, s, loc=h + Vector((0, 0, 6.5)), rot=(0, 0, rz + math.pi / 3))
    key(ob, s + 17, loc=h - Vector((0, 0, 0.018)), rot=(0, 0, rz - 0.02))
    key(ob, s + 22, loc=h, rot=(0, 0, rz))

for ob in (gem, gcore):
    fly(ob, 118, 146, ob.location + Vector((0, 0, 6.5)), (0, 0, 4.0), 0.04)
h = ring.location.copy()
key(ring, 1, loc=h + Vector((0, 0, 6.5)))
key(ring, 138, loc=h + Vector((0, 0, 6.5)))
key(ring, 158, loc=h - Vector((0, 0, 0.06)))
key(ring, 168, loc=h)

export(OUT)
preview([int(x) for x in (argv[2].split(',') if len(argv) > 2 else [str(END)])], centre_z=1.5, scale=4.0, front=True)
