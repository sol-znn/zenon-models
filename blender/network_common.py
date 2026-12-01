# Shared parts for the network and satellite bakes: materials, bevelled
# solids, lathes, swept tubes that carry their own draw-on data, and the glTF
# export. Started as a copy of ledger_common.py so the groups bake apart.
#
# Positions are written in three.js axes (x right, y up, z toward the viewer)
# and turned into Blender's Z-up axes here, so the GLB's front faces +Z.
#
# Links are drawn on in three.js by one shader. Each vertex carries a UV:
# u runs 0 to 1 along the link, v is the frame its drawing starts, over
# START_SCALE. glTF flips v, so the page reads start = (1 - v) * START_SCALE.
import bpy, bmesh, math
from mathutils import Vector, Matrix

START_SCALE = 400.0


def V(x, y, z=0.0):
    return Vector((x, -z, y))


def reset(end):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = 1, end
    return scene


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


def faces_of(verts):
    vs = set(verts)
    return {f for v in vs for f in v.link_faces if all(x in vs for x in f.verts)}


def cube(bm, size, loc=(0, 0, 0), mi=0, rot=None):
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector(loc), rot, Vector(size)))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def cyl(bm, r, depth, loc=(0, 0, 0), mi=0, segs=24, rot=None, r2=None):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                matrix=Matrix.LocRotScale(Vector(loc), rot, None))
    fs = faces_of(ret['verts'])
    for f in fs:
        f.material_index = mi
    return fs


def facing(fs, axis, sign=1):
    for f in fs:
        f.normal_update()
    return [f for f in fs if f.normal[axis] * sign > 0.9]


def make(name, bm, mats, bevel=0.0, seg=3, angle=30, parent=None, smooth=True):
    """An object from a bmesh; a bevel is applied with hardened normals so
    flat faces stay flat and only the rounded edges shade."""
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
        for o in bpy.context.selected_objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.modifier_apply(modifier=b.name)
        ob.select_set(False)
    if parent:
        ob.parent = parent
    return ob


