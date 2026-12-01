# The ZNN and QSR coins as a matched pair, with one assembly between them.
# blender -b --factory-startup --python blender/coin.py -- <znn|qsr> <out.glb> [preview_dir] [frames]
#
# Both are the token icons of the mainnet bridge (public/refs/coins/znn.svg and
# qsr.svg): a #262626 disc with the token's mark in its own gradient, green
# top to bottom for ZNN, blue left to right for QSR. The ZN is the outline of
# zenon.network's logo.svg, placed where the bridge icon puts its ZN; the Q is
# the bridge icon's own path, its Beziers kept as Beziers. Both marks sit at
# the icon's scale against the coin's outer edge, so a front view lays over
# the icon.
#
# Struck as a coin: a planchet with a lathed field, a collar of eight arcs with
# a reeded edge and a stepped, grooved rim, and the mark in relief on both
# faces. The planchet is tossed in from above and lands; the collar arcs slide
# in along their radii, their cut ends in the token colour; the marks rise out
# of the field. QSR runs the same assembly mirrored.
import bpy, bmesh, math, re, sys, os
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOKEN = argv[0] if argv else 'znn'
OUT = argv[1] if len(argv) > 1 else f'public/models/{TOKEN}-coin.glb'
PREVIEW = os.path.abspath(argv[2]) if len(argv) > 2 else None
SIGN = 1 if TOKEN == 'znn' else -1

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
scene = bpy.context.scene
scene.render.fps = 30

FIELD = 0.07
RELIEF = 0.026
SINK = 0.006
RP = 0.86


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def lin(rgb):
    return tuple(srgb_to_lin(c) for c in rgb)


if TOKEN == 'znn':
    STOPS = (hexc('#67E646'), hexc('#40BF21'))
else:
    STOPS = (hexc('#446AEF'), hexc('#002BC2'))
TOKEN_LIN = lin(tuple((a + b) / 2 for a, b in zip(*STOPS)))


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
    'body': mat('M_Body', lin(hexc('#262626')), 0.6, 0.38),
    'rim': mat('M_Rim', lin(hexc('#2c2c2c')), 0.7, 0.3, coat=0.6),
    'cut': mat('M_Cut', TOKEN_LIN, 0.0, 0.4, TOKEN_LIN, 3.0),
    'face': mat('M_Face', TOKEN_LIN, 0.1, 0.35, TOKEN_LIN, 2.0),
    'side': mat('M_Side', TOKEN_LIN, 0.3, 0.3),
}

coin = bpy.data.objects.new('Coin', None)
scene.collection.objects.link(coin)


def link(ob):
    if ob.name not in scene.collection.objects:
        scene.collection.objects.link(ob)
    return ob


def only(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def to_object(name, bm, mats, sharp=40):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) != 2:
            e.smooth = False
        elif e.calc_face_angle(0) > math.radians(sharp) or e.link_faces[0].material_index != e.link_faces[1].material_index:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    for m in mats:
        ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def tris(obs):
    n = 0
    for ob in obs:
        ob.data.calc_loop_triangles()
        n += len(ob.data.loop_triangles)
    return n


# ---- Planchet: the field, lathed in fine rings, and a chamfered edge ----
LATHE = 0.011
LDEPTH = 0.0001
prof = [(0.0, FIELD)]
r = 0.0
while r + LATHE < RP - 0.02:
    prof.append((r + LATHE * 0.55, FIELD))
    prof.append((r + LATHE * 0.8, FIELD - LDEPTH))
    r += LATHE
    prof.append((r, FIELD))
prof += [(RP - 0.01, FIELD), (RP - 0.004, FIELD - 0.0015), (RP, FIELD - 0.006)]
prof = prof + [(x, -z) for x, z in reversed(prof)]
bm = bmesh.new()
vs = [bm.verts.new((x, 0.0, z)) for x, z in prof]
es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=192, use_merge=True)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
planchet = to_object('Planchet', bm, [M['body']], sharp=40)

