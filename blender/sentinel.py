# The Syrius Sentinel: a dark gunmetal watcher with one green lens, and its assembly.
# blender -b --factory-startup --python blender/sentinel.py -- <out.glb>
#
# The finished pose follows the last frame of the Syrius clip: a small lens in a
# stepped bezel, five ribs around it, a bolted cap plate at the pole, and panel
# seams that stop short of the ribs. The sequence follows the clip: a green
# core, a shell of voronoi tiles with lit broken edges that flies in, the sphere
# closing under it, the tiles sinking, the ribs rising one after another and the
# lens lighting. Nothing appears by scaling up from nothing in view: tiles fly in
# from outside the frame, ribs, cap and lens rise out from under the surface,
# and the shell itself is wiped on in three.js. The organic shell the clip opens
# with is drawn by three.js too.
import bpy, bmesh, math, random, sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/sentinel.glb'
random.seed(42)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
scene.frame_start, scene.frame_end = 1, 150
GREEN = (0.0, 0.83, 0.34)
Z = Vector((0, 0, 1))
EYE = Vector((0, -1, 0))
TAU = 2 * math.pi


def mat(name, color, metal=0.5, rough=0.3, emit=None, strength=0.0):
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


M = {k: mat(f'M_{k}', *v) for k, v in {
    'Shell': ((0.06, 0.066, 0.064), 0.65, 0.38),
    'Cap': ((0.09, 0.096, 0.094), 0.75, 0.3),
    'Rib': ((0.06, 0.066, 0.064), 0.65, 0.34),
    'Bezel': ((0.12, 0.13, 0.13), 0.9, 0.22),
    'Bolt': ((0.14, 0.15, 0.15), 0.9, 0.25),
    'Groove': ((0.008, 0.01, 0.01), 0.4, 0.6),
    'Tile': ((0.04, 0.046, 0.045), 0.8, 0.25),
}.items()}
M['Lens'] = mat('M_Lens', (0.0, 0.2, 0.08), 0.0, 0.2, GREEN, 8.0)
M['Core'] = mat('M_Core', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 6.0)
M['TileEdge'] = mat('M_TileEdge', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 4.0)
M['Glass'] = mat('M_Glass', (0.1, 0.3, 0.2), 0.0, 0.05)
PARTS = []


def link(ob):
    if ob.name not in scene.collection.objects:
        scene.collection.objects.link(ob)
    return ob


def only(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def apply_all(ob):
    only(ob)
    for mod in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def finish(ob, mats, smooth=True, angle=None):
    link(ob)
    ob.data.materials.clear()
    for m in mats:
        ob.data.materials.append(M[m])
    for p in ob.data.polygons:
        p.use_smooth = smooth
    if angle is not None:
        only(ob)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
        apply_all(ob)
    PARTS.append(ob)
    return ob


def mesh_ob(name, build):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def basis(axis):
    u = Vector((1, 0, 0)) if abs(axis.x) < 0.9 else Vector((0, 1, 0))
    u = (u - axis * u.dot(axis)).normalized()
    return u, axis.cross(u)


def sph(axis, polar, phi, r=1.0):
    u, v = basis(axis)
    return (axis * math.cos(polar) + (u * math.cos(phi) + v * math.sin(phi)) * math.sin(polar)) * r


def lathe(name, axis, profile, steps, mats, smooth_angle=35):
    # profile: (rho, height, material) around `axis`, swept a full turn. Faces
    # look to the left of the profile walked away from the axis.
    u, v = basis(axis)

    def build(bm):
        rings = []
        for k in range(steps):
            a = k / steps * TAU
            d = u * math.cos(a) + v * math.sin(a)
            rings.append([bm.verts.new(d * rho + axis * h) for rho, h, _ in profile])
        for k in range(steps):
            r0, r1 = rings[k], rings[(k + 1) % steps]
            for i in range(len(profile) - 1):
                f = bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
                f.material_index = profile[i][2]
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)

    ob = mesh_ob(name, build)
    return finish(ob, mats, angle=smooth_angle)


def on_sphere(axis, polar0, polar1, n, height):
    # Profile following the unit sphere from polar0 to polar1 at radius 1 + height(t).
    out = []
    for i in range(n + 1):
        t = i / n
        p = polar0 + (polar1 - polar0) * t
        r = 1 + height(t)
        out.append((math.sin(p) * r, math.cos(p) * r, 0))
    return out


