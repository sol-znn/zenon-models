# The ZN mark in three more builds: the Syrius splash mark, a monolith carrying it, and voxels.
# blender -b --factory-startup --python blender/znn-assets.py -- <mark|monolith|voxels> <out.glb> [preview_dir] [frames]
#
# All three trace public/refs/zenon-network/logo.svg exactly: the path's own
# coordinates (48 x 77 units, 2 scene units tall), with only its collinear
# points dropped and one 0.03-unit step at the inner triangle's left corner
# folded into its neighbour, because a step shorter than the bevel cannot be
# inset without folding over. Corners stay sharp, as the SVG draws them.
#
# mark      The Syrius splash ZN: a lit letter, a frosted face under a thin trim
#           cap on dark returns, cut into the six strokes of the splash, which
#           drop in from above one after another, the top bar last. The face
#           lights from inside in three.js.
# monolith  A polished black slab with the ZN cut clean through it, on a plinth.
#           A frosted pane behind the cut, in a light box on the back, carries
#           the island of the N. The plinth rises, the slab drops onto it and
#           the light box slides in from behind.
# voxels    The ZN filled with bevelled voxels, three deep. One mesh; three.js
#           finds each voxel's centre on the grid and flies it in.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = argv[0] if argv else 'mark'
OUT = argv[1] if len(argv) > 1 else f'public/models/zn-{MODE}.glb'
PREVIEW = os.path.abspath(argv[2]) if len(argv) > 2 else None
random.seed(48)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
GREEN = (0.0, 0.83, 0.1)

SVG_OUTER = [(47.9838, 0), (0, 0), (0, 9.43394), (30.8722, 9.43394), (0, 28.627), (0, 29.9282), (0, 39.2971),
             (0, 77.0001), (8.36965, 77.0001), (8.36965, 52.8623), (39.4685, 77.0001), (48, 77.0001), (48, 71.356),
             (48, 29.9282), (15.7518, 29.9282), (47.9838, 9.30382)]
SVG_HOLE = [(39.4685, 39.2971), (39.4847, 64.4595), (8.36965, 39.3296), (8.36965, 39.2971)]
ZW, ZH = 48.0, 77.0001
K = 2.0 / 77.0


def clean(loop, short=0.1):
    pts = [Vector(p) for p in loop]
    changed = True
    while changed:
        changed = False
        n = len(pts)
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            if (c - b).length < short or abs((b - a).normalized().cross((c - b).normalized())) < 1e-6:
                del pts[(i + 1) % n if (c - b).length < short else i]
                changed = True
                break
    return [(p.x, p.y) for p in pts]


OUTER = clean(SVG_OUTER)
HOLE = clean(SVG_HOLE)


def uv(p):
    return Vector(((p[0] - ZW / 2) * K, (ZH / 2 - p[1]) * K))


def svg_of(x, z):
    return (x / K + ZW / 2, ZH / 2 - z / K)


def area(loop):
    return sum(a.x * b.y - b.x * a.y for a, b in zip(loop, loop[1:] + loop[:1])) / 2


def oriented(loop, ccw):
    loop = [uv(p) if not isinstance(p, Vector) else p for p in loop]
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


ARC = 10


def ring(loop, d, r=0.0, rf=0.0):
    """Exact inset of a polygon (solid on the left) with corner fillets r (convex) and rf (reflex)."""
    n = len(loop)
    out = []
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        a = (p1 - p0).normalized()
        b = (p2 - p1).normalized()
        na, nb = left(a), left(b)
        turn = math.atan2(cross(a, b), a.dot(b))
        rot = lambda v, ang: Vector((v.x * math.cos(ang) - v.y * math.sin(ang), v.x * math.sin(ang) + v.y * math.cos(ang)))
        if turn >= 0:
            if d < r:
                c = isect(p1 + na * r, a, p1 + nb * r, b)
                out.extend(c + rot(-na, turn * j / ARC) * (r - d) for j in range(ARC + 1))
            else:
                m = isect(p1 + na * d, a, p1 + nb * d, b)
                out.extend(m.copy() for _ in range(ARC + 1))
        else:
            c = isect(p1 - na * rf, a, p1 - nb * rf, b)
            out.extend(c + rot(na, turn * j / ARC) * (rf + d) for j in range(ARC + 1))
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
        # Caps are flat: smoothing them into the bevel bends the light across
        # the long triangles of the fill.
        p.use_smooth = abs(p.normal.y) < 0.9999
    return ob