# ---- Collar: eight arcs, a reeded edge, a stepped rim with a groove on top ----
REEDS = 120
NA = 8
SUB = 10
DEPTH = 0.0075


def corner(cx, cz, rad, a0, a1, n):
    return [(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + rad * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


TOP = 0.098
half = [(RP, FIELD), (RP + 0.005, FIELD + 0.012)]
half += corner(RP + 0.016, TOP - 0.008, 0.008, 180, 90, 4)
half += [(0.912, TOP), (0.9145, TOP - 0.0035), (0.9315, TOP - 0.0035), (0.934, TOP)]
half += corner(0.978, TOP - 0.022, 0.022, 90, 0, 7)
half += [(1.0, 0.072)]
prof = [(x, z) for x, z in half] + [(x, -z) for x, z in reversed(half)]
prof = prof[::-1]


def reed(phi):
    phi %= 1.0
    k = round(phi * SUB) % SUB
    return 1.0 if k in (0, 1, 2, 8, 9) else 0.0


arcs = []
span = math.tau / NA
# Each arc runs a hair past its neighbours' ends so no crack opens at a seam.
LAP = 0.0004
for s in range(NA):
    a0 = s * span
    steps = REEDS // NA * SUB
    bm = bmesh.new()
    rings = []
    for j in range(steps + 1):
        th = a0 - LAP + (span + 2 * LAP) * j / steps
        phi = j / SUB
        d = DEPTH * reed(phi)
        ring = []
        for x, z in prof:
            rr = x
            if x > 0.9999:
                rr = x - (d if abs(z) < 0.0721 else 0.0)
            ring.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), z)))
        rings.append(ring)
    n = len(prof)
    for j in range(steps):
        a, b = rings[j], rings[j + 1]
        for i in range(n):
            f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            f.material_index = 0
    for ring in (rings[0], rings[-1]):
        f = bm.faces.new(ring)
        f.material_index = 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    arcs.append(to_object(f'Collar_{s}', bm, [M['rim'], M['cut']], sharp=40))


# ---- The marks, from SVG paths: Beziers stay Beziers ----
def parse(d):
    toks = re.findall(r'[MLHVCZmlhvcz]|-?\d*\.?\d+(?:e-?\d+)?', d)
    subs, cur, i, cmd = [], None, 0, None
    pos = Vector((0, 0))
    while i < len(toks):
        t = toks[i]
        if t in 'MLHVCZ':
            cmd = t
            i += 1
            if cmd == 'Z':
                subs.append(cur)
                cur = None
                continue
        num = lambda k: float(toks[i + k])
        if cmd == 'M':
            pos = Vector((num(0), num(1)))
            cur = {'start': pos.copy(), 'segs': []}
            i += 2
            cmd = 'L'
        elif cmd == 'L':
            p = Vector((num(0), num(1)))
            cur['segs'].append(('L', p))
            pos = p
            i += 2
        elif cmd == 'H':
            p = Vector((num(0), pos.y))
            cur['segs'].append(('L', p))
            pos = p
            i += 1
        elif cmd == 'V':
            p = Vector((pos.x, num(0)))
            cur['segs'].append(('L', p))
            pos = p
            i += 1
        elif cmd == 'C':
            c1, c2, p = Vector((num(0), num(1))), Vector((num(2), num(3))), Vector((num(4), num(5)))
            cur['segs'].append(('C', c1, c2, p))
            pos = p
            i += 6
    return subs


def drop_collinear(sub):
    # The logo's outline has extra points along straight edges; a curve
    # bevel turns each into a faint kink, so straight runs keep their ends only.
    segs = sub['segs']
    if not all(s[0] == 'L' for s in segs):
        return sub
    pts = [sub['start']] + [s[1] for s in segs]
    if (pts[-1] - pts[0]).length < 1e-4:
        pts.pop()
    keep = []
    n = len(pts)
    for i in range(n):
        a, p, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        if abs((p - a).normalized().cross((c - p).normalized())) > 1e-3 or (p - a).dot(c - p) < 0:
            keep.append(p)
    return {'start': keep[0], 'segs': [('L', p) for p in keep[1:]]}


