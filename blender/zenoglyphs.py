# The Zenoglyphs logo: a sharp Z with a bar across its diagonal, and its assembly.
# blender -b --factory-startup --python blender/zenoglyphs.py -- <out.glb>
#
# The mark lives in the alpha channel of public/refs/zenoglyphs/logo.png; its
# colour channels are a blurred bleed of the fill and are not the logo. The
# corners below were measured from that alpha at 2048 px: every stroke is 173 px
# wide, the diagonal runs between x + y = 1925 and x + y = 2169, and the bar
# crosses it at the centre between x - y = -122 and 122, from x + y = 1605 to
# 2489. The Z is drawn on in three.js along its stroke; the bar slides in.
import bpy, bmesh, math, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'public/models/zenoglyphs.glb'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
END = 96
scene.frame_start, scene.frame_end = 1, END

C = 1023.5
K = 2.0 / 1065.0
DEPTH = 0.2


def px(x, y):
    return Vector(((x - C) * K, (C - y) * K))


Z_PX = [(491, 491), (1678, 491), (785, 1384), (1556, 1384), (1556, 1556), (369, 1556), (1262, 663), (491, 663)]
BAR_PX = [(863.5, 741.5), (1305.5, 1183.5), (1183.5, 1305.5), (741.5, 863.5)]


def mat(name, color, metal=0.0, rough=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    return m


MATS = [mat('M_Face', (0.13, 0.79, 0.06)), mat('M_Side', (0.05, 0.3, 0.02), 0.2, 0.3), mat('M_Back', (0.01, 0.03, 0.01), 0.5, 0.35)]
FACE, SIDE, BACK = range(3)

root = bpy.data.objects.new('Glyph', None)
scene.collection.objects.link(root)
root.rotation_euler = (math.pi / 2, 0, 0)


def slab(name, poly, z0, z1, bevel):
    bm = bmesh.new()
    vs = [bm.verts.new((p.x, p.y, z0)) for p in poly]
    f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.z > 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    for m in MATS:
        ob.data.materials.append(m)
    bv = ob.modifiers.new('Bevel', 'BEVEL')
    bv.width = bevel
    bv.segments = 5
    bv.limit_method = 'ANGLE'
    bv.angle_limit = math.radians(30)
    bv.harden_normals = True
    bv.miter_outer = 'MITER_ARC'
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier='Bevel')
    ob.select_set(False)
    for p in ob.data.polygons:
        n = p.normal
        p.material_index = FACE if n.z > 0.97 else BACK if n.z < -0.97 else SIDE
        p.use_smooth = True
    ob.parent = root
    return ob


zed = slab('Z', [px(*p) for p in Z_PX], -DEPTH / 2, DEPTH / 2, 0.012)
bar = slab('Bar', [px(*p) for p in BAR_PX], -DEPTH / 2 - 0.02, DEPTH / 2 + 0.028, 0.012)
ALL = [zed, bar]
tris = 0
for ob in ALL:
    ob.data.calc_loop_triangles()
    tris += len(ob.data.loop_triangles)


def key(ob, f, loc):
    ob.location = loc
    ob.keyframe_insert('location', frame=f)


# The Z stays put (three.js draws it on); its keys only give it a clip as long
# as the assembly. The bar slides in along its own axis from off frame.
key(zed, 1, (0, 0, 0))
key(zed, END, (0, 0, 0))
axis = Vector((-1, 1, 0)).normalized()
key(bar, 1, axis * 3.2)
key(bar, 50, axis * 3.2)
key(bar, 66, -axis * 0.03)
key(bar, 72, (0, 0, 0))
key(bar, END, (0, 0, 0))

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
print('wrote', OUT, len(ALL), 'parts', tris, 'triangles')