def tris_of(obs):
    n = 0
    for ob in obs:
        if ob.type == 'MESH':
            ob.data.calc_loop_triangles()
            n += len(ob.data.loop_triangles)
    return n


def curves_of(ob):
    act = ob.animation_data.action if ob.animation_data else None
    if not act:
        return []
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def interp(ob, kind, easing='EASE_OUT', back=None):
    for fc in curves_of(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = kind
            kp.easing = easing
            if back is not None:
                kp.back = back


def key(ob, f, loc=None, rot=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert('rotation_euler', frame=f)


def export(path):
    kw = dict(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
              export_animations=True, export_animation_mode='SCENE', export_force_sampling=True,
              export_frame_range=True, export_extras=False,
              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
              export_draco_position_quantization=16, export_draco_normal_quantization=12,
              export_draco_texcoord_quantization=12)
    bpy.ops.export_scene.gltf(**kw)


def preview(frames, dist=7.5, look=(2.4, -7.2, 1.2)):
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.1, 0.1, 0.1, 1)
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.lens = 85
    scene.collection.objects.link(cam)
    d = Vector(look).normalized() * dist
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
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(PREVIEW, f'{MODE}{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)


def profiled(bm, loop, prof, rc=0.0, rf=0.0):
    """Sweeps a profile of (inset, y, material of the band to the next point) round a loop, solid on its left."""
    rings = []
    for d, y, _ in prof:
        rings.append([bm.verts.new((p.x, y, p.y)) for p in ring(loop, d, rc, rf)])
    n = len(rings[0])
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(n):
            f = bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
            f.material_index = prof[j][2]


def close(bm, y0, mi, want_y):
    edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.y - y0) < 1e-6 for v in e.verts)]
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for f in [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]:
        f.material_index = mi
        f.normal_update()
        if f.normal.y * want_y < 0:
            f.normal_flip()


def weld(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-8)


def box(bm, lo, hi, mi):
    c = (Vector(lo) + Vector(hi)) / 2
    s = Vector(hi) - Vector(lo)
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(c, None, s))
    for f in {f for v in ret['verts'] for f in v.link_faces}:
        f.material_index = mi
    return ret


def cyl(bm, r, depth, loc, axis, mi, segs=24, r2=None):
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                matrix=Matrix.LocRotScale(Vector(loc), q, None))
    for f in {f for v in ret['verts'] for f in v.link_faces}:
        f.material_index = mi
    return ret


def bevelled(ob, width, seg=3, angle=30):
    bv = ob.modifiers.new('Bevel', 'BEVEL')
    bv.width, bv.segments, bv.limit_method = width, seg, 'ANGLE'
    bv.angle_limit = math.radians(angle)
    bv.harden_normals = True
    bv.miter_outer = 'MITER_ARC'
    return bv


