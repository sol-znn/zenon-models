# The ZN mark in two builds: the zenon.network logo as a machined solid, and a neon sign of it.
# blender -b --factory-startup --python blender/znn.py -- <logo|neon> <out.glb> [preview_dir] [frames]
#
# Both trace the outline in src/lib/zn.ts (48 x 77 units, 2 scene units tall),
# snapped to the nearest hundredth where the SVG is off by one, so joints line
# up. The logo is one solid cut along mitred joints into six strokes: the cut
# faces are green and only show while a stroke is in flight. The neon follows
# the outline in seven glass tubes, each ending in a bend into a rubber
# electrode boot, the way a sign shop bends them.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = argv[0] if argv else 'logo'
OUT = argv[1] if len(argv) > 1 else f'public/models/znn-{MODE}.glb'
PREVIEW = os.path.abspath(argv[2]) if len(argv) > 2 else None
random.seed(77)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
GREEN = (0.0, 0.83, 0.34)

ZW, ZH = 48.0, 77.0
K = 2.0 / ZH
OUTER = [(0, 0), (48, 0), (48, 9.3), (15.75, 29.93), (48, 29.93), (48, 77), (39.47, 77),
         (8.37, 52.86), (8.37, 77), (0, 77), (0, 28.63), (30.87, 9.43), (0, 9.43)]
HOLE = [(39.47, 39.3), (39.47, 64.46), (8.37, 39.3)]


def uv(p):
    return Vector(((p[0] - ZW / 2) * K, (ZH / 2 - p[1]) * K))


def area(loop):
    return sum(a.x * b.y - b.x * a.y for a, b in zip(loop, loop[1:] + loop[:1])) / 2


def oriented(loop, ccw):
    loop = [uv(p) for p in loop]
    return loop if (area(loop) > 0) == ccw else loop[::-1]


def cross(a, b):
    return a.x * b.y - a.y * b.x


def left(t):
    return Vector((-t.y, t.x))


def isect(p, a, q, b):
    den = cross(a, b)
    if abs(den) < 1e-9:
        return p.copy()
    return p + a * (cross(q - p, b) / den)


ARC = 16


def miter_poly(loop, d):
    n = len(loop)
    res = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        a = (p1 - p0).normalized()
        b = (p2 - p1).normalized()
        res.append(isect(p1 + left(a) * d, a, p1 + left(b) * d, b))
    return res


def ring(loop, d, r=0.0, rf=0.0):
    """Exact inset of a polygon with filleted corners: solid on the left of the loop."""
    n = len(loop)
    out = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        a = (p1 - p0).normalized()
        b = (p2 - p1).normalized()
        na, nb = left(a), left(b)
        turn = math.atan2(cross(a, b), a.dot(b))
        if turn >= 0:
            if d < r:
                c = isect(p1 + na * r, a, p1 + nb * r, b)
                rho = r - d
                for j in range(ARC + 1):
                    ang = turn * j / ARC
                    v = -na
                    out.append(c + Vector((v.x * math.cos(ang) - v.y * math.sin(ang), v.x * math.sin(ang) + v.y * math.cos(ang))) * rho)
            else:
                m = isect(p1 + na * d, a, p1 + nb * d, b)
                out.extend(m.copy() for _ in range(ARC + 1))
        else:
            c = isect(p1 - na * rf, a, p1 - nb * rf, b)
            rho = rf + d
            for j in range(ARC + 1):
                ang = turn * j / ARC
                v = na
                out.append(c + Vector((v.x * math.cos(ang) - v.y * math.sin(ang), v.x * math.sin(ang) + v.y * math.cos(ang))) * rho)
    return out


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


def link(ob):
    if ob.name not in scene.collection.objects:
        scene.collection.objects.link(ob)
    return ob


def to_object(name, bm, mats, smooth_angle=None):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    if smooth_angle is not None:
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(smooth_angle):
                e.smooth = False
            elif e.link_faces[0].material_index != e.link_faces[1].material_index:
                e.smooth = False
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    for m in mats:
        ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def tris_of(obs):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for ob in obs:
        if ob.type == 'MESH':
            me = ob.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
            ob.evaluated_get(dg).to_mesh_clear()
    return n



