# Shared parts for the Pillar family variants (pillar-cage, pillar-obelisk,
# pillar-monument). Each of those scripts execs this file first, so the three
# share the faithful Pillar's materials (blender/pillar.py: same names, so
# three.js remaps them the same way), its bevel settings and its export.
#
# Assemblies never scale a part: everything is keyed on location and rotation
# only, so a part flies in from off frame, rises from under a surface or
# slides along its own axis. Wipes are done in three.js.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PREVIEW = os.path.abspath(argv[1]) if len(argv) > 1 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
SEG = 5
GREEN = (0.0, 0.83, 0.34)
BLUE = (0.0, 0.35, 0.9)


def mat(name, color, metal=0.5, rough=0.3, emit=None, strength=0.0, alpha=1.0, transmission=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.05
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


M = {
    'panel': mat('M_Panel', (0.03, 0.036, 0.035), 0.55, 0.24, coat=0.6),
    'panel_mid': mat('M_PanelMid', (0.075, 0.085, 0.082), 0.6, 0.32, coat=0.4),
    'post': mat('M_Post', (0.018, 0.02, 0.02), 0.85, 0.3),
    'inner': mat('M_Inner', (0.008, 0.01, 0.01), 0.1, 0.8),
    'glass': mat('M_Glass', (0.3, 0.38, 0.35), 0.0, 0.04, alpha=0.3, transmission=0.9),
    'trim': mat('M_Trim', (0.045, 0.05, 0.05), 0.9, 0.18),
    'core': mat('M_Core', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 8.0),
    'ring': mat('M_Ring', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 6.0),
    'slit': mat('M_Slit', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 3.0),
    'slit2': mat('M_Slit2', (0.0, 0.08, 0.2), 0.0, 0.4, BLUE, 3.0),
    'cage': mat('M_Cage', (0.05, 0.058, 0.056), 0.75, 0.28),
}

PARTS = []


def faces_of(verts):
    vs = set(verts)
    return {f for v in vs for f in v.link_faces if all(x in vs for x in f.verts)}


def cube(bm, size, loc=(0, 0, 0), mi=0, rot=None):
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector(loc), rot, Vector(size)))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def cyl(bm, r, depth, loc, axis='X', mi=0, segs=20, r2=None):
    rot = {'X': Euler((0, math.pi / 2, 0)), 'Y': Euler((math.pi / 2, 0, 0)), 'Z': Euler((0, 0, 0))}[axis] if isinstance(axis, str) else axis
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                matrix=Matrix.LocRotScale(Vector(loc), rot, None))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def hexprism(bm, r0, r1, z0, z1, mi=0, rot=0.0, sides=6):
    """A frustum with flat sides; r is the corner radius."""
    if r0 == 0 or r1 == 0:
        apex = bm.verts.new((0, 0, z0 if r0 == 0 else z1))
        r, z = (r1, z1) if r0 == 0 else (r0, z0)
        ring = [bm.verts.new((r * math.cos(rot + k * 2 * math.pi / sides), r * math.sin(rot + k * 2 * math.pi / sides), z)) for k in range(sides)]
        up = r0 == 0
        fs = [bm.faces.new(ring if up else ring[::-1])]
        for k in range(sides):
            j = (k + 1) % sides
            fs.append(bm.faces.new((ring[j], ring[k], apex) if up else (ring[k], ring[j], apex)))
        for f in fs:
            f.material_index = mi
        return fs
    lo = [bm.verts.new((r0 * math.cos(rot + k * 2 * math.pi / sides), r0 * math.sin(rot + k * 2 * math.pi / sides), z0)) for k in range(sides)]
    hi = [bm.verts.new((r1 * math.cos(rot + k * 2 * math.pi / sides), r1 * math.sin(rot + k * 2 * math.pi / sides), z1)) for k in range(sides)]
    fs = [bm.faces.new(lo[::-1]), bm.faces.new(hi)]
    for k in range(sides):
        j = (k + 1) % sides
        fs.append(bm.faces.new((lo[k], lo[j], hi[j], hi[k])))
    for f in fs:
        f.material_index = mi
    return fs


def facing(fs, axis, sign=1, tol=0.9):
    for f in fs:
        f.normal_update()
    return [f for f in fs if f.normal[axis] * sign > tol]


def sides_of(fs, tol=0.6):
    for f in fs:
        f.normal_update()
    return [f for f in fs if abs(f.normal.z) < tol]


def bevel_apply(ob, bevel, seg, angle):
    if bevel:
        b = ob.modifiers.new('Bevel', 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(angle)
        b.use_clamp_overlap = True
        b.harden_normals = True
        b.miter_outer = 'MITER_ARC'
        b.profile = 0.5
    for p in ob.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for mod in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)


def obj(name, bm, mats, bevel=0.006, seg=SEG, angle=30, centre=True):
    """Makes a part. With centre, the mesh is moved so its origin is the
    middle of its bounds and the object sits where the mesh was."""
    me = bpy.data.meshes.new(name)
    off = Vector()
    if centre and bm.verts:
        lo = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts)))
        hi = Vector((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), max(v.co.z for v in bm.verts)))
        off = (lo + hi) / 2
        bmesh.ops.translate(bm, verts=bm.verts[:], vec=-off)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    bevel_apply(ob, bevel, seg, angle)
    ob.location = off
    PARTS.append(ob)
    return ob


