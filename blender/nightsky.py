# The night sky avatar as an eclipse medallion, with its assembly.
# blender -b --factory-startup --python blender/nightsky.py -- <out.glb> [preview_dir] [frames]
#
# Built against public/refs/nightsky/avatar.png: a black moon with an orange
# edge and a flare at its upper right, a corona of green flame tongues, orange
# stars, a thin orange ring and a thick light green rim. The medallion is a
# relief: the moon sits in a well, the corona rises around it, the tongues lie
# on the plate at slightly different heights so they overlap like flames.
# The assembly: the rim sweeps in, the stars come up, then the sun spawns from
# its centre outward: the moon, the collar and the tongues, and the flare lights.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/nightsky.glb'
PREVIEW = os.path.abspath(argv[1]) if len(argv) > 1 else None
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
END = 102
scene.frame_start, scene.frame_end = 1, END
TAU = math.tau


def mat(name, color, metal=0.0, rough=0.3, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


ORANGE = (1.0, 0.42, 0.04)
M = {
    'space': mat('M_Space', (0.006, 0.006, 0.007), 0.3, 0.55),
    'ring': mat('M_Ring', (0.42, 0.88, 0.36), 0.0, 0.35),
    'halo': mat('M_Halo', (0.3, 0.1, 0.0), 0.0, 0.4, ORANGE, 4.0),
    'corona': mat('M_Corona', (0.26, 0.84, 0.13), 0.0, 0.35),
    'base': mat('M_CoronaBase', (0.2, 0.75, 0.1), 0.0, 0.35),
    'moon': mat('M_Moon', (0.004, 0.004, 0.004), 0.2, 0.12),
    'edge': mat('M_MoonEdge', (0.3, 0.1, 0.0), 0.0, 0.4, ORANGE, 5.0),
    'star': mat('M_Star', (0.3, 0.1, 0.0), 0.0, 0.4, ORANGE, 3.0),
    'flare': mat('M_Flare', (1.0, 0.6, 0.2), 0.0, 0.3, (1.0, 0.55, 0.15), 8.0),
}

root = bpy.data.objects.new('Medallion', None)
scene.collection.objects.link(root)
root.rotation_euler = (math.pi / 2, 0, 0)
ALL = []


def to_object(name, bm, mats, loc=(0, 0, 0), smooth=True, sharp=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sharp:
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
                e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = smooth
    ob.parent = root
    ob.location = loc
    ALL.append(ob)
    return ob


def catmull(pts, per=8):
    out = []
    n = len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


def revolve(profile, a0, a1, steps, mi=0, closed=False):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    if closed:
        face = bm.faces.new(vs)
        face.material_index = mi
        geom = vs + list(face.edges) + [face]
    else:
        es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
        geom = vs + es
    bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(a0, 3, 'Z'))
    bmesh.ops.spin(bm, geom=geom, cent=(0, 0, 0), axis=(0, 0, 1), angle=a1 - a0, steps=steps, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    return bm


def torus(R, r, z, major=720, minor=12):
    bm = bmesh.new()
    rings = []
    for i in range(major):
        a = TAU * i / major
        c, s = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(((R + r * math.cos(b)) * c, (R + r * math.cos(b)) * s, z + r * math.sin(b)))
                      for b in (TAU * j / minor for j in range(minor))])
    for i in range(major):
        A, B = rings[i], rings[(i + 1) % major]
        for j in range(minor):
            bm.faces.new((A[j], B[j], B[(j + 1) % minor], A[(j + 1) % minor]))
    return bm


# ---- Plate: the night, a black disc under everything ----
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=256, radius1=0.955, radius2=0.955, depth=0.07, matrix=Matrix.Translation((0, 0, -0.035)))
plate = to_object('Plate', bm, [M['space']])
bv = plate.modifiers.new('Bevel', 'BEVEL')
bv.width = 0.008
bv.segments = 4
bv.limit_method = 'ANGLE'
bv.harden_normals = True
bpy.context.view_layer.objects.active = plate
plate.select_set(True)
bpy.ops.object.modifier_apply(modifier='Bevel')
plate.select_set(False)

# ---- Outer ring: a rounded light green band in 24 pieces that sweep in ----
prof = [Vector((0.95, -0.075)), Vector((0.95, -0.01))]
for k in range(1, 24):
    a = math.pi - math.pi * k / 24
    prof.append(Vector((0.976 + 0.026 * math.cos(a), 0.004 + 0.03 * math.sin(a))))
prof += [Vector((1.002, -0.01)), Vector((1.002, -0.075))]
RING_N = 24
rings = []
for i in range(RING_N):
    a0 = math.pi / 2 - TAU * (i + 1) / RING_N
    bm = revolve([(p.x, p.y) for p in prof], a0, a0 + TAU / RING_N, 24, closed=True)
    rings.append(to_object(f'Ring_{i:02d}', bm, [M['ring']], sharp=40))