def spline_pts(sub, xf):
    # Each point: (co, handle_left, handle_right). Straight runs get handles
    # at their thirds so they stay straight.
    pts = [sub['start']]
    hr, hl = [], []
    prev = sub['start']
    for s in sub['segs']:
        if s[0] == 'L':
            p = s[1]
            if (p - prev).length < 1e-4:
                continue
            hr.append(prev.lerp(p, 1 / 3))
            hl.append(prev.lerp(p, 2 / 3))
        else:
            _, c1, c2, p = s
            if (p - prev).length < 1e-4:
                continue
            hr.append(c1)
            hl.append(c2)
        pts.append(p)
        prev = p
    if (pts[-1] - pts[0]).length < 1e-4:
        pts.pop()
        first_hl = hl.pop()
    else:
        p, q = pts[-1], pts[0]
        hr.append(p.lerp(q, 1 / 3))
        first_hl = p.lerp(q, 2 / 3)
    hl = [first_hl] + hl
    return [(xf(pts[k]), xf(hl[k]), xf(hr[k])) for k in range(len(pts))]


def curve_mesh(name, subs, xf, res, depth=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.resolution_u = res
    b = 0.006
    h = RELIEF + SINK
    cu.bevel_depth = b
    cu.bevel_resolution = 4
    cu.extrude = h / 2 - b
    cu.offset = -b
    for sub in subs:
        pts = spline_pts(drop_collinear(sub), xf)
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(len(pts) - 1)
        for bp, (co, l, r_) in zip(sp.bezier_points, pts):
            bp.handle_left_type = bp.handle_right_type = 'FREE'
            bp.co = (co.x, co.y, 0)
            bp.handle_left = (l.x, l.y, 0)
            bp.handle_right = (r_.x, r_.y, 0)
        sp.use_cyclic_u = True
    ob = link(bpy.data.objects.new(name, cu))
    only(ob)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.active_object
    return ob


ICON = 12.5
if TOKEN == 'znn':
    # zenon.network logo.svg, 48 x 77, scaled to the bridge icon's ZN (y 7 to
    # 19.69 of 25) and centred where that icon centres it.
    D = ('M47.9838 6.10352e-05H0V9.43394H30.8722L0 28.627V29.9282V39.2971V77.0001H8.36965V52.8623L39.4685 77.0001H48V71.356'
         'V29.9282H15.7518L47.9838 9.30382V6.10352e-05ZM39.4685 39.2971L39.4847 64.4595L8.36965 39.3296V39.2971H39.4685Z')
    k = (19.6897 - 7.0) / 77.0
    cy = (7.0 + 19.6897) / 2

    def to_icon(p):
        return Vector((12.5 + (p.x - 24.0) * k, cy + (p.y - 38.5) * k))
    groups = [parse(D)]
    RES = 1
else:
    # The bridge's qsr.svg Q: a ring and a tail that overlaps it. SVG fills
    # them as a union, so they are built apart and joined, not filled
    # even-odd as one curve.
    D = ('M11.6456 13.9545H13.7365L14.7876 15.3068L15.8217 16.5114L17.7706 18.9545H15.4751L14.1342 17.3068L13.4467 16.3295L11.6456 13.9545Z'
         'M17.9467 12.1818C17.9467 13.4508 17.7062 14.5303 17.2251 15.4205C16.7479 16.3106 16.0964 16.9905 15.2706 17.4602C14.4486 17.9261 13.5244 18.1591 12.4979 18.1591C11.4638 18.1591 10.5357 17.9242 9.71378 17.4545C8.89181 16.9848 8.24219 16.3049 7.76491 15.4148C7.28764 14.5246 7.04901 13.447 7.04901 12.1818C7.04901 10.9129 7.28764 9.83333 7.76491 8.94318C8.24219 8.05303 8.89181 7.375 9.71378 6.90909C10.5357 6.43939 11.4638 6.20455 12.4979 6.20455C13.5244 6.20455 14.4486 6.43939 15.2706 6.90909C16.0964 7.375 16.7479 8.05303 17.2251 8.94318C17.7062 9.83333 17.9467 10.9129 17.9467 12.1818Z'
         'M15.4524 12.1818C15.4524 11.3598 15.3293 10.6667 15.0831 10.1023C14.8407 9.53788 14.4979 9.10985 14.0547 8.81818C13.6115 8.52652 13.0926 8.38068 12.4979 8.38068C11.9032 8.38068 11.3842 8.52652 10.9411 8.81818C10.4979 9.10985 10.1532 9.53788 9.90696 10.1023C9.66454 10.6667 9.54332 11.3598 9.54332 12.1818C9.54332 13.0038 9.66454 13.697 9.90696 14.2614C10.1532 14.8258 10.4979 15.2538 10.9411 15.5455C11.3842 15.8371 11.9032 15.983 12.4979 15.983C13.0926 15.983 13.6115 15.8371 14.0547 15.5455C14.4979 15.2538 14.8407 14.8258 15.0831 14.2614C15.3293 13.697 15.4524 13.0038 15.4524 12.1818Z')
    subs = parse(D)
    groups = [[subs[0]], subs[1:]]

    def to_icon(p):
        return p
    RES = 10


def local(p):
    q = to_icon(p)
    return Vector(((q.x - ICON) / ICON, (ICON - q.y) / ICON))


def grad(x, y):
    # Icon coordinates of the vertex, as the SVG's gradient reads them.
    ix, iy = x * ICON + ICON, ICON - y * ICON
    if TOKEN == 'znn':
        t = (iy - 7.0) / 12.6897
    else:
        a, b = Vector((2.65347, -5.45779)), Vector((21.6206, -5.23638))
        t = (Vector((ix, iy)) - a).dot(b - a) / (b - a).length_squared
    t = min(1, max(0, t))
    return lin(tuple(u + (v - u) * t for u, v in zip(*STOPS)))


def build_mark(side):
    parts = []
    for gi, g in enumerate(groups):
        parts.append(curve_mesh(f'Mark_{side}_{gi}', g, local, RES))
    # The Q's tail overlaps its ring; a union keeps their coplanar caps and
    # buried bevels from fighting where they cross.
    ob = parts[0]
    for o in parts[1:]:
        mod = ob.modifiers.new('Union', 'BOOLEAN')
        mod.operation = 'UNION'
        mod.solver = 'EXACT'
        mod.object = o
        only(ob)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(o)
    ob.name = ob.data.name = 'MarkF' if side > 0 else 'MarkB'
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    h = RELIEF + SINK
    for v in bm.verts:
        v.co.z += FIELD + h / 2 - SINK
    bm.normal_update()
    col = bm.loops.layers.float_color.new('Col')
    for f in bm.faces:
        f.material_index = 0 if f.normal.z > 0.97 else 1
        for lp in f.loops:
            lp[col] = (*grad(lp.vert.co.x, lp.vert.co.y), 1.0)
    if side < 0:
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi, 4, 'Y'), verts=bm.verts[:])
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(40))
    bm.to_mesh(me)
    bm.free()
    print('colour attributes', [(a.name, a.domain, a.data_type) for a in me.color_attributes])
    for a in [a for a in me.color_attributes if a.name != 'Col']:
        me.color_attributes.remove(a)
    me.color_attributes.active_color = me.color_attributes['Col']
    me.color_attributes.render_color_index = me.color_attributes.active_color_index
    me.materials.clear()
    me.materials.append(M['face'])
    me.materials.append(M['side'])
    for p in me.polygons:
        p.use_smooth = True
    return ob