def bar(bm, a, b, width, thick, out, mi=0, ext=0.0):
    """A flat strut from a to b: wide across the edge in the plane whose
    outward normal is out, thin along out."""
    a, b = Vector(a), Vector(b)
    d = (b - a)
    L = d.length
    x = d.normalized()
    z = out - x * out.dot(x)
    z.normalize()
    y = z.cross(x)
    rot = Matrix((x, y, z)).transposed().to_quaternion()
    return cube(bm, (L + ext, width, thick), (a + b) / 2, mi, rot)


def plane_fit(pts):
    c = sum(pts, Vector()) / len(pts)
    n = Vector()
    for i in range(len(pts)):
        n += (pts[i] - c).cross(pts[(i + 1) % len(pts)] - c)
    return c, n.normalized()


def flatten(pts):
    c, n = plane_fit(pts)
    return [p - n * (p - c).dot(n) for p in pts], c, n


def inset_poly(pts, d, n):
    """Moves each edge of a convex planar polygon inward by d."""
    k = len(pts)
    lines = []
    c = sum(pts, Vector()) / k
    for i in range(k):
        a, b = pts[i], pts[(i + 1) % k]
        e = (b - a).normalized()
        inn = n.cross(e)
        if inn.dot(c - a) < 0:
            inn = -inn
        lines.append((a + inn * d, e))
    out = []
    for i in range(k):
        p0, e0 = lines[i - 1]
        p1, e1 = lines[i]
        # p0 + s e0 = p1 + t e1, solved in the plane.
        w = p1 - p0
        cr = e0.cross(e1)
        s = w.cross(e1).dot(cr) / max(cr.length_squared, 1e-12)
        out.append(p0 + e0 * s)
    return out


def slab(bm, pts, n, thick, mi=0):
    """A flat plate over a planar polygon, thick along n, centred on it."""
    lo = [bm.verts.new(p - n * thick / 2) for p in pts]
    hi = [bm.verts.new(p + n * thick / 2) for p in pts]
    fs = []
    top = bm.faces.new(hi)
    top.normal_update()
    if top.normal.dot(n) < 0:
        bm.faces.remove(top)
        top = bm.faces.new(hi[::-1])
        fs.append(bm.faces.new(lo))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            fs.append(bm.faces.new((lo[j], lo[i], hi[i], hi[j])))
    else:
        fs.append(bm.faces.new(lo[::-1]))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            fs.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    fs.append(top)
    for f in fs:
        f.material_index = mi
    return fs, top


def voronoi(seeds, rect):
    cells = []
    for i, s in enumerate(seeds):
        cell = rect
        for j, o in enumerate(seeds):
            if i == j:
                continue
            mid = (s + o) / 2
            n = o - s
            out = []
            for k in range(len(cell)):
                a, b = cell[k], cell[(k + 1) % len(cell)]
                da, db = (a - mid).dot(n), (b - mid).dot(n)
                if da <= 0:
                    out.append(a)
                if (da <= 0) != (db <= 0):
                    out.append(a.lerp(b, da / (da - db)))
            cell = out
            if len(cell) < 3:
                break
        if len(cell) >= 3:
            cells.append(cell)
    return cells


def seeds_in(w, h, n, gap, z0=0.0):
    pts = []
    tries = 0
    while len(pts) < n and tries < 5000:
        tries += 1
        p = Vector((random.uniform(-w / 2, w / 2), random.uniform(z0, h)))
        if all((p - q).length > gap for q in pts):
            pts.append(p)
    return pts


def key(ob, f, loc=None, rot=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert('rotation_euler', frame=f)


def fly(ob, start, land, frm, spin=None, settle=0.0, axis=None):
    """Holds ob at frm until start, then brings it home by land, overshooting
    by settle along the approach so it seats rather than stops."""
    h = ob.location.copy()
    r0 = ob.rotation_euler.copy()
    s = Euler(spin) if spin is not None else r0
    key(ob, 1, loc=frm, rot=s)
    key(ob, start, loc=frm, rot=s)
    if settle:
        d = (h - Vector(frm)).normalized()
        key(ob, land - 5, loc=h + d * settle, rot=r0)
        key(ob, land, loc=h, rot=r0)
    else:
        key(ob, land, loc=h, rot=r0)


def triangles():
    t = 0
    for ob in PARTS:
        ob.data.calc_loop_triangles()
        t += len(ob.data.loop_triangles)
    return t


def export(out):
    bpy.ops.export_scene.gltf(
        filepath=out,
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
    print('wrote', out, len(PARTS), 'parts', triangles(), 'triangles', scene.frame_end, 'frames')


def preview(frames, centre_z=1.4, scale=3.6, front=False, az=45):
    if not PREVIEW:
        return
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (1, 1, 1, 1)
    bg.inputs['Strength'].default_value = 0.7
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = scale
    scene.collection.objects.link(cam)
    if front:
        cam.location = (0, -10, centre_z)
        cam.rotation_euler = (math.radians(90), 0, 0)
    else:
        a = math.radians(az)
        cam.location = (8.485 * math.sin(a), -8.485 * math.cos(a), 6.6 + centre_z - 0.2)
        cam.rotation_euler = (math.radians(54.7), 0, a)
    scene.camera = cam
    for name, loc, e in (('Key', (4, -2, 6), 4.0), ('Fill', (-4, -3, 2), 1.2), ('Rim', (-2, 5, 4), 2.5)):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = e
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = scene.render.resolution_y = 1000
    scene.view_settings.view_transform = 'AgX'
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(PREVIEW, f'f{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)
