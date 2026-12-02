"""Build the skinned teacher in Blender from teacher_data.npz (see prep_teacher.py) and export web/assets/teacher.glb.
Run:  blender.exe -b --factory-startup --python build_teacher.py
Every bone has a world-aligned rest orientation, so a bone's local rotation is exactly the axis-angle the retarget gives.
"""
import os, json, math
import numpy as np
import bpy
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
D = np.load(os.path.join(HERE, "teacher_data.npz"))
NAMES = json.load(open(os.path.join(HERE, "teacher_bones.json")))["names"]
ANIM = json.load(open(os.path.join(HERE, "teacher_anim.json")))
V, T, PARENT, HEAD, TOP, TW, FACE = D["verts"], D["tris"], D["parent"], D["head"], D["top"], D["tw"], D["face_region"]

SCALE = 1.70 / (V[:, 1].max() - V[:, 1].min())      # the teacher is about 1.70 m
FOOT = V[:, 1].min()


def to_b(p):
    """MakeHuman (x right, y up, z forward) -> Blender metres (x, y, z up; forward is -y), feet on the floor"""
    p = np.asarray(p, float)
    return Vector((p[0] * SCALE, -p[2] * SCALE, (p[1] - FOOT) * SCALE))


def axis_b(a):
    return Vector((a[0], -a[2], a[1]))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- materials, colours from the photos of the teacher ----
# 士貴老師.jpeg：深藍西裝外套、淺藍襯衫（領口開著、沒打領帶）、黑髮、黑色圓框眼鏡。cap 區域（頭頂）改成頭髮的顏色。
COLORS = {"skin": "#c8906c", "jacket": "#1d2338", "trousers": "#1d2338", "shoes": "#141416", "hair": "#1c1a1b", "cap": "#1c1a1b",
          "shirt": "#a9c8e4", "glasses": "#17181a"}
REG = ["skin", "jacket", "trousers", "shoes", "hair", "cap"]


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_mat(name):
    h = COLORS[name].lstrip("#")
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)], 1)
    b.inputs["Roughness"].default_value = 0.85
    return m


MATS = {n: make_mat(n) for n in REG}

# ---- armature ----
arm_data = bpy.data.armatures.new("teacher_rig")
arm_ob = bpy.data.objects.new("teacher_rig", arm_data)
scene.collection.objects.link(arm_ob)
bpy.context.view_layer.objects.active = arm_ob
bpy.ops.object.mode_set(mode="EDIT")
ebones = []
for i, n in enumerate(NAMES):
    eb = arm_data.edit_bones.new(n)
    eb.head = to_b(HEAD[i])
    eb.tail = eb.head + Vector((0, 0.02, 0))        # same direction for all: world-aligned rest orientation
    eb.roll = 0.0
    ebones.append(eb)
for i, p in enumerate(PARENT):
    if p >= 0:
        ebones[i].parent = ebones[p]
bpy.ops.object.mode_set(mode="OBJECT")

# ---- body mesh ----
me = bpy.data.meshes.new("teacher_body")
verts = [to_b(v)[:] for v in V]
me.from_pydata(verts, [], [tuple(int(i) for i in t) for t in T])
me.update()
for n in REG:
    me.materials.append(MATS[n])
# 西裝、頭髮、鞋子是另外的衣服網格（prep_teacher.py 輸出 teacher_clothes.npz）；它們蓋住的身體面先拿掉，避免穿出來
C = np.load(os.path.join(HERE, "teacher_clothes.npz"))
_remap = -np.ones(int(C["used"].max()) + 1, int)
_remap[C["used"]] = np.arange(len(C["used"]))
_hidden = np.zeros(len(V), bool)
for _k in ("suit", "shoes"):
    _d = C[f"{_k}_delete"]
    _d = _d[_d < len(_remap)]
    _d = _remap[_d]
    _hidden[_d[_d >= 0]] = True
_keep = ~_hidden[T].all(axis=1)
print("body faces hidden under clothes:", int((~_keep).sum()), "of", len(T))
T = T[_keep]
FACE = np.array(FACE)[_keep]
me.clear_geometry()
me.from_pydata(verts, [], [tuple(int(i) for i in t) for t in T])
me.update()
me.polygons.foreach_set("material_index", [int(r) for r in FACE])
body = bpy.data.objects.new("teacher_body", me)
scene.collection.objects.link(body)
for n in NAMES:
    body.vertex_groups.new(name=n)
for vi in range(len(V)):
    for k in range(4):
        w = float(TW[vi, k])
        if w > 1e-4:
            body.vertex_groups[NAMES[int(TOP[vi, k])]].add([vi], w, "REPLACE")
mod = body.modifiers.new("rig", "ARMATURE")
mod.object = arm_ob
body.parent = arm_ob
for poly in me.polygons:
    poly.use_smooth = True

# ---- 圓框眼鏡（剛性跟著頭骨）。老師穿西裝、不戴帽子，也沒有馬尾 ----
head_idx = NAMES.index("head")
headv = V[np.array([i for i in range(len(V)) if NAMES[int(TOP[i, 0])] in ("head", "jaw")])]
eye_y = float(D["eye_y"])
zfront, zback = headv[:, 2].max(), headv[:, 2].min()