marks = [build_mark(1), build_mark(-1)]
for o in marks:
    xs = [v.co.x for v in o.data.vertices]
    ys = [v.co.y for v in o.data.vertices]
    print(o.name, 'x', round(min(xs), 4), round(max(xs), 4), 'y', round(min(ys), 4), round(max(ys), 4))

ALL = [planchet] + arcs + marks
for ob in [planchet] + arcs:
    ob.parent = coin
for ob in marks:
    ob.parent = planchet
coin.rotation_euler = (math.pi / 2, 0, 0)
ntris = tris(ALL)


# ---- Assembly ----
def key(ob, f, loc=None, rot=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert('rotation_euler', frame=f)


def out3(u):
    u = min(1, max(0, u))
    return 1 - (1 - u) ** 3


def smooth(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


TOSS0, TOSS1 = 1, 30
Y0 = 3.4
for f in range(TOSS0, TOSS1 + 1):
    e = out3((f - TOSS0) / (TOSS1 - TOSS0))
    u = (f - TOSS0) / (TOSS1 - TOSS0)
    # One turn, slow as it enters and as it lands, so the face never swings
    # from shade to light between two frames of the GIF.
    spin = u * u * (3 - 2 * u)
    key(planchet, f, loc=(0, Y0 * (1 - e), 0), rot=(-SIGN * 2 * math.pi * (1 - spin), 0, 0))
WOB1 = 46
for f in range(TOSS1 + 1, WOB1 + 1):
    t = f - TOSS1
    key(planchet, f, rot=(SIGN * 0.07 * math.sin(math.pi * t / 5) * math.exp(-t / 4.5) * (1 - t / (WOB1 - TOSS1)), 0, 0))

ARC0, ARCD, STAG = 36, 18, 3
order = sorted(range(NA), key=lambda s: ((math.pi / 2 - SIGN * (s + 0.5) * span) % math.tau))
for k, s in enumerate(order):
    ob = arcs[s]
    c = (s + 0.5) * span
    d = Vector((math.cos(c), math.sin(c), 0))
    st = ARC0 + k * STAG
    key(ob, 1, loc=d * 2.7)
    for f in range(st, st + ARCD + 1):
        key(ob, f, loc=d * 2.7 * (1 - out3((f - st) / ARCD)))

RISE0, RISE1 = 72, 92
for ob, sg in ((marks[0], 1), (marks[1], -1)):
    key(ob, 1, loc=(0, 0, -sg * (RELIEF + 0.004)))
    for f in range(RISE0, RISE1 + 1):
        key(ob, f, loc=(0, 0, -sg * (RELIEF + 0.004) * (1 - smooth((f - RISE0) / (RISE1 - RISE0)))))

END = RISE1
scene.frame_start, scene.frame_end = 1, END

kw = dict(
    filepath=OUT, export_format='GLB', export_apply=True, export_yup=True,
    export_animations=True, export_animation_mode='SCENE', export_force_sampling=True,
    export_frame_range=True, export_extras=False, export_vertex_color='ACTIVE',
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16, export_draco_normal_quantization=12,
    export_draco_texcoord_quantization=12, export_draco_color_quantization=10,
)
bpy.ops.export_scene.gltf(**kw)
print('wrote', OUT, len(arcs), 'arcs', ntris, 'triangles', END, 'frames')

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.13, 0.13, 0.13, 1)
    scene.world = world
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    cam.data.lens = 85
    scene.collection.objects.link(cam)
    cam.location = (2.6, -8.0, 1.6)
    cam.rotation_euler = Vector((-2.6, 8.0, -1.6)).to_track_quat('-Z', 'Y').to_euler()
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
    for f in [int(x) for x in (argv[3].split(',') if len(argv) > 3 else [str(END)])]:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(PREVIEW, f'{TOKEN}{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('previews', PREVIEW)
