# The Syrius ZTS token as a high-detail coin, with its assembly animation.
# blender -b --factory-startup --python blender/zts.py -- <out.glb> [preview_dir] [frames]
#
# Built against the last frame of the Syrius clip (public/refs/syrius-zts/f045.png):
# a thick black rim with layered edges, a green ring sunk in a groove, a face
# of dense machined relief like a city seen from above, and ZTS in bold italic
# green. The clip assembles it from Voronoi shards sweeping in from the right
# with green broken edges, so the face is cut into shards that each carry
# their own relief, and every cut face is green: it shows while the shards
# fly and is buried once they close.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/zts.glb'
PREVIEW = os.path.abspath(argv[1]) if len(argv) > 1 else None
HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(2021)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
END = 120
scene.frame_start, scene.frame_end = 1, END
GREEN = (0.0, 0.83, 0.34)

R = 1.0
RF = 0.8
FACE = 0.08
RIM = 0.11
SEG = 3


def mat(name, color, metal=0.5, rough=0.3, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


M = {
    'plate': mat('M_Plate', (0.035, 0.033, 0.03), 0.6, 0.45),
    'relief': mat('M_Relief', (0.05, 0.047, 0.042), 0.6, 0.42),
    'hi': mat('M_ReliefHi', (0.08, 0.076, 0.068), 0.6, 0.36),
    'rim': mat('M_Rim', (0.012, 0.012, 0.012), 0.5, 0.3, coat=0.8),
    'cut': mat('M_Cut', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 4.0),
    'ring': mat('M_Ring', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 6.0),
    'glyph': mat('M_Glyph', (0.0, 0.2, 0.08), 0.0, 0.3, GREEN, 5.0),
}

coin = bpy.data.objects.new('Coin', None)
scene.collection.objects.link(coin)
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


def apply_mods(ob):
    only(ob)
    for mod in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)


def bevel(ob, width, seg, angle=35):
    b = ob.modifiers.new('Bevel', 'BEVEL')
    b.width = width
    b.segments = seg
    b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(angle)
    b.use_clamp_overlap = True
    b.harden_normals = True
    b.miter_outer = 'MITER_ARC'


def to_object(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    for m in mats:
        ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def faces_of(verts):
    vs = set(verts)
    return {f for v in vs for f in v.link_faces if all(x in vs for x in f.verts)}


def cube(bm, size, loc, mi, rz=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector(loc), Euler((0, 0, rz)), Vector(size)))
    for f in faces_of(ret['verts']):
        f.material_index = mi


def cyl(bm, r, h, loc, mi, segs=24, rot=None):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=h,
                                matrix=Matrix.LocRotScale(Vector(loc), rot or Euler((0, 0, 0)), None))
    for f in faces_of(ret['verts']):
        f.material_index = mi


# ---- Voronoi cells of the face plate ----
def clip(poly, s, o):
    mid = (s + o) / 2
    n = o - s
    out = []
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]
        da, db = (a - mid).dot(n), (b - mid).dot(n)
        if da <= 0:
            out.append(a)
        if (da <= 0) != (db <= 0):
            out.append(a.lerp(b, da / (da - db)))
    return out


disc = [Vector((math.cos(a) * RF, math.sin(a) * RF)) for a in (i / 96 * math.tau for i in range(96))]
seeds = []
while len(seeds) < 26:
    a = random.uniform(0, math.tau)
    r = math.sqrt(random.random()) * RF * 0.95
    p = Vector((math.cos(a) * r, math.sin(a) * r))
    if all((p - q).length > 0.2 for q in seeds):
        seeds.append(p)
cells = []
for i, s in enumerate(seeds):
    poly = disc
    for j, o in enumerate(seeds):
        if i != j:
            poly = clip(poly, s, o)
    cells.append(poly)


def inside(poly, p):
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]
        if (b - a).cross(p - a) < 0:
            return False
    return True


def cell_of(p):
    for i, poly in enumerate(cells):
        if inside(poly, p):
            return i
    return min(range(len(seeds)), key=lambda i: (seeds[i] - p).length)


# ---- Relief: a city seen from above. Big plates first, then blocks,
# terraces, vent grilles, a few drums, pipes and stud fields on top. ----
relief = [bmesh.new() for _ in cells]


def fits(x, y, hw, hh):
    return all(math.hypot(x + sx * hw, y + sy * hh) < RF - 0.025 for sx in (-1, 1) for sy in (-1, 1))


def spot(margin):
    for _ in range(40):
        a = random.uniform(0, math.tau)
        r = math.sqrt(random.random()) * (RF - 0.03)
        x, y = math.cos(a) * r, math.sin(a) * r
        if fits(x, y, margin, margin):
            return x, y
    return None


def bm_at(x, y):
    return relief[cell_of(Vector((x, y)))]


