"""Render the PieCyfer 3D logo animation with Blender (headless):

  blender -b -P blender_logo.py -- <out_dir> [frames=96] [size=900]

Writes <out_dir>/f_####.png (RGBA, transparent). credits.py turns them into a WebM with alpha.
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mark  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(__file__), "_render")
FRAMES = int(argv[1]) if len(argv) > 1 else 96
SIZE = int(argv[2]) if len(argv) > 2 else 900
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.fps = 30
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines), engines[0])
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass

S = 1 / 100.0  # 600px box -> 6m


def hexrgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1,)


def material(name, color, metallic, rough, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for key in ("Coat Weight", "Clearcoat"):
        if key in b.inputs:
            b.inputs[key].default_value = coat
    return m


GREY = material("PC Graphite", mark.GREY, 0.55, 0.32, 0.4)
BLUE = material("PC Blue", mark.BLUE, 0.1, 0.18, 0.8)


def slab(name, pts, depth, mat):
    verts = [((x - mark.C) * S, -(y - mark.C) * S, 0) for x, y in pts]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], [list(range(len(verts)))]); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    sol = ob.modifiers.new("depth", "SOLIDIFY"); sol.thickness = depth; sol.offset = 0
    bev = ob.modifiers.new("bevel", "BEVEL"); bev.width = 0.06; bev.segments = 4; bev.limit_method = "ANGLE"
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = False
    return ob


a = slab("PieceA", mark.piece_a(), 0.55, GREY)
b = slab("PieceB", mark.piece_b(), 0.55, GREY)
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=mark.DOT_R * S, location=(0, 0, 0))
dot = bpy.context.active_object; dot.name = "Dot"; dot.scale.z = 0.42
dot.data.materials.append(BLUE)
bpy.ops.object.shade_smooth()

# Pivot everything at the logo centre
root = bpy.data.objects.new("Logo", None); bpy.context.collection.objects.link(root)
for o in (a, b, dot):
    o.parent = root

# Camera and light
cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 85
cam = bpy.data.objects.new("Cam", cam_d); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -21.5, 2.2); cam.rotation_euler = (math.radians(84), 0, 0)
for name, loc, energy, size in (("Key", (-6, -8, 7), 1600, 6), ("Rim", (7, 5, 4), 1400, 4), ("Fill", (5, -9, -2), 500, 8)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size
    lo = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(lo); lo.location = loc
    tr = lo.constraints.new("TRACK_TO"); tr.target = root; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (0.05, 0.06, 0.09, 1); bg.inputs[1].default_value = 0.6


def key(ob, frame, **props):
    for k, v in props.items():
        setattr(ob, k, v); ob.keyframe_insert(data_path=k, frame=frame)


# Logo stands upright facing the camera
root.rotation_euler = (math.radians(90), 0, 0)
# Pieces swing in (staggered), the dot pops, then a slow settle and a gentle turn.
key(a, 1, rotation_euler=(0, 0, math.radians(-120)), scale=(0.6, 0.6, 0.6))
key(a, 30, rotation_euler=(0, 0, math.radians(4)), scale=(1, 1, 1))
key(a, 38, rotation_euler=(0, 0, 0))
key(b, 8, rotation_euler=(0, 0, math.radians(120)), scale=(0.6, 0.6, 0.6))
key(b, 36, rotation_euler=(0, 0, math.radians(-4)), scale=(1, 1, 1))
key(b, 44, rotation_euler=(0, 0, 0))
key(dot, 1, scale=(0.0, 0.0, 0.0))
key(dot, 34, scale=(0.0, 0.0, 0.0))
key(dot, 46, scale=(1.12, 1.12, 0.47))
key(dot, 54, scale=(1, 1, 0.42))
key(root, 1, rotation_euler=(math.radians(90), 0, math.radians(-28)))
key(root, 48, rotation_euler=(math.radians(90), 0, math.radians(6)))
key(root, FRAMES, rotation_euler=(math.radians(90), 0, math.radians(0)))
for ob in (a, b, dot, root):
    if ob.animation_data and ob.animation_data.action:
        act = ob.animation_data.action
        curves = getattr(act, "fcurves", None) or [c for layer in getattr(act, "layers", []) for st in layer.strips for cb in st.channelbags for c in cb.fcurves]
        for fc in curves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"; kp.easing = "AUTO"

sc.render.filepath = os.path.join(OUT, "f_")
bpy.ops.render.render(animation=True)
print("RENDERED", FRAMES, "frames ->", OUT)