def ease_back(ob):
    act = ob.animation_data.action if ob.animation_data else None
    if not act:
        return
    curves = []
    if hasattr(act, 'fcurves'):
        curves = list(act.fcurves)
    else:
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    for fc in curves:
        kps = list(fc.keyframe_points)
        for kp in kps[:-1]:
            if kp.interpolation != 'CONSTANT' and kp.co[1] != kps[kps.index(kp) + 1].co[1]:
                kp.interpolation = 'BACK'
                kp.easing = 'EASE_OUT'
                kp.back = 1.25


def export(path, extra=None):
    kw = dict(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
              export_animations=True, export_animation_mode='SCENE', export_force_sampling=True,
              export_frame_range=True, export_extras=False,
              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
              export_draco_position_quantization=16, export_draco_normal_quantization=12,
              export_draco_texcoord_quantization=12, export_draco_color_quantization=10)
    kw.update(extra or {})
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        for k in ('export_vertex_color', 'export_draco_color_quantization'):
            kw.pop(k, None)
        kw['export_colors'] = True
        bpy.ops.export_scene.gltf(**kw)


def preview(end, dist=7.5):
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.1, 0.1, 0.1, 1)
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.lens = 85
    scene.collection.objects.link(cam)
    d = Vector((2.4, -7.2, 1.2)).normalized() * dist
    cam.location = d
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    for name, loc, e in (('Key', (4, -6, 6), 4.0), ('Fill', (-5, -3, 1), 1.0), ('Rim', (-2, 5, 4), 3.0)):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = e
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = scene.render.resolution_y = 800
    scene.view_settings.view_transform = 'AgX'
    for f in [int(x) for x in (argv[3].split(',') if len(argv) > 3 else [str(end)])]:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(PREVIEW, f'{MODE}{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)


OUT_L = oriented(OUTER, True)
HOLE_L = oriented(HOLE, False)


# ---------------------------------------------------------------- logo
def build_logo():
    END = 96
    scene.frame_start, scene.frame_end = 1, END
    M = [
        mat('M_Plate', (0.16, 0.9, 0.07), 0.15, 0.3),
        mat('M_Body', (0.04, 0.3, 0.03), 0.6, 0.3),
        mat('M_Line', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 5.0),
        mat('M_Groove', (0.01, 0.04, 0.01), 0.4, 0.6),
        mat('M_Back', (0.02, 0.03, 0.025), 0.7, 0.45),
        mat('M_Cut', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 4.0),
    ]
    PLATE, BODY, LINE, GROOVE, BACK, CUT = range(6)

    prof = []  # (inset, depth, material of the band to the next point)

    def arc(cx, cy, r, a0, a1, n, mi):
        for j in range(n + 1):
            a = a0 + (a1 - a0) * j / n
            prof.append((cx + r * math.cos(a), cy + r * math.sin(a), mi))

    arc(0.034, -0.182, 0.008, -math.pi / 2, -math.pi, 8, PLATE)
    prof.append((0.034, -0.16, LINE))
    prof.append((0.026, -0.16, BODY))
    prof.append((0.026, -0.17, BODY))
    arc(0.02, -0.15, 0.02, -math.pi / 2, -math.pi, 16, BODY)
    for y in [-0.105 + 0.042 * i for i in range(6)]:
        prof.append((0.0, y - 0.005, GROOVE))
        prof.append((0.005, y - 0.0018, GROOVE))
        prof.append((0.005, y + 0.0018, GROOVE))
        prof.append((0.0, y + 0.005, BODY))
    arc(0.02, 0.15, 0.02, math.pi, math.pi / 2, 16, BACK)
    prof.append((0.046, 0.17, BACK))
    prof.append((0.052, 0.163, BACK))
    prof[-1] = (prof[-1][0], prof[-1][1], BACK)

    R_CONVEX, R_REFLEX = 0.02, 0.004
    bm = bmesh.new()
    for lp in (OUT_L, HOLE_L):
        rings = []
        for d, y, _ in prof:
            pts = ring(lp, d, R_CONVEX, R_REFLEX)
            rings.append([bm.verts.new((p.x, y, p.y)) for p in pts])
        n = len(rings[0])
        for j in range(len(rings) - 1):
            a, b = rings[j], rings[j + 1]
            for i in range(n):
                f = bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
                f.material_index = prof[j][2]
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
    y_front, y_back = prof[0][1], prof[-1][1]

    def cap(y0, mi, want_y):
        edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.y - y0) < 1e-5 for v in e.verts)]
        res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
        faces = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        for f in faces:
            f.material_index = mi
            f.normal_update()
            if f.normal.y * want_y < 0:
                f.normal_flip()

    cap(y_front, PLATE, -1)
    cap(y_back, BACK, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    joints = [((30.87, 9.43), (48, 0)), ((0, 28.63), (15.75, 29.93)), ((8.37, 30), (8.37, 60)),
              ((39.47, 39.3), (48, 29.93)), ((39.47, 40), (39.47, 70))]
    planes = []
    for a, b in joints:
        pa, pb = uv(a), uv(b)
        dvec = (pb - pa).normalized()
        nrm = Vector((-dvec.y, 0, dvec.x))
        co = Vector((pa.x, 0, pa.y))
        planes.append((co, nrm))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=nrm)

    def region(x, y):
        a, b = Vector((30.87, 9.43)), Vector((48, 0))
        c1 = cross(b - a, Vector((x, y)) - a)
        if y <= 9.43 + 0.02 and c1 < 0:
            return 'Top'
        yj2 = 28.63 + 1.3 * x / 15.75
        if (x <= 15.75 and y < yj2) or (x > 15.75 and y < 29.93 - 1e-3):
            return 'Diag'
        if x <= 8.37 + 1e-3:
            return 'Left'
        yj4 = 39.3 - (x - 39.47) * (9.37 / 8.53)
        if x >= 39.47 - 1e-3 and y >= yj4 - 1e-3:
            return 'Right'
        if y <= 39.3 + 1e-2:
            return 'Mid'
        return 'NDiag'


    def label(f):
        c = f.calc_center_median()
        return region(c.x / K + ZW / 2, ZH / 2 - c.z / K)

    pieces = []
    for name in ('Left', 'Top', 'Diag', 'Mid', 'Right', 'NDiag'):
        pb_ = bm.copy()
        kill = [f for f in pb_.faces if label(f) != name]
        bmesh.ops.delete(pb_, geom=kill, context='FACES')
        loose = [v for v in pb_.verts if not v.link_faces]
        bmesh.ops.delete(pb_, geom=loose, context='VERTS')
        boundary = [e for e in pb_.edges if e.is_boundary]
        if boundary:
            res = bmesh.ops.holes_fill(pb_, edges=boundary, sides=0)
            new = list(res['faces'])
            for f in new:
                f.material_index = CUT
                f.smooth = False
            for f in list(new):
                both = [v for v in f.verts if sum(abs((v.co - co).dot(nr)) < 1e-5 for co, nr in planes) >= 2]
                if len(both) == 2:
                    bmesh.ops.connect_verts(pb_, verts=both)
        bmesh.ops.recalc_face_normals(pb_, faces=pb_.faces[:])
        ob = to_object(f'Stroke_{name}', pb_, M, smooth_angle=40)
        for p in ob.data.polygons:
            if p.material_index == CUT:
                p.use_smooth = False
        pieces.append(ob)
    bm.free()

    for ob in pieces:
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        ob.select_set(False)

    paths = {
        'Left': ((0, 0.4, -5.6), (0.4, 0, 0.3)),
        'Top': ((0.3, 0.3, 4.0), (-0.5, 0.2, 0)),
        'Diag': ((4.2, 0.5, 3.0), (0.3, -0.6, 0.4)),
        'Mid': ((4.6, -0.6, 0.2), (0, 0.8, -0.3)),
        'Right': ((3.6, 0.4, -3.6), (-0.4, 0, 0.6)),
        'NDiag': ((-3.4, -2.6, -2.2), (0.6, 0.4, -0.5)),
    }
    for i, ob in enumerate(pieces):
        name = ob.name.split('_')[1]
        off, rot = paths[name]
        home = ob.location.copy()
        s = 1 + i * 7
        ob.rotation_mode = 'XYZ'
        for f, loc, r in ((1, home + Vector(off), rot), (s, home + Vector(off), rot), (s + 26, home, (0, 0, 0))):
            ob.location = loc
            ob.rotation_euler = r
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('rotation_euler', frame=f)
        ob.keyframe_insert('location', frame=END)
        ob.keyframe_insert('rotation_euler', frame=END)
        ease_back(ob)

    tris = tris_of(pieces)
    export(OUT)
    print('wrote', OUT, len(pieces), 'strokes', tris, 'triangles')
    if PREVIEW:
        preview(END)