def rigid_box(name, centre_mh, size_mh, mat):
    c, s = to_b(centre_mh), Vector(size_mh) * SCALE
    bm_me = bpy.data.meshes.new(name)
    hx, hy, hz = s.x / 2, s.y / 2, s.z / 2
    pts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    bm_me.from_pydata([tuple(c + Vector(p)) for p in pts], [], faces)
    bm_me.update()
    bm_me.materials.append(mat)
    ob = bpy.data.objects.new(name, bm_me)
    scene.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name="head")
    vg.add(list(range(8)), 1.0, "REPLACE")
    m = ob.modifiers.new("rig", "ARMATURE")
    m.object = arm_ob
    ob.parent = arm_ob
    return ob


# in MakeHuman axes: x width, y height, z depth. Blender size tuple is (x, y, z) of the *Blender* box, so give (width, depth, height)
MATS["glasses"] = make_mat("glasses")


def head_rigid(ob, mat):
    ob.data.materials.append(mat)
    vg = ob.vertex_groups.new(name="head")
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    m = ob.modifiers.new("rig", "ARMATURE")
    m.object = arm_ob
    ob.parent = arm_ob
    for poly in ob.data.polygons:
        poly.use_smooth = False


GLASS_Z = zfront - 0.2                 # 鏡片的前後位置（MakeHuman 單位，約 1 單位 = 0.1 m 左右）
for sx in (-1, 1):
    c = to_b((sx * 0.31, eye_y, GLASS_Z))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.0045, major_segments=14, minor_segments=4,
                                     rotation=(math.pi / 2, 0, 0), location=c)
    head_rigid(bpy.context.object, MATS["glasses"])
rigid_box("glasses_bridge", (0, eye_y + 0.05, GLASS_Z), (0.16, 0.05, 0.05), MATS["glasses"])
for sx in (-1, 1):                      # 鏡腳：從鏡框往耳朵方向
    rigid_box(f"glasses_arm{sx}", (sx * 0.74, eye_y + 0.05, GLASS_Z - 0.5), (0.04, 1.0, 0.04), MATS["glasses"])

# ---- 衣服網格：每個頂點最多 4 根骨頭，和身體用同一副骨架 ----
MATS["shirt"] = make_mat("shirt")


def garment_object(key, mats_and_faces):
    """mats_and_faces: list of (material, boolean mask over the garment's triangles)"""
    gv, gt, top, tw = C[f"{key}_verts"], C[f"{key}_tris"], C[f"{key}_top"], C[f"{key}_tw"]
    m = bpy.data.meshes.new(f"teacher_{key}")
    m.from_pydata([to_b(v)[:] for v in gv], [], [tuple(int(i) for i in t) for t in gt])
    m.update()
    idx_of = {}
    for mat, mask in mats_and_faces:
        m.materials.append(mat)
        idx_of[mat.name] = len(m.materials) - 1
    mi = np.zeros(len(gt), int)
    for mat, mask in mats_and_faces:
        mi[mask] = idx_of[mat.name]
    m.polygons.foreach_set("material_index", [int(x) for x in mi])
    ob = bpy.data.objects.new(f"teacher_{key}", m)
    scene.collection.objects.link(ob)
    for n in NAMES:
        ob.vertex_groups.new(name=n)
    for vi in range(len(gv)):
        for k in range(4):
            w = float(tw[vi, k])
            if w > 1e-4:
                ob.vertex_groups[NAMES[int(top[vi, k])]].add([vi], w, "REPLACE")
    md = ob.modifiers.new("rig", "ARMATURE")
    md.object = arm_ob
    ob.parent = arm_ob
    for poly in m.polygons:
        poly.use_smooth = True
    return ob


# 西裝那一件的貼圖分區：u > 0.74 是襯衫、領帶、釦子，其餘是外套和褲子。老師沒打領帶，領帶區當襯衫的前襟，用襯衫的淺藍
_u, _top = C["suit_tri_uv"][:, 0], 1 - C["suit_tri_uv"][:, 1]
_sheet = _u > 0.74
MATS["suit"] = make_mat("jacket")
garment_object("suit", [(MATS["suit"], ~_sheet), (MATS["shirt"], _sheet)])
garment_object("hair", [(MATS["hair"], np.ones(len(C["hair_tris"]), bool))])
garment_object("shoes", [(MATS["shoes"], np.ones(len(C["shoes_tris"]), bool))])

# ---- walk animation ----
scene.render.fps = 24
scene.render.fps_base = ANIM["duration"]          # 24 frames take exactly one gait cycle
act = bpy.data.actions.new("walk")
arm_ob.animation_data_create()
arm_ob.animation_data.action = act
bpy.context.view_layer.objects.active = arm_ob
bpy.ops.object.mode_set(mode="POSE")
for pb in arm_ob.pose.bones:
    pb.rotation_mode = "QUATERNION"
frames = ANIM["walk"]
N = len(frames)
for fi in range(N + 1):                           # the extra last key repeats the first, so the cycle loops
    rot = frames[fi % N]
    for pb in arm_ob.pose.bones:
        r = rot.get(pb.name)
        pb.rotation_quaternion = Quaternion(axis_b(r[:3]).normalized(), math.radians(r[3])) if r else Quaternion((1, 0, 0, 0))
        pb.keyframe_insert("rotation_quaternion", frame=1 + fi)
bpy.ops.object.mode_set(mode="OBJECT")
for fc in act.fcurves if hasattr(act, "fcurves") else []:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
scene.frame_start, scene.frame_end = 1, N + 1

out = os.path.join(ROOT, "web", "assets", "teacher.glb")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=True, export_skins=True, export_apply=False, export_yup=True)
print("exported", os.path.getsize(out) // 1024, "KB;", N, "frames;", len(NAMES), "bones; height", round(V[:, 1].max() - V[:, 1].min(), 2), "units x", round(SCALE, 4))