def tube(name, pts, radius, material, cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    ob = link(bpy.data.objects.new(name, cu))
    only(ob)
    bpy.ops.object.convert(target='MESH')
    return finish(ob, [material])


def ring(name, axis, polar, a0, a1, radius=0.006, r=1.0, material='Groove'):
    full = a1 - a0 >= TAU - 1e-6
    n = max(16, int(abs(a1 - a0) * math.sin(polar) * 180))
    pts = [sph(axis, polar, a0 + (a1 - a0) * i / n, r) for i in range(n if full else n + 1)]
    return tube(name, pts, radius, material, cyclic=full)


def meridian(name, phi, p0, p1, radius=0.006, r=1.0):
    n = max(12, int(abs(p1 - p0) * 120))
    return tube(name, [sph(Z, p0 + (p1 - p0) * i / n, phi, r) for i in range(n + 1)], radius, 'Groove')


def bolt(name, at, normal, r=0.016, h=0.012):
    def build(bm):
        m = Matrix.Translation(at) @ Z.rotation_difference(normal).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r * 0.8, depth=h, matrix=m)
        for f in bm.faces:
            f.normal_update()
        top = [f for f in bm.faces if f.normal.dot(normal) > 0.9]
        bmesh.ops.inset_individual(bm, faces=top, thickness=r * 0.35, depth=-h * 0.25)

    ob = mesh_ob(name, build)
    bv = ob.modifiers.new('Bevel', 'BEVEL')
    bv.width = r * 0.12
    bv.segments = 3
    bv.limit_method = 'ANGLE'
    bv.harden_normals = True
    apply_all(ob)
    return finish(ob, ['Bolt'], angle=40)


LENS_R = 0.13
SOCKET = LENS_R + 0.05
EYE_PHI = -math.pi / 2

# Shell with a socket for the lens bezel.
shell = mesh_ob('Shell', lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=256, v_segments=128, radius=1.0, calc_uvs=True))
cutter = mesh_ob('Cutter', lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=128, radius1=SOCKET, radius2=SOCKET, depth=0.3))
cutter.location = EYE
cutter.rotation_mode = 'QUATERNION'
cutter.rotation_quaternion = Z.rotation_difference(EYE)
bo = shell.modifiers.new('Socket', 'BOOLEAN')
bo.operation = 'DIFFERENCE'
bo.solver = 'EXACT'
bo.object = cutter
apply_all(shell)
bpy.data.objects.remove(cutter)
finish(shell, ['Shell'], angle=35)

# Lens bezel: a stepped metal funnel from the socket edge down to the lens.
pb = math.asin(SOCKET)
cb = math.cos(pb)
bezel_profile = [
    (SOCKET, cb - 0.004, 0), (SOCKET - 0.002, cb + 0.004, 0), (SOCKET - 0.008, cb + 0.008, 0),
    (SOCKET - 0.016, cb + 0.006, 0), (SOCKET - 0.02, cb - 0.004, 0), (SOCKET - 0.022, cb - 0.016, 0),
    (SOCKET - 0.03, cb - 0.02, 0), (SOCKET - 0.034, cb - 0.026, 0), (SOCKET - 0.036, cb - 0.04, 0),
    (LENS_R + 0.004, cb - 0.044, 0), (LENS_R, cb - 0.05, 0), (LENS_R - 0.004, cb - 0.06, 0),
]
bezel = lathe('Bezel', EYE, bezel_profile[::-1], 192, ['Bezel'], smooth_angle=30)

# Lens: a shallow glowing dome sitting in the bezel, under a glass cover.
lens_profile = [(LENS_R * math.sin(a), cb - 0.06 + 0.06 * math.cos(a), 0) for a in [i / 16 * math.pi / 2 for i in range(17)]]
lens = lathe('Lens', EYE, lens_profile, 96, ['Lens'])
glass_profile = [(LENS_R * 0.985 * math.sin(a), cb - 0.058 + 0.07 * math.cos(a), 0) for a in [i / 16 * math.pi / 2 for i in range(17)]]
glass = lathe('LensGlass', EYE, glass_profile, 96, ['Glass'])