def layer(side, kind, n):
    z0 = FACE * side
    for _ in range(n):
        rz = random.choice([0, math.pi / 2])
        if kind == 'plate':
            w, h = random.uniform(0.12, 0.36), random.uniform(0.1, 0.3)
            at = spot(max(w, h) / 2)
            if not at:
                continue
            t = random.uniform(0.003, 0.007)
            cube(bm_at(*at), (w, h, t), (at[0], at[1], z0 + side * t / 2), 2, rz)
        elif kind == 'block':
            w, h = random.uniform(0.025, 0.13), random.uniform(0.025, 0.11)
            at = spot(max(w, h) / 2)
            if not at:
                continue
            t = random.uniform(0.008, 0.016)
            cube(bm_at(*at), (w, h, t), (at[0], at[1], z0 + side * t / 2), random.choice([2, 2, 3]), rz)
        elif kind == 'terrace':
            w, h = random.uniform(0.06, 0.14), random.uniform(0.05, 0.12)
            at = spot(max(w, h) / 2)
            if not at:
                continue
            for k in range(3):
                t = 0.007 * (k + 1)
                cube(bm_at(*at), (w * (1 - 0.25 * k), h * (1 - 0.25 * k), t), (at[0], at[1], z0 + side * t / 2), 2 + k % 2, rz)
        elif kind == 'vent':
            w, h = random.uniform(0.07, 0.17), random.uniform(0.05, 0.14)
            at = spot(max(w, h) / 2)
            if not at:
                continue
            bm = bm_at(*at)
            cube(bm, (w, h, 0.008), (at[0], at[1], z0 + side * 0.004), 2, rz)
            n = int((w - 0.012) / 0.011)
            for i in range(n):
                o = -w / 2 + 0.008 + i * 0.011
                d = Vector((o, 0)) if rz == 0 else Vector((0, o))
                size = (0.0045, h * 0.82, 0.006) if rz == 0 else (h * 0.82, 0.0045, 0.006)
                cube(bm, size, (at[0] + d.x, at[1] + d.y, z0 + side * 0.011), 3, 0)
        elif kind == 'drum':
            r = random.uniform(0.014, 0.04)
            at = spot(r)
            if not at:
                continue
            t = random.uniform(0.008, 0.016)
            cyl(bm_at(*at), r, t, (at[0], at[1], z0 + side * t / 2), 2, 20)
            cyl(bm_at(*at), r * 0.55, 0.004, (at[0], at[1], z0 + side * (t + 0.002)), 3, 16)
        elif kind == 'pipe':
            L = random.uniform(0.1, 0.28)
            r = random.uniform(0.005, 0.009)
            at = spot(L / 2)
            if not at:
                continue
            cyl(bm_at(*at), r, L, (at[0], at[1], z0 + side * r), 3, 12, Euler((0, math.pi / 2, rz)))
        elif kind == 'studs':
            at = spot(0.04)
            if not at:
                continue
            for i in range(3):
                for j in range(2):
                    cube(bm_at(*at), (0.012, 0.012, 0.008), (at[0] + (i - 1) * 0.02, at[1] + (j - 0.5) * 0.02, z0 + side * 0.004), 3, 0)


for side, k in ((1, 1.0), (-1, 0.6)):
    for kind, n in (('plate', 70), ('block', 260), ('terrace', 40), ('vent', 45), ('drum', 22), ('pipe', 26), ('studs', 18)):
        layer(side, kind, int(n * k))

# ---- Shards: each cell's prism joined with its relief ----
shards = []
for i, poly in enumerate(cells):
    bm = bmesh.new()
    top = [bm.verts.new((p.x, p.y, FACE)) for p in poly]
    bot = [bm.verts.new((p.x, p.y, -FACE)) for p in poly]
    bm.faces.new(top).material_index = 0
    bm.faces.new(list(reversed(bot))).material_index = 0
    n = len(poly)
    for k in range(n):
        f = bm.faces.new((bot[k], bot[(k + 1) % n], top[(k + 1) % n], top[k]))
        f.material_index = 1
    prism = to_object(f'Shard_{i:02d}', bm, [M['plate'], M['cut'], M['relief'], M['hi']])
    for p in prism.data.polygons:
        p.use_smooth = False
    rel = to_object(f'Relief_{i:02d}', relief[i], [M['plate'], M['cut'], M['relief'], M['hi']])
    bevel(rel, 0.002, 2)
    apply_mods(rel)
    only(prism)
    rel.select_set(True)
    bpy.ops.object.join()
    shards.append(prism)