halo_ring = to_object('Halo', torus(0.928, 0.0055, 0.004, 900, 12), [M['halo']])

# ---- Stars: orange beads of a few sizes, in three groups that twinkle apart ----
stars = []
for gi in range(3):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    for _ in range(70):
        while True:
            r = math.sqrt(random.uniform(0.36 ** 2, 0.9 ** 2))
            a = random.uniform(0, TAU)
            if r > 0.5 or random.random() < 0.3:
                break
        size = random.choice([0.004, 0.005, 0.006, 0.008, 0.011]) * random.uniform(0.85, 1.15)
        made = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=size,
                                          matrix=Matrix.LocRotScale(Vector((r * math.cos(a), r * math.sin(a), 0.002)), None, Vector((1, 1, 0.6))))
        # Each star carries its own twinkle phase and rate in its UVs.
        tw = (random.random(), random.uniform(0.4, 1.0))
        for f in {f for v in made['verts'] for f in v.link_faces}:
            for lp in f.loops:
                lp[uvl].uv = tw
    stars.append(to_object(f'Stars_{gi}', bm, [M['star']]))

# ---- Moon: a black glass dome with an orange edge ----
MOON_R = 0.334
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=192, v_segments=64, radius=1.0)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-6], context='VERTS')
for v in bm.verts:
    v.co = Vector((v.co.x * MOON_R, v.co.y * MOON_R, v.co.z * 0.035 + 0.002))
edge_ring = torus(MOON_R + 0.003, 0.0055, 0.006, 600, 12)
for f in edge_ring.faces:
    f.material_index = 1
tmp = bpy.data.meshes.new('tmp')
tmp.materials.append(M['moon'])
tmp.materials.append(M['edge'])
edge_ring.to_mesh(tmp)
edge_ring.free()
bm.from_mesh(tmp)
bpy.data.meshes.remove(tmp)
moon = to_object('Moon', bm, [M['moon'], M['edge']])

FLARE_A = math.radians(41.5)
# The flare is the eclipse's diamond ring: a bead swelling out of the moon's
# orange edge, set into the rim rather than sitting on the corona.
FLARE_R, FLARE_Z, SPAN, N, SEC = MOON_R - 0.004, 0.012, math.radians(13), 64, 16
home = Vector((FLARE_R * math.cos(FLARE_A), FLARE_R * math.sin(FLARE_A), FLARE_Z))
bm = bmesh.new()
arc = []
for k in range(N + 1):
    u = k / N * 2 - 1
    a = FLARE_A + SPAN * u
    bulge = math.cos(math.pi / 2 * u) ** 1.6
    rw, rh = 0.0045 + 0.0085 * bulge, 0.004 + 0.007 * bulge
    c = Vector((FLARE_R * math.cos(a), FLARE_R * math.sin(a), FLARE_Z)) - home
    out = Vector((math.cos(a), math.sin(a), 0))
    arc.append([bm.verts.new(c + out * rw * math.cos(b) + Vector((0, 0, rh * math.sin(b))))
                for b in (TAU * j / SEC for j in range(SEC))])
for k in range(N):
    A, B = arc[k], arc[k + 1]
    for j in range(SEC):
        bm.faces.new((A[j], A[(j + 1) % SEC], B[(j + 1) % SEC], B[j]))
bm.faces.new(arc[0])
bm.faces.new(list(reversed(arc[-1])))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
flare = to_object('Flare', bm, [M['flare']], loc=home)

# ---- Corona: a raised collar round the moon and the flame tongues on it ----
# The collar is a flat plateau. The tongues start flat and just under it, then
# rise out of it, and their overlapping roots cover its edge, so collar and
# tongues read as one green surface with no seam between them.
PLATEAU = 0.045
cprof = [Vector(p) for p in [(0.333, -0.03), (0.334, 0.02), (0.337, 0.038), (0.345, 0.044), (0.36, PLATEAU), (0.45, PLATEAU),
                             (0.47, 0.042), (0.482, 0.03), (0.488, 0.0), (0.49, -0.02)]]
cprof = catmull(cprof, 8)
base = to_object('CoronaBase', revolve([(p.x, p.y) for p in cprof], 0, TAU, 384), [M['base']])