# Five ribs around the lens: rounded bands proud of the shell.
def rib_height(h):
    return lambda t: -0.004 + (h + 0.004) * min(1, math.sin(math.pi * t) * 2.2) ** 0.6


ribs = []
for i in range(5):
    a = 0.215 + i * 0.075
    prof = on_sphere(EYE, a - 0.024, a + 0.024, 28, rib_height(0.013 - i * 0.0012))
    ribs.append(lathe(f'Rib_{i}', EYE, prof, 384, ['Rib'], smooth_angle=50))
    ring(f'RibGap_{i}', EYE, a + 0.0375, 0, TAU, 0.0045, 0.998)

# Cap plate at the pole, with a lip, a recessed groove, a hub and bolts.
CAP = 0.36


def cap_height(t):
    p = t * CAP
    if p < 0.05:
        return 0.016
    if p < 0.07:
        return 0.016 - (p - 0.05) / 0.02 * 0.006
    if p < 0.2:
        return 0.01
    if p < 0.215:
        return 0.002
    if p < CAP - 0.03:
        return 0.008
    if p < CAP - 0.012:
        return 0.011
    return 0.011 - (p - (CAP - 0.012)) / 0.012 * 0.016


cap = lathe('Cap', Z, on_sphere(Z, 0.0, CAP, 180, cap_height), 256, ['Cap'], smooth_angle=30)
for k in range(12):
    phi = k / 12 * TAU + 0.13
    n = sph(Z, CAP - 0.07, phi)
    bolt(f'CapBolt_{k}', n * 1.009, n)
for k in range(6):
    phi = k / 6 * TAU
    n = sph(Z, 0.12, phi)
    bolt(f'HubBolt_{k}', n * 1.009, n, r=0.011, h=0.008)
ring('CapGroove', Z, CAP + 0.01, 0, TAU, 0.008)
ring('Panel_0', Z, 0.6, EYE_PHI + 0.7, EYE_PHI + 2.4)
ring('Panel_1', Z, 0.6, EYE_PHI + 2.7, EYE_PHI + TAU - 0.5)

# Equator: a double seam that stops at the ribs, with bolts where seams meet.
for i, d in enumerate((-0.014, 0.014)):
    ring(f'Equator_{i}', Z, math.pi / 2 + d, EYE_PHI + 0.62, EYE_PHI + TAU - 0.62)
meridian('Seam_0', EYE_PHI + 0.7, 0.6, 1.2)
meridian('Seam_1', EYE_PHI + 2.4, 0.6, math.pi / 2 - 0.014)
meridian('Seam_2', EYE_PHI + 3.9, 0.6, 1.0)
ring('Panel_2', Z, 1.06, EYE_PHI + 2.4, EYE_PHI + 3.4)
ring('Panel_3', Z, 1.2, EYE_PHI + 0.7, EYE_PHI + 1.5)
meridian('Seam_3', EYE_PHI + 1.3, math.pi / 2 + 0.014, 2.3)
meridian('Seam_4', EYE_PHI + 4.6, math.pi / 2 + 0.014, 2.5)
ring('Bottom', Z, 2.55, 0, TAU, 0.008)
for k, (polar, phi) in enumerate([(0.6, EYE_PHI + 0.7), (0.6, EYE_PHI + 2.4), (0.6, EYE_PHI + 3.9), (1.06, EYE_PHI + 2.4),
                                  (math.pi / 2 + 0.06, EYE_PHI + 1.3), (math.pi / 2 + 0.06, EYE_PHI + 4.6), (math.pi / 2 - 0.06, EYE_PHI + 2.4)]):
    n = sph(Z, polar + 0.035, phi + 0.05)
    bolt(f'SeamBolt_{k}', n * 1.004, n, r=0.012, h=0.008)

# A small second light on the far side, in its own little bezel.
pip_axis = sph(Z, 1.68, EYE_PHI + 3.6)
pr = 0.035
pc = math.cos(math.asin(pr + 0.012))
pip_ring = lathe('PipRing', pip_axis, [(pr, pc - 0.004, 0), (pr + 0.004, pc + 0.006, 0), (pr + 0.012, pc + 0.005, 0), (pr + 0.014, pc - 0.004, 0)], 64, ['Bezel'])
pip = lathe('Pip', pip_axis, [(pr * math.sin(a), pc - 0.01 + 0.012 * math.cos(a), 0) for a in [i / 8 * math.pi / 2 for i in range(9)]], 48, ['Lens'])