# ---- Rim: a revolved profile in sixteen segments, ring sunk in its groove ----
PROFILE = [
    (0.80, 0.08), (0.80, 0.11), (0.845, 0.11), (0.845, 0.098), (0.875, 0.098), (0.875, 0.11), (0.985, 0.11),
    (1.0, 0.095), (1.0, 0.062), (0.99, 0.055), (1.0, 0.048), (1.0, 0.007), (0.99, 0.0), (1.0, -0.007),
    (1.0, -0.048), (0.99, -0.055), (1.0, -0.062), (1.0, -0.095), (0.985, -0.11), (0.875, -0.11),
    (0.875, -0.098), (0.845, -0.098), (0.845, -0.11), (0.80, -0.11), (0.80, -0.08),
]
NR = 16
rims = []
for s in range(NR):
    a0 = s / NR * math.tau
    span = math.tau / NR
    bm = bmesh.new()
    vs = [bm.verts.new((r * math.cos(a0), r * math.sin(a0), z)) for r, z in PROFILE]
    face = bm.faces.new(vs)
    face.material_index = 0
    ret = bmesh.ops.spin(bm, geom=[face] + vs + list(face.edges), cent=(0, 0, 0), axis=(0, 0, 1), angle=span, steps=24, use_duplicate=False)
    face.material_index = 1
    for g in ret['geom_last']:
        if isinstance(g, bmesh.types.BMFace):
            g.material_index = 1
    for z in (0.104, -0.104):
        circ = []
        for k in range(10):
            t = k / 10 * math.tau
            r = 0.86 + math.cos(t) * 0.011
            circ.append(bm.verts.new((r * math.cos(a0), r * math.sin(a0), z + math.sin(t) * 0.011)))
        cf = bm.faces.new(circ)
        cf.material_index = 2
        rr = bmesh.ops.spin(bm, geom=[cf] + circ + list(cf.edges), cent=(0, 0, 0), axis=(0, 0, 1), angle=span, steps=24, use_duplicate=False)
        for g in rr['geom_last']:
            if isinstance(g, bmesh.types.BMFace):
                g.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for e in bm.edges:
        if len(e.link_faces) == 2 and (e.calc_face_angle(0) > math.radians(30) or any(f.material_index == 1 for f in e.link_faces)):
            e.smooth = False
    rims.append(to_object(f'Rim_{s:02d}', bm, [M['rim'], M['cut'], M['ring']]))

# ---- ZTS in Space Grotesk Bold, sheared to the italic of the render ----
font = bpy.data.fonts.load(os.path.join(HERE, 'fonts', 'SpaceGrotesk-Bold.ttf'))
glyphs = []
for side in (1, -1):
    cu = bpy.data.curves.new(f'ZTS_{side}', 'FONT')
    cu.body = 'ZTS'
    cu.font = font
    cu.size = 0.7
    cu.shear = 0.24
    cu.space_character = 1.06
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = 0.016
    cu.bevel_depth = 0.004
    cu.bevel_resolution = 2
    cu.resolution_u = 10
    tx = link(bpy.data.objects.new(f'ZTS_{side}', cu))
    tx.location = (0.0, -0.02, side * (FACE + 0.034))
    if side < 0:
        tx.rotation_euler = (0, math.pi, 0)
    only(tx)
    bpy.ops.object.convert(target='MESH')
    tx = bpy.context.active_object
    tx.data.materials.clear()
    tx.data.materials.append(M['glyph'])
    only(tx)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0002)
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = sorted([o for o in bpy.context.selected_objects], key=lambda o: sum((o.matrix_world @ v.co).x for v in o.data.vertices) / len(o.data.vertices) * side)
    for k, o in enumerate(parts):
        o.name = f'Glyph_{"F" if side > 0 else "B"}{k}'
        o.data.name = o.name
        for p in o.data.polygons:
            p.use_smooth = True
        glyphs.append(o)

ALL = shards + rims + glyphs
for ob in ALL:
    only(ob)
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
for ob in ALL:
    ob.parent = coin
coin.rotation_euler = (math.pi / 2, 0, 0)

tris = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in ALL)

# ---- Assembly: shards and rim sweep in from the right, the letters land last ----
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


def sweep_start(x):
    return 1 + int((1 - (x + R) / (2 * R)) * 56)


for ob in shards + rims:
    h = ob.location.copy()
    r0 = ob.rotation_euler.copy()
    s = sweep_start(h.x) + random.randint(0, 6)
    far = h + Vector((random.uniform(1.6, 2.4), random.uniform(-0.5, 0.5), random.uniform(-0.6, 0.9)))
    spin = Euler((random.uniform(-2, 2), random.uniform(-2, 2), random.uniform(-2, 2)))
    key(ob, 1, loc=far, rot=spin, scl=TINY)
    key(ob, s, loc=far, rot=spin, scl=TINY)
    key(ob, s + 7, scl=1.0)
    key(ob, s + 24, loc=h + Vector((0.03, 0, 0.02)), rot=r0)
    key(ob, s + 30, loc=h)

for ob in glyphs:
    h = ob.location.copy()
    s = sweep_start(h.x) + 22
    up = Vector((0, 0, 0.5 if h.z > 0 else -0.5))
    key(ob, 1, loc=h + up, scl=TINY)
    key(ob, s, loc=h + up, scl=TINY)
    key(ob, s + 6, scl=1.3)
    key(ob, s + 18, loc=h, scl=1.0)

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
print('wrote', OUT, len(shards), 'shards', len(rims), 'rim', len(glyphs), 'glyphs', tris, 'triangles')

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.13, 0.13, 0.13, 1)
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.lens = 85
    scene.collection.objects.link(cam)
    cam.location = (4.2, -7.5, 1.5)
    cam.rotation_euler = Vector((-4.2, 7.5, -1.5)).to_track_quat('-Z', 'Y').to_euler()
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
        scene.render.filepath = os.path.join(PREVIEW, f'z{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)
