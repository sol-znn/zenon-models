# Shared helpers for the Plasma family: plasma_lamp.py, plasma_orb.py,
# plasma_cell.py and plasma_fusion.py import this from beside them.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

TAU = math.tau


def setup(end):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = 1, end
    return scene


def args(default):
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = argv[0] if argv else default
    preview = os.path.abspath(argv[1]) if len(argv) > 1 else None
    frames = argv[2] if len(argv) > 2 else None
    return out, preview, frames


def mat(name, color, metal=0.0, rough=0.4, emit=None, strength=0.0):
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


def only(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def bevel(ob, width, seg=3, angle=30):
    b = ob.modifiers.new('Bevel', 'BEVEL')
    b.width = width
    b.segments = seg
    b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(angle)
    b.use_clamp_overlap = True
    b.harden_normals = True
    b.miter_outer = 'MITER_ARC'
    only(ob)
    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    return ob


def obj(name, bm, mats, parent=None, smooth=True, sharp=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sharp is not None:
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
                e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = smooth
    if parent:
        ob.parent = parent
    return ob


def faces_of(verts):
    vs = set(verts)
    return {f for v in vs for f in v.link_faces if all(x in vs for x in f.verts)}


def lathe(bm, profile, segs=128, mi=0, angle=TAU, a0=0.0, mis=None):
    """Revolves a closed (r, z) profile about Z. mis gives a material per
    profile edge, so a groove or a lit band can carry its own."""
    n = len(profile)
    rings = []
    steps = segs if abs(angle - TAU) < 1e-6 else segs + 1
    for s in range(steps):
        a = a0 + angle * s / segs
        c, si = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * c, r * si, z)) for r, z in profile])
    span = segs if steps == segs else segs
    for s in range(span):
        A, B = rings[s], rings[(s + 1) % steps]
        for k in range(n - 1):
            f = bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
            f.material_index = mis[k] if mis else mi
    return rings


def tube(bm, pts, radii, sides=8, mi=0, uv_along=None, cap=True):
    """A tube through pts with a radius per point; parallel-transport frames,
    so it does not twist. uv_along gives each ring's u (v runs round)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tans = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tans.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(up).normalized()
    rings = []
    for i in range(n):
        if i:
            axis = tans[i - 1].cross(tans[i])
            if axis.length > 1e-6:
                ang = tans[i - 1].angle(tans[i])
                nrm = (Matrix.Rotation(ang, 3, axis.normalized()) @ nrm).normalized()
        bin_ = tans[i].cross(nrm).normalized()
        r = radii[i]
        ring = []
        for k in range(sides):
            t = k / sides * TAU
            ring.append(bm.verts.new(pts[i] + (nrm * math.cos(t) + bin_ * math.sin(t)) * r))
        rings.append(ring)
    faces = []
    for i in range(n - 1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
            f.material_index = mi
            faces.append((f, i))
    if cap:
        for ring in (rings[0], rings[-1]):
            if radii[rings.index(ring)] > 1e-5:
                f = bm.faces.new(ring)
                f.material_index = mi
    if uv_along is not None:
        uv = bm.loops.layers.uv.verify()
        idx = {v: (i, k) for i, ring in enumerate(rings) for k, v in enumerate(ring)}
        for f, _ in faces:
            for l in f.loops:
                i, k = idx[l.vert]
                l[uv].uv = (uv_along[i], k / sides)
    return rings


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


def origin_to_bounds(obs):
    for ob in obs:
        only(ob)
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')


def tris(obs):
    return sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in obs if ob.type == 'MESH')


def export(out, animations=True):
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format='GLB',
        export_apply=True,
        export_yup=True,
        export_animations=animations,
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


def preview(scene, out_dir, frames, end, cam_loc=(0, -8.5, 0.6), target=(0, 0, 0), lens=60):
    if not out_dir:
        return
    os.makedirs(out_dir, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.02, 0.02, 1)
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.lens = lens
    scene.collection.objects.link(cam)
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    for name, loc, e in (('Key', (4, -6, 6), 4.0), ('Fill', (-5, -3, 1), 1.0), ('Rim', (-2, 5, 4), 3.0)):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = e
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = scene.render.resolution_y = 700
    scene.view_settings.view_transform = 'AgX'
    for f in [int(x) for x in (frames.split(',') if frames else [str(end)])]:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(out_dir, f'p{f:03d}.png')
        bpy.ops.render.render(write_still=True)