core = mesh_ob('Core', lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.16))
finish(core, ['Core'])
CENTRED_END = len(PARTS)


# Voronoi tile shell that flies in first, its broken edges lit.
def tiles_build(bm):
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.012)
    cand = [e for e in bm.edges if len(e.link_faces) == 2]
    random.shuffle(cand)
    bmesh.ops.dissolve_edges(bm, edges=cand[: int(len(cand) * 0.42)])
    bmesh.ops.split_edges(bm, edges=bm.edges[:])


tiles_ob = mesh_ob('Tiles', tiles_build)
only(tiles_ob)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')
tiles = [o for o in scene.collection.objects if o.name.startswith('Tiles')]
for i, ob in enumerate(tiles):
    ob.name = f'Tile_{i:03d}'
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    for v in bm.verts:
        v.co = c + (v.co - c) * 0.92
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        v.co = v.co.normalized() * 1.012
    bm.to_mesh(ob.data)
    bm.free()
    so = ob.modifiers.new('Solid', 'SOLIDIFY')
    so.thickness = 0.035
    so.offset = -1
    so.material_offset_rim = 1
    so.use_rim = True
    bv = ob.modifiers.new('Bevel', 'BEVEL')
    bv.width = 0.004
    bv.segments = 2
    bv.limit_method = 'ANGLE'
    bv.angle_limit = math.radians(40)
    bv.harden_normals = True
    ob.data.materials.append(M['Tile'])
    ob.data.materials.append(M['TileEdge'])
    apply_all(ob)
    finish(ob, ['Tile', 'TileEdge'], angle=20)

for ob in tiles:
    only(ob)
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

scene.frame_set(1)


def key(ob, f, loc=None, scl=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
    if scl is not None:
        ob.scale = scl if hasattr(scl, '__len__') else (scl, scl, scl)
        ob.keyframe_insert('scale', frame=f)


TINY = 0.0001
O = Vector((0, 0, 0))

# The core is a light: it swells in, then goes out once the shell hides it.
key(core, 1, scl=TINY)
key(core, 12, scl=1.3)
key(core, 20, scl=1.0)
key(core, 104, scl=1.0)
key(core, 114, scl=TINY)

# Tiles fly in from outside the frame and later sink under the closed shell.
for ob in tiles:
    h = ob.location.copy()
    d = h.normalized()
    s = 34 + random.randint(0, 30)
    key(ob, 1, loc=h + d * 4.0)
    key(ob, s, loc=h + d * 4.0)
    key(ob, s + 24, loc=h - d * 0.004)
    key(ob, s + 28, loc=h)
    e = 104 + random.randint(0, 14)
    key(ob, e, loc=h)
    key(ob, e + 10, loc=h - d * 0.07)

# Ribs, cap, bolts and lens rise out from under the surface.
for i, ob in enumerate(ribs):
    s = 108 + i * 4
    key(ob, 1, loc=-EYE * 0.035)
    key(ob, s, loc=-EYE * 0.035)
    key(ob, s + 5, loc=EYE * 0.004)
    key(ob, s + 10, loc=O)
for ob in [cap] + [o for o in PARTS if 'Bolt' in o.name]:
    n = (sum((v.co for v in ob.data.vertices), Vector()) / len(ob.data.vertices)).normalized()
    sink = -n * (0.03 if ob is cap else 0.025)
    key(ob, 1, loc=sink)
    key(ob, 100, loc=sink)
    key(ob, 110, loc=O)
for ob in (bezel, lens, glass):
    key(ob, 1, loc=-EYE * 0.06)
    key(ob, 116, loc=-EYE * 0.06)
    key(ob, 128, loc=EYE * 0.006)
    key(ob, 136, loc=O)
for ob in (pip, pip_ring):
    key(ob, 1, loc=-pip_axis * 0.03)
    key(ob, 112, loc=-pip_axis * 0.03)
    key(ob, 124, loc=O)

tris = 0
for ob in PARTS:
    ob.data.calc_loop_triangles()
    tris += len(ob.data.loop_triangles)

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
print('wrote', OUT, len(PARTS), 'parts', len(tiles), 'tiles', tris, 'triangles')