def in_poly(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (a + ab * t - p).length


def poly_dist(x, y, poly):
    if in_poly(x, y, poly):
        return 0.0
    p = Vector((x, y))
    pv = [Vector(q) for q in poly]
    return min(seg_dist(p, pv[i], pv[(i + 1) % len(pv)]) for i in range(len(pv)))


OUT_L = oriented(OUTER, True)
HOLE_L = oriented(HOLE, False)

# The six strokes, as sub-polygons of the SVG path cut along its own lines.
YJ2 = 28.627 + (29.9282 - 28.627) * 8.36965 / 15.7518
STROKES = {
    'Top': [(0, 0), (47.9838, 0), (30.8722, 9.43394), (0, 9.43394)],
    'Diag': [(30.8722, 9.43394), (47.9838, 0), (47.9838, 9.30382), (15.7518, 29.9282), (0, 28.627)],
    'Left': [(0, 28.627), (8.36965, YJ2), (8.36965, 77.0001), (0, 77.0001)],
    'Mid': [(8.36965, YJ2), (15.7518, 29.9282), (48, 29.9282), (39.4685, 39.2971), (8.36965, 39.3296)],
    'Right': [(48, 29.9282), (48, 77.0001), (39.4685, 77.0001), (39.4847, 64.4595), (39.4685, 39.2971)],
    'NDiag': [(8.36965, 39.3296), (39.4847, 64.4595), (39.4685, 77.0001), (8.36965, 52.8623)],
}
JOINTS = [((30.8722, 9.43394), (47.9838, 0)), ((0, 28.627), (15.7518, 29.9282)), ((8.36965, 30), (8.36965, 77)),
          ((39.4685, 39.2971), (48, 29.9282)), ((39.4847, 64.4595), (39.4685, 77.0001)), ((39.4685, 39.2971), (39.4847, 64.4595))]


def split_strokes(bm, CUT, mats, smooth=40):
    planes = []
    for a, b in JOINTS:
        pa, pb = uv(a), uv(b)
        dv = (pb - pa).normalized()
        nrm = Vector((-dv.y, 0, dv.x))
        co = Vector((pa.x, 0, pa.y))
        planes.append((co, nrm))
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=co, plane_no=nrm)

    def label(f):
        c = f.calc_center_median()
        x, y = svg_of(c.x, c.z)
        return min(STROKES, key=lambda k: poly_dist(x, y, STROKES[k]))

    labels = {f.index: label(f) for f in bm.faces}
    bm.faces.ensure_lookup_table()
    pieces = {}
    for name in STROKES:
        pb_ = bm.copy()
        pb_.faces.ensure_lookup_table()
        kill = [f for f in pb_.faces if labels[f.index] != name]
        bmesh.ops.delete(pb_, geom=kill, context='FACES')
        bmesh.ops.delete(pb_, geom=[v for v in pb_.verts if not v.link_faces], context='VERTS')
        boundary = [e for e in pb_.edges if e.is_boundary]
        if boundary:
            res = bmesh.ops.holes_fill(pb_, edges=boundary, sides=0)
            for f in res['faces']:
                f.material_index = CUT
                f.smooth = False
            for f in list(res['faces']):
                both = [v for v in f.verts if sum(abs((v.co - co).dot(nr)) < 1e-5 for co, nr in planes) >= 2]
                if len(both) == 2:
                    try:
                        bmesh.ops.connect_verts(pb_, verts=both)
                    except Exception:
                        pass
        bmesh.ops.recalc_face_normals(pb_, faces=pb_.faces[:])
        ob = to_object(f'Stroke_{name}', pb_, mats, smooth_angle=smooth)
        for p in ob.data.polygons:
            if p.material_index == CUT:
                p.use_smooth = False
        pieces[name] = ob
    bm.free()
    for ob in pieces.values():
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        ob.select_set(False)
    return pieces