def instance(name, src, loc, rot=(0, 0, 0), parent=None):
    """A linked copy: the GLB stores the mesh once."""
    ob = bpy.data.objects.new(name, src.data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return ob


def empty(name, parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def frames_along(pts):
    """Parallel-transport frames along a polyline (Blender vectors)."""
    n = len(pts)
    tans = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        tans.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nor = tans[0].cross(ref).normalized()
    out = []
    for i in range(n):
        if i:
            nor = nor - tans[i] * nor.dot(tans[i])
            if nor.length < 1e-6:
                nor = tans[i].orthogonal()
            nor.normalize()
        out.append((tans[i], nor, tans[i].cross(nor).normalized()))
    return out


class Tube:
    """Swept tubes gathered into one mesh. Each tube gets per-vertex draw-on
    UVs and an optional colour per sample."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()
        self.vdata = {}
        self.cols = {}

    def add(self, pts, radius, sides=8, start=0.0, colors=None, mi=0, caps=True, along=None):
        bm = self.bm
        P = [p if isinstance(p, Vector) else V(*p) for p in pts]
        L = [0.0]
        for i in range(1, len(P)):
            L.append(L[-1] + (P[i] - P[i - 1]).length)
        total = L[-1] or 1.0
        fr = frames_along(P)
        rings = []
        for i, p in enumerate(P):
            t, n, b = fr[i]
            r = radius(L[i] / total) if callable(radius) else radius
            u = along[i] if along else L[i] / total
            ring = []
            for k in range(sides):
                a = math.tau * k / sides
                v = bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * r)
                self.vdata[v] = (u, start / START_SCALE)
                if colors:
                    self.cols[v] = colors[i]
                ring.append(v)
            rings.append(ring)
        faces = []
        for i in range(len(rings) - 1):
            A, B = rings[i], rings[i + 1]
            for k in range(sides):
                faces.append(bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k])))
        if caps:
            for end, ring in ((0, rings[0]), (1, rings[-1])):
                t = fr[0 if end == 0 else -1][0] * (-1 if end == 0 else 1)
                c = bm.verts.new(P[0 if end == 0 else -1] + t * (radius(end) if callable(radius) else radius) * 0.6)
                self.vdata[c] = (0.0 if end == 0 else 1.0, start / START_SCALE)
                if colors:
                    self.cols[c] = colors[0 if end == 0 else -1]
                for k in range(sides):
                    q = (ring[k], ring[(k + 1) % sides], c) if end else (ring[(k + 1) % sides], ring[k], c)
                    faces.append(bm.faces.new(q))
        for f in faces:
            f.material_index = mi
            f.smooth = True
        return faces

    def build(self, name, mats, parent=None):
        bm = self.bm
        for f in bm.faces:
            for lp in f.loops:
                lp[self.uv].uv = self.vdata.get(lp.vert, (0.0, 0.0))
        bm.verts.index_update()
        order = list(bm.verts)
        cols = [self.cols.get(v) for v in order] if self.cols else None
        ob = make(name, bm, mats, parent=parent)
        if cols:
            attr = ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            for i, c in enumerate(cols):
                attr.data[i].color = (*(c or (1, 1, 1)), 1.0)
            ob.data.color_attributes.active_color = attr
        return ob


def set_uv_all(ob, u, v):
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    for d in me.uv_layers.active.data:
        d.uv = (u, v)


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


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def export(path, colors=False):
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        export_apply=True,
        export_yup=True,
        export_animations=True,
        export_animation_mode='SCENE',
        export_force_sampling=True,
        export_frame_range=True,
        export_extras=False,
        export_vertex_color='ACTIVE' if colors else 'NONE',
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=16,
        export_draco_normal_quantization=12,
        export_draco_texcoord_quantization=14,
        export_draco_color_quantization=10,
    )


def triangles():
    return sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in bpy.data.objects if ob.type == 'MESH' and ob.users)


def lathe(bm, profile, steps, mi=0, axis=None, origin=None, phase=0.0):
    """A solid of revolution about `axis` (Blender vector, default Z) through
    `origin`; profile is (rho, h) pairs walked away from the axis. Faces take
    material index mi, or profile[i][2] when the pair carries one."""
    axis = (axis or Vector((0, 0, 1))).normalized()
    origin = origin or Vector((0, 0, 0))
    u = Vector((1, 0, 0)) if abs(axis.x) < 0.9 else Vector((0, 1, 0))
    u = (u - axis * u.dot(axis)).normalized()
    v = axis.cross(u)
    rings = []
    for k in range(steps):
        a = phase + k / steps * math.tau
        d = u * math.cos(a) + v * math.sin(a)
        rings.append([bm.verts.new(origin + d * p[0] + axis * p[1]) for p in profile])
    out = []
    for k in range(steps):
        r0, r1 = rings[k], rings[(k + 1) % steps]
        for i in range(len(profile) - 1):
            if profile[i][0] < 1e-7 and profile[i + 1][0] < 1e-7:
                continue
            f = bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
            f.material_index = profile[i][2] if len(profile[i]) > 2 else mi
            out.append(f)
    bmesh.ops.remove_doubles(bm, verts=[x for r in rings for x in r], dist=1e-7)
    return [f for f in out if f.is_valid]


def paint(ob, fn):
    """A point colour per vertex from fn(local position), for gradients."""
    me = ob.data
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        attr.data[i].color = (*fn(v.co), 1.0)
    me.color_attributes.active_color = attr
    return ob


def aurora(t):
    """The zenon.network band gradient: #3CFF5E, #0058BF, #F91690 (linear)."""
    stops = [(0.0, (0.045, 1.0, 0.11)), (0.49, (0.0, 0.097, 0.52)), (1.0, (0.95, 0.008, 0.28))]
    t = min(1.0, max(0.0, t))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            u = (t - a) / (b - a)
            return tuple(ca[i] + (cb[i] - ca[i]) * u for i in range(3))
    return stops[-1][1]