TONGUES = 30
tongues = []
for i in range(TONGUES):
    th0 = TAU * i / TONGUES + random.uniform(-0.05, 0.05)
    r0 = 0.40
    r1 = random.uniform(0.72, 0.8) if i % 2 else random.uniform(0.85, 0.92)
    lean = random.choice([-1, 1]) * random.uniform(0.05, 0.16)
    wig = random.uniform(-0.08, 0.08)
    w0 = random.uniform(0.12, 0.14)
    z0 = PLATEAU - 0.002
    z1 = 0.012 + random.uniform(0, 0.025)
    S, SEC = 96, 24

    def centre(s):
        r = r0 + (r1 - r0) * s
        th = th0 + lean * s ** 1.6 + wig * math.sin(math.pi * s) * s
        z = z0 + (z1 - z0) * (1 - (1 - s) ** 1.5) + 0.02 * math.sin(math.pi * s)
        return Vector((r * math.cos(th), r * math.sin(th), z))

    home = centre(0)
    bm = bmesh.new()
    rings_v = []
    for k in range(S):
        s = k / S
        c = centre(s)
        tdir = (centre(min(1, s + 0.01)) - centre(max(0, s - 0.01))).normalized()
        side = Vector((0, 0, 1)).cross(tdir).normalized()
        w = w0 * (1 - s) ** 0.85 * (1 + 0.25 * math.sin(math.pi * s * 0.7)) + 0.001
        t = 0.002 + 0.032 * min(1, s / 0.3) ** 1.3 * (1 - s) ** 0.7
        ring = []
        for j in range(SEC):
            ph = TAU * j / SEC
            # A blade with a sharp ridge down its middle, flat underneath.
            up = math.copysign(1 - abs(math.cos(ph)), math.sin(ph))
            up = up if up > 0 else up * 0.25
            ring.append(bm.verts.new(c - home + side * (w / 2) * math.cos(ph) + Vector((0, 0, t / 2 * up))))
        rings_v.append(ring)
    tip = bm.verts.new(centre(1) - home)
    for k in range(S - 1):
        A, B = rings_v[k], rings_v[k + 1]
        for j in range(SEC):
            bm.faces.new((A[j], A[(j + 1) % SEC], B[(j + 1) % SEC], B[j]))
    for j in range(SEC):
        bm.faces.new((rings_v[-1][j], rings_v[-1][(j + 1) % SEC], tip))
    bm.faces.new(list(reversed(rings_v[0])))
    ob = to_object(f'Tongue_{i:02d}', bm, [M['corona']], loc=home, sharp=30)
    ob['lean'] = lean
    ob['th'] = th0
    tongues.append(ob)

tris = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in ALL)


# ---- Assembly ----
TINY = 0.0001


def key(ob, f, loc=None, rot=None, scl=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert('rotation_euler', frame=f)
    if scl is not None:
        ob.scale = scl if hasattr(scl, '__len__') else (scl, scl, scl)
        ob.keyframe_insert('scale', frame=f)


key(plate, 1, loc=(0, 0, -0.7))
key(plate, 22, loc=(0, 0, 0))

for i, ob in enumerate(rings):
    a = math.pi / 2 - TAU * (i + 0.5) / RING_N
    out = Vector((math.cos(a), math.sin(a), 0))
    s = 4 + int(i * 1.4)
    far = out * 0.8 + Vector((0, 0, 0.5))
    key(ob, 1, loc=far, rot=(0, 0, -0.5), scl=TINY)
    key(ob, s, loc=far, rot=(0, 0, -0.5), scl=TINY)
    key(ob, s + 6, scl=1.0)
    key(ob, s + 18, loc=out * -0.006, rot=(0, 0, 0))
    key(ob, s + 23, loc=(0, 0, 0))

# The sun spawns from its centre: three.js reveals the moon, the collar and the
# tongues behind one front running outward, while the moon's dome swells up
# out of its well. The flare lights as the front passes it.
key(moon, 1, loc=(0, 0, -0.03))
key(moon, 48, loc=(0, 0, -0.03))
key(moon, 78, loc=(0, 0, 0))
key(flare, 1, scl=TINY)
key(flare, 68, scl=TINY)
key(flare, 74, scl=1.4)
key(flare, 86, scl=1.0)
key(flare, END, scl=1.0)

bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format='GLB',
    export_apply=True,
    export_yup=True,
    export_animations=True,
    export_animation_mode='SCENE',
    export_force_sampling=True,
    export_frame_range=True,
    export_extras=False,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16,
    export_draco_normal_quantization=12,
    export_draco_texcoord_quantization=12,
)
print('wrote', OUT, len(ALL), 'parts', len(tongues), 'tongues', tris, 'triangles')

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.13, 0.13, 0.13, 1)
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.lens = 85
    scene.collection.objects.link(cam)
    cam.location = (2.2, -8.0, 1.6)
    cam.rotation_euler = Vector((-2.2, 8.0, -1.6)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    for name, loc, e in (('Key', (4, -6, 6), 4.0), ('Fill', (-5, -3, 1), 1.0), ('Rim', (-2, 5, 4), 3.0)):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = e
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.view_settings.view_transform = 'AgX'
    for f in [int(x) for x in (argv[2].split(',') if len(argv) > 2 else [str(END)])]:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(PREVIEW, f'n{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)