# ---------------------------------------------------------------- neon
def cyl(bm, r, depth, loc, axis, mi, segs=24, r2=None):
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                matrix=Matrix.LocRotScale(Vector(loc), q, None))
    vs = set(ret['verts'])
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mi
    return ret


def torus(bm, c, axis, R, r, mi, segs=40, rsegs=12, sz=1.0):
    axis = Vector(axis).normalized()
    u = Vector((1, 0, 0)) if abs(axis.x) < 0.9 else Vector((0, 1, 0))
    u = (u - axis * u.dot(axis)).normalized()
    w = axis.cross(u)
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        d = u * math.cos(a) + w * math.sin(a) * sz
        dn = (u * math.cos(a) + w * math.sin(a)).normalized()
        cc = Vector(c) + d * R
        rings.append([bm.verts.new(cc + (dn * math.cos(b) + axis * math.sin(b)) * r) for b in
                      [2 * math.pi * j / rsegs for j in range(rsegs)]])
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(rsegs):
            f = bm.faces.new([a[j], b[j], b[(j + 1) % rsegs], a[(j + 1) % rsegs]])
            f.material_index = mi


def sweep(bm, pts, radius, segs, mats, closed_caps=True):
    """Tube along pts with parallel-transport frames; mats[i] is the band after point i."""
    tans = []
    for i in range(len(pts)):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        tans.append((b - a).normalized())
    t0 = tans[0]
    nrm = Vector((0, 1, 0)) if abs(t0.y) < 0.9 else Vector((1, 0, 0))
    nrm = (nrm - t0 * nrm.dot(t0)).normalized()
    rings = []
    for i, p in enumerate(pts):
        t = tans[i]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        rings.append([bm.verts.new(p + (nrm * math.cos(2 * math.pi * j / segs) + bi * math.sin(2 * math.pi * j / segs)) * radius)
                      for j in range(segs)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(segs):
            f = bm.faces.new([a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]])
            f.material_index = mats[i]
    if closed_caps:
        for rg, p, sgn, mi in ((rings[0], pts[0], -1, mats[0]), (rings[-1], pts[-1], 1, mats[-1])):
            tip = bm.verts.new(p + tans[0 if sgn < 0 else -1] * sgn * radius * 0.6)
            for j in range(segs):
                f = bm.faces.new([rg[j], rg[(j + 1) % segs], tip] if sgn > 0 else [rg[(j + 1) % segs], rg[j], tip])
                f.material_index = mi


def fillet_path(poly, R, step=0.008):
    """Closed polyline -> dense filleted points; returns points and, per original edge, its arclength start/end on the straight part."""
    n = len(poly)
    td, rad = [], []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        a, b = (p1 - p0), (p2 - p1)
        turn = abs(math.atan2(cross(a, b), a.dot(b)))
        tn = math.tan(turn / 2)
        r = min(R, 0.45 * min(a.length, b.length) / max(tn, 1e-6))
        td.append(r * tn)
        rad.append(r)
    pts, edge_s = [], []
    s = 0.0

    def add(p):
        nonlocal s
        if pts:
            s += (p - pts[-1][0]).length
        pts.append((p, s))

    for i in range(n):
        p1, p2 = poly[i], poly[(i + 1) % n]
        d = (p2 - p1).normalized()
        a = p1 + d * td[i]
        b = p2 - d * td[(i + 1) % n]
        L = (b - a).length
        k = max(1, int(L / step))
        start = None
        for j in range(k + 1):
            add(a + (b - a) * (j / k))
            if j == 0:
                start = s
        edge_s.append((start, s, a, b))
        p3 = poly[(i + 2) % n]
        d2 = (p3 - p2).normalized()
        turn = math.atan2(cross(d, d2), d.dot(d2))
        r = rad[(i + 1) % n]
        if abs(turn) > 1e-4:
            sgn = 1 if turn > 0 else -1
            c = b + left(d) * r * sgn
            v0 = b - c
            m = max(2, int(abs(turn) * r / step))
            for j in range(1, m):
                ang = turn * j / m
                add(c + Vector((v0.x * math.cos(ang) - v0.y * math.sin(ang), v0.x * math.sin(ang) + v0.y * math.cos(ang))))
    total = s + (pts[0][0] - pts[-1][0]).length
    return pts, edge_s, total


def build_neon():
    T_PLANE, BOARD_Y, BOARD_T = 0.0, 0.12, 0.05
    PIVOT = Vector((0, 0, 1.68))
    TUBE_R, CORE_R, BEND_R, GAP = 0.026, 0.011, 0.04, 0.085
    order = [0, 5, 4, 1, 6, 2, 3]
    END = 70 + 16 * len(order) + 30
    scene.frame_start, scene.frame_end = 1, END

    M = {k: v for k, v in (
        ('board', mat('M_Board', (0.03, 0.033, 0.033), 0.8, 0.4)),
        ('frame', mat('M_Frame', (0.05, 0.055, 0.055), 0.9, 0.25)),
        ('chrome', mat('M_Chrome', (0.6, 0.62, 0.62), 1.0, 0.18)),
        ('rubber', mat('M_Rubber', (0.01, 0.01, 0.01), 0.0, 0.6)),
        ('paint', mat('M_Paint', (0.006, 0.006, 0.006), 0.0, 0.5)),
        ('glass', mat('M_Glass', (0.6, 0.8, 0.7), 0.0, 0.05)),
        ('neon', mat('M_Neon', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 8.0)),
        ('dark', mat('M_Dark', (0.004, 0.004, 0.004), 0.3, 0.5)),
        ('box', mat('M_Box', (0.035, 0.04, 0.04), 0.7, 0.45)),
        ('led', mat('M_Led', (0.0, 0.2, 0.08), 0.0, 0.4, GREEN, 6.0)),
    )}
    parts = []

    sign = bpy.data.objects.new('Sign', None)
    scene.collection.objects.link(sign)
    sign.location = PIVOT

    # Board: a rounded slab with planar UVs for the brushed finish.
    BW, BH, BR = 1.72, 2.5, 0.12
    rect = []
    for cx, cz, a0 in ((BW / 2 - BR, -BH / 2 + BR, -math.pi / 2), (BW / 2 - BR, BH / 2 - BR, 0),
                       (-BW / 2 + BR, BH / 2 - BR, math.pi / 2), (-BW / 2 + BR, -BH / 2 + BR, math.pi)):
        for j in range(17):
            a = a0 + (math.pi / 2) * j / 16
            rect.append(Vector((cx + BR * math.cos(a), cz + BR * math.sin(a))))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    front = bm.faces.new([bm.verts.new((p.x, BOARD_Y, p.y)) for p in rect])
    if front.normal.y > 0:
        front.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[front])
    moved = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=moved, vec=(0, BOARD_T, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        for lo in f.loops:
            lo[uvl].uv = ((lo.vert.co.x + BW / 2) / BW, (lo.vert.co.z + BH / 2) / BH)
    board = to_object('Board', bm, [M['board']])
    bv = board.modifiers.new('Bevel', 'BEVEL')
    bv.width, bv.segments, bv.limit_method = 0.006, 3, 'ANGLE'
    bv.harden_normals = True
    parts.append(board)

    # Frame wrapped around the board edge.
    rect_l = rect if area(rect) > 0 else rect[::-1]
    fprof = [(0.05, BOARD_Y + 0.001), (0.05, BOARD_Y - 0.008)]
    for j in range(7):
        a = (math.pi / 2) * j / 6
        fprof.append((0.038 + 0.012 * math.cos(a) - 0.012, BOARD_Y - 0.008 - 0.012 * math.sin(a) + 0.0))
    fprof += [(-0.004, BOARD_Y - 0.02)]
    for j in range(7):
        a = (math.pi / 2) * j / 6
        fprof.append((-0.004 - 0.012 * math.sin(a), BOARD_Y - 0.008 - 0.012 * math.cos(a)))
    fprof += [(-0.016, BOARD_Y + BOARD_T - 0.004)]
    for j in range(7):
        a = (math.pi / 2) * j / 6
        fprof.append((-0.016 + 0.012 * (1 - math.cos(a)), BOARD_Y + BOARD_T - 0.004 + 0.012 * math.sin(a)))
    fprof += [(0.03, BOARD_Y + BOARD_T + 0.008), (0.03, BOARD_Y + BOARD_T - 0.001)]
    bm = bmesh.new()
    rings = [[bm.verts.new((p.x, y, p.y)) for p in miter_poly(rect_l, d)] for d, y in fprof]
    n = len(rings[0])
    for j in range(len(rings) - 1):
        for i in range(n):
            bm.faces.new([rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    parts.append(to_object('Frame', bm, [M['frame']], smooth_angle=35))

    # Screws and eye bolts.
    hw = bmesh.new()
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = Vector((sx * (BW / 2 - 0.12), BOARD_Y - 0.006, sz * (BH / 2 - 0.12)))
            ret = cyl(hw, 0.03, 0.012, p, (0, 1, 0), 0, 40, r2=0.03)
            top = [f for f in {f for v in ret['verts'] for f in v.link_faces} if f.normal.y < -0.9 or (f.calc_center_median().y < p.y - 0.005 and len(f.verts) > 4)]
            if top:
                bmesh.ops.inset_individual(hw, faces=top, thickness=0.006, depth=0.0)
                bmesh.ops.inset_individual(hw, faces=top, thickness=0.004, depth=0.003)
            cyl(hw, 0.011, 0.004, p + Vector((0, -0.004, 0)), (0, 1, 0), 2, 6)
    for sx in (-1, 1):
        base = Vector((sx * 0.6, BOARD_Y + BOARD_T / 2, BH / 2))
        cyl(hw, 0.016, 0.03, base + Vector((0, 0, 0.012)), (0, 0, 1), 0, 24)
        torus(hw, base + Vector((0, 0, 0.055)), (0, 1, 0), 0.026, 0.007, 0, 36, 10)
        for k in range(6):
            c = base + Vector((0, 0, 0.098 + k * 0.058))
            torus(hw, c, (0, 1, 0) if k % 2 else (1, 0, 0), 0.02, 0.0055, 0, 28, 10, sz=1.0)
    parts.append(to_object('Hardware', hw, [M['chrome'], M['rubber'], M['dark']], smooth_angle=40))

    # Tubes.
    outer = miter_poly(OUT_L, 0.056)
    hole = miter_poly(HOLE_L, 0.056)
    # Edge index in the oriented loops for the original OUTER edge (i -> i+1).
    def edge_index(loop_src, loop_or, i):
        a, b = uv(loop_src[i]), uv(loop_src[(i + 1) % len(loop_src)])
        n_ = len(loop_or)
        for j in range(n_):
            p, q = loop_or[j], loop_or[(j + 1) % n_]
            if ((p - a).length < 1e-6 and (q - b).length < 1e-6) or ((p - b).length < 1e-6 and (q - a).length < 1e-6):
                return j, (p - a).length < 1e-6
        raise ValueError(i)

    breaks_outer = [(12, 0.5), (2, 0.5), (4, 0.45), (7, 0.5), (9, 0.5), (10, 0.5)]
    pieces_paths = []
    for poly, src, loop_or, brk in ((outer, OUTER, OUT_L, breaks_outer), (hole, HOLE, HOLE_L, [(0, 0.5)])):
        pts, edge_s, total = fillet_path(poly, 0.05)
        svals = []
        for ei, t in brk:
            j, fwd = edge_index(src, loop_or, ei)
            s0, s1, _, _ = edge_s[j]
            svals.append(s0 + (s1 - s0) * (t if fwd else 1 - t))
        svals.sort()
        arr = [p for p, _ in pts]
        sarr = [s for _, s in pts]

        def at(s):
            s %= total
            lo_, hi_ = 0, len(sarr) - 1
            if s >= sarr[-1]:
                u = (s - sarr[-1]) / max(total - sarr[-1], 1e-9)
                return arr[-1].lerp(arr[0], u)
            while hi_ - lo_ > 1:
                m = (lo_ + hi_) // 2
                if sarr[m] <= s:
                    lo_ = m
                else:
                    hi_ = m
            u = (s - sarr[lo_]) / max(sarr[hi_] - sarr[lo_], 1e-9)
            return arr[lo_].lerp(arr[hi_], u)

        for k in range(len(svals)):
            a = svals[k] + GAP
            b = svals[(k + 1) % len(svals)] - GAP
            if b <= a:
                b += total
            m = max(2, int((b - a) / 0.008))
            pieces_paths.append([at(a + (b - a) * j / m) for j in range(m + 1)])
    # pieces_paths: 6 outer pieces in break order, then the hole.
    tubes, cores, boots = [], [], bmesh.new()
    sup = bmesh.new()
    for pi, path2 in enumerate(pieces_paths):
        main = [Vector((p.x, T_PLANE, p.y)) for p in path2]
        Y = Vector((0, 1, 0))

        def bend(p, t, rev):
            c = p + Y * BEND_R
            arcp = [c + (-Y * math.cos(f) - t * math.sin(f)) * BEND_R for f in [math.pi / 2 * (1 - j / 8) for j in range(9)]]
            e = arcp[0]
            straight = [e + Y * (BOARD_Y + 0.015 - e.y) * (1 - j / 5) for j in range(5)]
            seq = straight + arcp[1:-1]
            return seq if not rev else seq[::-1]

        t0 = (main[1] - main[0]).normalized()
        t1 = (main[-1] - main[-2]).normalized()
        head = bend(main[0], t0, False)
        tail = bend(main[-1], -t1, True)
        full = head + main + tail
        nh = len(head)
        s, acc = [0.0], 0.0
        for i in range(1, len(full)):
            acc += (full[i] - full[i - 1]).length
            s.append(acc)
        L = s[-1]
        s_main0, s_main1 = s[nh], s[nh + len(main) - 1]
        PAINT = 0.045
        mats_t = [1 if (s[i] < s_main0 + PAINT or s[i] >= s_main1 - PAINT) else 0 for i in range(len(full))]
        bm = bmesh.new()
        sweep(bm, full, TUBE_R, 22, mats_t, closed_caps=True)
        ob = to_object(f'Tube_{pi}', bm, [M['glass'], M['paint']])
        tubes.append(ob)
        core_pts = [p for p, si in zip(full, s) if s_main0 + PAINT * 0.6 <= si <= s_main1 - PAINT * 0.6]
        bm = bmesh.new()
        sweep(bm, core_pts, CORE_R, 12, [0] * len(core_pts), closed_caps=True)
        cores.append(to_object(f'Core_{pi}', bm, [M['neon']]))
        for p, t in ((main[0], t0), (main[-1], -t1)):
            e = p - t * BEND_R
            base = Vector((e.x, BOARD_Y, e.z))
            cyl(boots, 0.03, 0.07, base + Vector((0, -0.035, 0)), (0, 1, 0), 0, 28, r2=0.027)
            for k in range(3):
                torus(boots, base + Vector((0, -0.012 - k * 0.018, 0)), (0, 1, 0), 0.031, 0.0035, 0, 28, 8)
            cyl(boots, 0.036, 0.006, base + Vector((0, -0.003, 0)), (0, 1, 0), 1, 28)
        # Supports along the main run.
        Lm = s_main1 - s_main0
        nsup = max(1, round(Lm / 0.42))
        for k in range(nsup):
            target = s_main0 + Lm * (k + 0.5) / nsup
            i = min(range(nh, nh + len(main)), key=lambda q: abs(s[q] - target))
            p = full[i]
            t = (full[min(i + 1, len(full) - 1)] - full[max(i - 1, 0)]).normalized()
            post0 = Vector((p.x, p.y + TUBE_R + 0.004, p.z))
            plen = BOARD_Y - post0.y
            cyl(sup, 0.0075, plen, post0 + Vector((0, plen / 2, 0)), (0, 1, 0), 0, 16)
            cyl(sup, 0.022, 0.008, Vector((p.x, BOARD_Y - 0.004, p.z)), (0, 1, 0), 0, 28, r2=0.018)
            torus(sup, p, t, TUBE_R + 0.0045, 0.0032, 0, 32, 8)
            cyl(sup, 0.009, 0.01, Vector((p.x, p.y + TUBE_R + 0.008, p.z)), (0, 1, 0), 0, 16)
    parts.append(to_object('Boots', boots, [M['rubber'], M['chrome']], smooth_angle=40))
    parts.append(to_object('Supports', sup, [M['chrome']], smooth_angle=40))
    parts += tubes + cores

    # Transformer on the back and its cable.
    bx = bmesh.new()
    ret = bmesh.ops.create_cube(bx, size=1.0, matrix=Matrix.LocRotScale(Vector((0, BOARD_Y + BOARD_T + 0.06, -0.55)), None, Vector((0.62, 0.12, 0.34))))
    for k in range(9):
        bmesh.ops.create_cube(bx, size=1.0, matrix=Matrix.LocRotScale(Vector((-0.24 + k * 0.06, BOARD_Y + BOARD_T + 0.125, -0.55)), None, Vector((0.018, 0.012, 0.3))))
    cyl(bx, 0.012, 0.004, Vector((0.25, BOARD_Y + BOARD_T + 0.0, -0.42)), (0, 1, 0), 1, 16)
    box = to_object('Transformer', bx, [M['box'], M['led']], smooth_angle=30)
    bvb = box.modifiers.new('Bevel', 'BEVEL')
    bvb.width, bvb.segments, bvb.limit_method = 0.006, 3, 'ANGLE'
    bvb.harden_normals = True
    parts.append(box)
    cb = bmesh.new()
    p0 = Vector((0.22, BOARD_Y + BOARD_T + 0.06, -0.72))
    ctrl = [p0, p0 + Vector((0, 0, -0.3)), Vector((0.28, BOARD_Y + BOARD_T + 0.08, -1.25)),
            Vector((0.42, BOARD_Y + 0.2, -1.45)), Vector((0.7, BOARD_Y + 0.35, -1.52)), Vector((1.0, BOARD_Y + 0.6, -1.5))]
    dense = []
    for i in range(len(ctrl) - 1):
        a, b = ctrl[i], ctrl[i + 1]
        pa = ctrl[i - 1] if i else a
        pb = ctrl[i + 2] if i + 2 < len(ctrl) else b
        for j in range(16):
            u = j / 16
            u2, u3 = u * u, u * u * u
            dense.append(0.5 * ((2 * a) + (-pa + b) * u + (2 * pa - 5 * a + 4 * b - pb) * u2 + (-pa + 3 * a - 3 * b + pb) * u3))
    dense.append(ctrl[-1])
    sweep(cb, dense, 0.011, 14, [0] * len(dense), closed_caps=True)
    parts.append(to_object('Cable', cb, [M['rubber']], smooth_angle=60))

    bpy.context.view_layer.update()
    for ob in parts:
        ob.parent = sign
        ob.matrix_parent_inverse = sign.matrix_world.inverted()

    sign.rotation_mode = 'XYZ'
    for f, z in ((1, PIVOT.z + 3.6), (34, PIVOT.z)):
        sign.location = (0, 0, z)
        sign.keyframe_insert('location', frame=f)
    ease_back(sign)
    for f, rx in ((1, 0.0), (30, 0.0), (40, 0.07), (50, -0.04), (60, 0.018), (70, 0.0), (END, 0.0)):
        sign.rotation_euler = (rx, 0, 0)
        sign.keyframe_insert('rotation_euler', frame=f)
    sign.location = PIVOT
    sign.keyframe_insert('location', frame=END)

    tris = tris_of(parts)
    export(OUT)
    print('wrote', OUT, len(tubes), 'tubes', tris, 'triangles')
    if PREVIEW:
        preview(END, 9.5)


if MODE == 'logo':
    build_logo()
else:
    build_neon()