# ---------------------------------------------------------------- mark
def build_mark():
    M = [
        mat('M_Face', (0.01, 0.35, 0.03), 0.0, 0.35, GREEN, 1.5),
        mat('M_Trim', (0.02, 0.2, 0.04), 0.8, 0.28),
        mat('M_Return', (0.02, 0.025, 0.022), 0.75, 0.42),
        mat('M_Groove', (0.004, 0.006, 0.005), 0.4, 0.6),
        mat('M_Back', (0.01, 0.012, 0.011), 0.6, 0.5),
        mat('M_Cut', (0.0, 0.2, 0.05), 0.0, 0.4, GREEN, 4.0),
    ]
    FACE, TRIM, RET, GROOVE, BACK, CUT = range(6)
    F = -0.1
    prof = [
        (0.0105, F, TRIM),
        (0.0098, F - 0.0055, TRIM),
        (0.0086, F - 0.0072, TRIM),
        (0.0016, F - 0.0072, TRIM),
        (0.0004, F - 0.0062, TRIM),
        (0.0, F - 0.0045, TRIM),
        (0.0, F + 0.0005, RET),
    ]
    for y in (0.03, 0.065):
        prof += [(0.0, y - 0.0025, GROOVE), (0.0018, y - 0.0012, GROOVE), (0.0018, y + 0.0012, GROOVE), (0.0, y + 0.0025, RET)]
    prof += [(0.0, 0.094, BACK), (0.0035, 0.0975, BACK)]
    bm = bmesh.new()
    for lp in (OUT_L, HOLE_L):
        profiled(bm, lp, prof)
    weld(bm)
    close(bm, prof[0][1], FACE, -1)
    close(bm, prof[-1][1], BACK, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    pieces = split_strokes(bm, CUT, M)

    # A standoff on the back of each stroke, as a sign letter is hung.
    for name, ob in pieces.items():
        poly = STROKES[name]
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        sb = bmesh.new()
        c = uv((cx, cy)) - Vector((ob.location.x, ob.location.z))
        cyl(sb, 0.016, 0.05, (c.x, 0.0975 + 0.025 - ob.location.y, c.y), (0, 1, 0), 0, 20)
        cyl(sb, 0.03, 0.006, (c.x, 0.0975 + 0.003 - ob.location.y, c.y), (0, 1, 0), 0, 28)
        so = to_object(f'Standoff_{name}', sb, [M[RET]], smooth_angle=40)
        so.parent = ob

    # The splash drops the strokes in from above and the top bar lands last.
    order = ['Left', 'NDiag', 'Right', 'Mid', 'Diag', 'Top']
    land = 0
    for i, name in enumerate(order):
        ob = pieces[name]
        home = ob.location.copy()
        s = 1 + i * 7
        land = s + 22
        tilt = (0.55 + 0.1 * (i % 2), 0, (-0.12 if i % 2 else 0.1))
        ob.rotation_mode = 'XYZ'
        key(ob, 1, home + Vector((0, 0, 4.2)), tilt)
        key(ob, s, home + Vector((0, 0, 4.2)), tilt)
        key(ob, land, home, (0, 0, 0))
        interp(ob, 'EXPO', 'EASE_OUT')
    END = land + 32
    for ob in pieces.values():
        key(ob, END, ob.location.copy(), (0, 0, 0))
    scene.frame_start, scene.frame_end = 1, END
    obs = [o for o in scene.objects if o.type == 'MESH']
    export(OUT)
    print('wrote', OUT, len(pieces), 'strokes', tris_of(obs), 'triangles', 'land', land, 'end', END)
    if PREVIEW:
        preview([int(x) for x in argv[3].split(',')] if len(argv) > 3 else [END])


# ---------------------------------------------------------------- monolith
def finish(ob, width=None, seg=3, angle=30):
    if width:
        bevelled(ob, width, seg, angle)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    ob.select_set(False)
    return ob


def rounded_rect(w, h, cx=0.0, cz=0.0):
    return [Vector((cx - w / 2, cz - h / 2)), Vector((cx + w / 2, cz - h / 2)), Vector((cx + w / 2, cz + h / 2)), Vector((cx - w / 2, cz + h / 2))]


def build_monolith():
    M = [
        mat('M_Stone', (0.006, 0.007, 0.007), 0.3, 0.12),
        mat('M_CutWall', (0.01, 0.012, 0.011), 0.4, 0.2),
        mat('M_Glass', (0.1, 0.6, 0.1), 0.0, 0.4, GREEN, 2.0),
        mat('M_Box', (0.02, 0.022, 0.022), 0.8, 0.4),
        mat('M_Plinth', (0.025, 0.027, 0.027), 0.2, 0.55),
        mat('M_Strip', (0.0, 0.3, 0.05), 0.0, 0.4, GREEN, 3.0),
        mat('M_Steel', (0.5, 0.52, 0.52), 1.0, 0.25),
    ]
    STONE, WALL, GLASS, BOX, PLINTH, STRIP, STEEL = range(7)
    W, H, D = 2.2, 3.9, 0.46
    Z0 = -2.25
    F, B = -D / 2, D / 2
    rect = rounded_rect(W, H, 0, Z0 + H / 2)
    R = 0.026
    slab_prof = []
    for j in range(9):
        a = math.pi / 2 * j / 8
        slab_prof.append((R - R * math.sin(a), F + R - R * math.cos(a), STONE))
    for j in range(9):
        a = math.pi / 2 * j / 8
        slab_prof.append((R - R * math.cos(a), B - R + R * math.sin(a), STONE))
    c = 0.007
    cut_prof = [(c, F, WALL), (c * 0.3, F + c * 0.7, WALL), (0, F + c, WALL), (0, B - c, WALL), (c * 0.3, B - c * 0.7, WALL), (c, B, WALL)]
    bm = bmesh.new()
    profiled(bm, rect, slab_prof, rc=R)
    profiled(bm, oriented(OUTER, False), cut_prof)
    weld(bm)
    close(bm, F, STONE, -1)
    close(bm, B, STONE, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    slab = to_object('Slab', bm, M, smooth_angle=35)

    # The light: a frosted pane behind the cut, the island of the N bonded to it,
    # and the box that lights it, screwed to the back of the slab.
    lb = bmesh.new()
    profiled(lb, oriented(HOLE, True), cut_prof)
    weld(lb)
    close(lb, F, STONE, -1)
    close(lb, B, STONE, 1)
    gw, gh = ZW * K + 0.22, 2.0 + 0.22
    pane = rounded_rect(gw, gh)
    pr = [(0.004, B, GLASS), (0.0, B + 0.004, GLASS), (0.0, B + 0.018, GLASS), (0.004, B + 0.022, GLASS)]
    profiled(lb, pane, pr, rc=0.03)
    weld(lb)
    close(lb, B, GLASS, -1)
    close(lb, B + 0.022, GLASS, 1)
    bmesh.ops.recalc_face_normals(lb, faces=lb.faces[:])
    light = to_object('Light', lb, M, smooth_angle=35)

    bx = bmesh.new()
    bw, bh, bd = gw + 0.16, gh + 0.16, 0.12
    y0 = B + 0.022
    box(bx, (-bw / 2, y0, -bh / 2), (bw / 2, y0 + bd, bh / 2), BOX)
    # Cooling fins and four screws on its back.
    for k in range(11):
        x = -bw / 2 + 0.14 + k * (bw - 0.28) / 10
        box(bx, (x - 0.012, y0 + bd, -bh / 2 + 0.22), (x + 0.012, y0 + bd + 0.035, bh / 2 - 0.22), BOX)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cyl(bx, 0.022, 0.012, (sx * (bw / 2 - 0.06), y0 + bd + 0.006, sz * (bh / 2 - 0.06)), (0, 1, 0), STEEL, 20)
    boxob = finish(to_object('LightBox', bx, M, smooth_angle=35), 0.008, 2)
    boxob.parent = light

    # The plinth: two stepped blocks with a lit reveal between them.
    pb = bmesh.new()
    box(pb, (-1.55, -0.68, Z0 - 0.42), (1.55, 0.68, Z0 - 0.2), PLINTH)
    box(pb, (-1.25, -0.5, Z0 - 0.17), (1.25, 0.5, Z0), PLINTH)
    plinth = finish(to_object('Plinth', pb, M, smooth_angle=35), 0.014, 3)
    sb = bmesh.new()
    box(sb, (-1.21, -0.46, Z0 - 0.2), (1.21, 0.46, Z0 - 0.17), STRIP)
    strip = to_object('Strip', sb, M, smooth_angle=35)
    strip.parent = plinth

    parts = [plinth, slab, light]
    homes = {ob.name: ob.location.copy() for ob in parts}
    key(plinth, 1, Vector((0, 0, -5.5)))
    key(plinth, 24, Vector((0, 0, 0)))
    key(slab, 1, Vector((0, 0, 7.0)))
    key(slab, 12, Vector((0, 0, 7.0)))
    key(slab, 40, Vector((0, 0, 0)))
    for ob in (plinth, slab):
        interp(ob, 'EXPO', 'EASE_OUT')
    # The light box comes in behind the slab from off frame at the side, then
    # moves forward until the island of the N fills its place in the cut.
    key(light, 1, Vector((6.5, 0.9, 0)))
    key(light, 26, Vector((6.5, 0.9, 0)))
    key(light, 46, Vector((0, 0.9, 0)))
    interp(light, 'SINE', 'EASE_IN_OUT')
    key(light, 60, Vector((0, 0, 0)))
    for fc in curves_of(light):
        for kp in fc.keyframe_points:
            if kp.co[0] >= 45:
                kp.interpolation = 'EXPO'
                kp.easing = 'EASE_OUT'
    END = 60 + 30
    for ob in parts:
        key(ob, END, homes[ob.name])
    scene.frame_start, scene.frame_end = 1, END
    obs = [o for o in scene.objects if o.type == 'MESH']
    export(OUT)
    print('wrote', OUT, tris_of(obs), 'triangles', 'end', END)
    if PREVIEW:
        preview([int(x) for x in argv[3].split(',')] if len(argv) > 3 else [END], dist=14)


# ---------------------------------------------------------------- voxels
VOX = 1.6
LAYERS = 3


def build_voxels():
    M = [
        mat('M_Face', (0.12, 0.7, 0.06), 0.1, 0.3),
        mat('M_Side', (0.05, 0.35, 0.03), 0.2, 0.35),
        mat('M_Inset', (0.08, 0.5, 0.04), 0.1, 0.25),
    ]
    FACE, SIDE, INSET = range(3)
    s = VOX * K
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=s * 0.95)
    bmesh.ops.bevel(t, geom=t.edges[:], offset=s * 0.09, segments=2, affect='EDGES', profile=0.5)
    t.normal_update()
    front = max(t.faces, key=lambda f: -f.normal.y * f.calc_area())
    for f in t.faces:
        f.material_index = SIDE
    front.material_index = FACE
    r = bmesh.ops.inset_region(t, faces=[front], thickness=s * 0.08, depth=0.0)
    r2 = bmesh.ops.inset_region(t, faces=[front], thickness=s * 0.03, depth=-s * 0.035)
    for f in r2['faces']:
        f.material_index = INSET
    front.material_index = INSET
    t.verts.index_update()
    tverts = [(v.co.copy()) for v in t.verts]
    tfaces = [([v.index for v in f.verts], f.material_index) for f in t.faces]
    t.free()

    nx = round(ZW / VOX)
    ny = int(ZH / VOX + 0.999)
    cells = []
    for j in range(ny):
        for i in range(nx):
            n = 0
            for a in range(6):
                for b in range(6):
                    x, y = (i + (a + 0.5) / 6) * VOX, (j + (b + 0.5) / 6) * VOX
                    if in_poly(x, y, SVG_OUTER) and not in_poly(x, y, SVG_HOLE):
                        n += 1
            if n >= 18:
                cells.append((i, j))
    bm = bmesh.new()
    for l in range(LAYERS):
        for i, j in cells:
            c = uv(((i + 0.5) * VOX, (j + 0.5) * VOX))
            off = Vector((c.x, (l - (LAYERS - 1) / 2) * s, c.y))
            vs = [bm.verts.new(off + p) for p in tverts]
            for idx, mi in tfaces:
                f = bm.faces.new([vs[k] for k in idx])
                f.material_index = mi
    vox = to_object('Voxels', bm, M, smooth_angle=50)
    END = 2
    scene.frame_start, scene.frame_end = 1, END
    export(OUT)
    print('wrote', OUT, len(cells), 'cells x', LAYERS, tris_of([vox]), 'triangles')
    if PREVIEW:
        preview([1])


if MODE == 'mark':
    build_mark()
elif MODE == 'monolith':
    build_monolith()
else:
    build_voxels()
