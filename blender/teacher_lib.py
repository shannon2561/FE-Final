"""The skinned teacher as a module: importing it builds him into bpy.context.scene (no scene reset), so the classroom render scripts can use him.
Same build as build_teacher.py (which exports the web glb).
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
_fd = os.path.join(HERE, "face_delta.npz")
if os.path.exists(_fd) and not os.environ.get("NO_FACE_FIT"):     # head reshaped to the reference photos (face_fit.py)
    V = V + np.load(_fd)["delta"]

SCALE = 1.70 / (V[:, 1].max() - V[:, 1].min())      # the teacher is about 1.70 m
FOOT = V[:, 1].min()
BODY_ADJ = bool(os.environ.get('BODY_ADJ'))      # off: the proportions now come from MakeHuman's own modifiers (prep_teacher.py), and the suit is the original asset
if BODY_ADJ:
    import body_adjust as BA      # proportions measured from his photos; warps body, bones, suit, shoes together (see body_adjust.py)
    _W = BA.Warp(V)
    V = _W(V); HEAD = _W(HEAD)
    SCALE, FOOT = _W.SCALE, _W.FOOT


def to_b(p):
    """MakeHuman (x right, y up, z forward) -> Blender metres (x, y, z up; forward is -y), feet on the floor"""
    p = np.asarray(p, float)
    return Vector((p[0] * SCALE, -p[2] * SCALE, (p[1] - FOOT) * SCALE))


def axis_b(a):
    return Vector((a[0], -a[2], a[1]))


scene = bpy.context.scene

# ---- materials, colours from the photos of the teacher ----
# 士貴老師.jpeg：深藍西裝外套、淺藍襯衫（領口開著、沒打領帶）、黑髮、黑色圓框眼鏡。cap 區域（頭頂）改成頭髮的顏色。
COLORS = {"skin": "#c4917a", "jacket": "#1d2338", "trousers": "#1d2338", "shoes": "#141416", "hair": "#1c1a1b", "cap": "#1c1a1b",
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
# skin: a touch of subsurface scattering so the hands and neck look like skin and not plastic; shoes: polished leather
_sk = next(n for n in MATS["skin"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_sk.inputs["Roughness"].default_value = 0.55
for _nm, _v in (("Subsurface Weight", 0.25), ("Specular IOR Level", 0.3)):
    try:
        _sk.inputs[_nm].default_value = _v
    except KeyError:
        pass
try:
    _sk.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    _sk.inputs["Subsurface Scale"].default_value = 0.01
except KeyError:
    pass
_sh = next(n for n in MATS["shoes"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_sh.inputs["Roughness"].default_value = 0.32
try:
    _sh.inputs["Specular IOR Level"].default_value = 0.6
except KeyError:
    pass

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
C = dict(np.load(os.path.join(HERE, "teacher_clothes.npz")))
_ix = {n: i for i, n in enumerate(NAMES)}
_sv = C["suit_verts"].copy()
_names_top = np.array([NAMES[int(t)] for t in C["suit_top"][:, 0]])
TROUSER_WIDE = float(os.environ.get("TROUSER_WIDE", "1.14"))
for _sd in ("L", "R"):
    _m = np.array([(n.startswith(("upperleg", "lowerleg", "foot")) and n.endswith("." + _sd)) for n in _names_top])
    if not _m.any():
        continue
    _hp, _an = HEAD[_ix["upperleg01." + _sd]], HEAD[_ix["foot." + _sd]]
    _t = np.clip((_sv[:, 1] - _hp[1]) / (_an[1] - _hp[1]), -1, 2)
    _cx = _hp[0] + _t * (_an[0] - _hp[0]); _cz = _hp[2] + _t * (_an[2] - _hp[2])
    _r = np.hypot(_sv[:, 0] - _cx, _sv[:, 2] - _cz)
    _bins = np.linspace(0.05, 1.0, 20)
    _rb = np.array([np.median(_r[_m & (_t >= a) & (_t < b)]) if (_m & (_t >= a) & (_t < b)).sum() > 5 else np.nan for a, b in zip(_bins[:-1], _bins[1:])])
    _tm = (_bins[:-1] + _bins[1:]) / 2
    _ok = ~np.isnan(_rb)
    _Rt = TROUSER_WIDE * np.nanmedian(_rb[(_tm > 0.25) & (_tm < 0.5)])          # straight leg: every height as wide as the thigh/knee
    _rc = np.interp(np.clip(_t, _tm[_ok][0], _tm[_ok][-1]), _tm[_ok], _rb[_ok])
    _f = np.clip(_Rt / np.maximum(_rc, 1e-6), 1.0, 1.7)
    _w = np.clip((_t - 0.10) / 0.30, 0, 1); _w = _w * _w * (3 - 2 * _w)
    _f = 1 + (_f - 1) * _w
    _f = np.where(_m, _f, 1.0)
    _sv[:, 0] = _cx + (_sv[:, 0] - _cx) * _f
    _sv[:, 2] = _cz + (_sv[:, 2] - _cz) * _f
C["suit_verts"] = _sv
if BODY_ADJ:
    C.update(dict(np.load(os.path.join(HERE, "teacher_clothes_fit.npz"))))      # warped + tailored suit and shoes (prep_body.py)
_remap = -np.ones(int(C["used"].max()) + 1, int)
_remap[C["used"]] = np.arange(len(C["used"]))
_hidden = np.zeros(len(V), bool)
for _k in ("suit", "shoes"):
    _d = C[f"{_k}_delete"]
    _d = _d[_d < len(_remap)]
    _d = _remap[_d]
    _hidden[_d[_d >= 0]] = True
NEW_HEAD = os.path.exists(os.path.join(HERE, "teacher_head.npz")) and not os.environ.get("NO_NEW_HEAD")     # the head rebuilt from the reference photos
_keep = ~_hidden[T].all(axis=1)
if NEW_HEAD:
    # every face of the MakeHuman head: the jaw bone's lowest vertex marks the chin; anything whose centre is above a little below it is head (ears, eyes, mouth, face muscles)
    _jaw = [i for i in range(len(V)) if NAMES[int(TOP[i, 0])] == "jaw"]
    _chin_mh = V[_jaw][:, 1].min()
    NECK_BODY = bool(os.environ.get("NECK_BODY", ""))        # use the body's own neck (muscles, shape) instead of a plain tube
    _keep &= ~(V[T][:, :, 1].mean(1) > _chin_mh - (0.0 if NECK_BODY else 0.12))
# the skin of the upper back pokes through the jacket (the body's trapezius is fuller than the cloth there): hide it, the collar and the head cover that spot
_ch = (V[T][:, :, 1].mean(1) - FOOT) * SCALE
_cx = np.abs(V[T][:, :, 0].mean(1)) * SCALE
_cz = V[T][:, :, 2].mean(1) * SCALE
_keep &= ~((_ch > 1.28) & (_ch < (1.40 if NEW_HEAD and NECK_BODY else 1.50)) & (_cx < 0.14) & (_cz < -0.025))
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
for sx in ((-1, 1) if not NEW_HEAD else ()):
    c = to_b((sx * 0.31, eye_y, GLASS_Z))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.0045, major_segments=14, minor_segments=4,
                                     rotation=(math.pi / 2, 0, 0), location=c)
    head_rigid(bpy.context.object, MATS["glasses"])
if not NEW_HEAD:
    rigid_box("glasses_bridge", (0, eye_y + 0.05, GLASS_Z), (0.16, 0.05, 0.05), MATS["glasses"])
for sx in ((-1, 1) if not NEW_HEAD else ()):                      # 鏡腳：從鏡框往耳朵方向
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
def garment_textured(key, tex_dir, diffuse, normal, spec):
    """The suit from the MakeHuman clothing pack (toigo_male_suit_3, CC0), with its own polygons, UV layout and cloth textures"""
    gv, top, tw = C[f"{key}_verts"], C[f"{key}_top"], C[f"{key}_tw"]
    plen, pv, pvt, vt = C[f"{key}_poly_len"], C[f"{key}_poly_v"], C[f"{key}_poly_vt"], C[f"{key}_vt"]
    m = bpy.data.meshes.new(f"teacher_{key}")
    polys, k = [], 0
    for n_ in plen:
        polys.append(tuple(int(i) for i in pv[k:k + n_])); k += int(n_)
    m.from_pydata([to_b(v)[:] for v in gv], [], polys)
    m.update()
    uvl = m.uv_layers.new(name="UVMap")
    for li in range(len(pv)):
        uvl.data[li].uv = (float(vt[pvt[li]][0]), float(vt[pvt[li]][1]))
    mat = bpy.data.materials.new("suit_cloth")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    def img(name, cs):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(tex_dir, name))
        n.image.colorspace_settings.name = cs
        return n
    d = img(diffuse, "sRGB")
    nt.links.new(d.outputs["Color"], bsdf.inputs["Base Color"])
    if "bump" in normal.lower():
        nm = nt.nodes.new("ShaderNodeBump")
        nm.inputs["Strength"].default_value = 0.35
        nt.links.new(img(normal, "Non-Color").outputs["Color"], nm.inputs["Height"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.8
        nt.links.new(img(normal, "Non-Color").outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.72           # wool: matt, a soft sheen
    for nme, val in (("Specular IOR Level", 0.25), ("Sheen Weight", 0.25), ("Sheen Roughness", 0.5)):
        try:
            bsdf.inputs[nme].default_value = val
        except KeyError:
            pass
    m.materials.append(mat)
    ob = bpy.data.objects.new(f"teacher_{key}", m)
    scene.collection.objects.link(ob)
    for n in NAMES:
        ob.vertex_groups.new(name=n)
    for vi in range(len(gv)):
        for kk in range(4):
            w = float(tw[vi, kk])
            if w > 1e-4:
                ob.vertex_groups[NAMES[int(top[vi, kk])]].add([vi], w, "REPLACE")
    md = ob.modifiers.new("rig", "ARMATURE")
    md.object = arm_ob
    ob.parent = arm_ob
    for poly in m.polygons:
        poly.use_smooth = True
    return ob


garment_textured("suit", os.path.join(HERE, "suit_tex"), "Suit-tie-Jacket-diff-navy-redtie.png", "Suit-tie-Jacket-bump.png", "Suit-tie-Jacket-spec.png")
if not NEW_HEAD:
    garment_object("hair", [(MATS["hair"], np.ones(len(C["hair_tris"]), bool))])
garment_object("shoes", [(MATS["shoes"], np.ones(len(C["shoes_tris"]), bool))])

if NEW_HEAD:
    _H = np.load(os.path.join(HERE, "teacher_head.npz"))
    hm = bpy.data.meshes.new("teacher_head")
    hm.from_pydata([tuple(float(c) for c in v) for v in _H["verts"]], [], [tuple(int(i) for i in f) for f in _H["faces"]])
    hm.update()
    attr = hm.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    rgba = np.ones((len(_H["verts"]), 4), np.float32)
    rgba[:, :3] = _H["colors"]
    attr.data.foreach_set("color", rgba.ravel())
    hmat = bpy.data.materials.new("head_skin")
    hmat.use_nodes = True
    _nt = hmat.node_tree
    _b = _nt.nodes["Principled BSDF"]
    _vc = _nt.nodes.new("ShaderNodeVertexColor")
    _vc.layer_name = "Col"
    _nt.links.new(_vc.outputs["Color"], _b.inputs["Base Color"])
    _b.inputs["Roughness"].default_value = 0.8
    try:
        _b.inputs["Specular IOR Level"].default_value = 0.05
    except KeyError:
        pass
    # the head model is an open shell below the jaw: its inside must not show (it renders black), so back faces are transparent
    _out = next(n for n in _nt.nodes if n.type == "OUTPUT_MATERIAL")
    _geo = _nt.nodes.new("ShaderNodeNewGeometry"); _tr = _nt.nodes.new("ShaderNodeBsdfTransparent"); _mx = _nt.nodes.new("ShaderNodeMixShader")
    _nt.links.new(_geo.outputs["Backfacing"], _mx.inputs["Fac"])
    _nt.links.new(_b.outputs["BSDF"], _mx.inputs[1]); _nt.links.new(_tr.outputs["BSDF"], _mx.inputs[2])
    _nt.links.new(_mx.outputs["Shader"], _out.inputs["Surface"])
    hm.materials.append(hmat)
    head_ob = bpy.data.objects.new("teacher_head_new", hm)
    scene.collection.objects.link(head_ob)
    for poly in hm.polygons:
        poly.use_smooth = True
    vg = head_ob.vertex_groups.new(name="head")
    vg.add(list(range(len(_H["verts"]))), 1.0, "REPLACE")
    md = head_ob.modifiers.new("rig", "ARMATURE")
    md.object = arm_ob
    head_ob.parent = arm_ob
    # the neck: the suit hides the body's neck skin together with the torso, so a plain skin tube joins the jaw to the collar (inside the collar it is all that shows)
    if "neck" in _H.files:
        _cx0, _cy0, _rx, _ry, _zc, _zb, _cyb, _rxb, _ryb = [float(v) for v in _H["neck"][:9]]
        # where the shirt collar actually is: the topmost ring of the shirt part of the suit (UV block top right of its texture)
        _plen, _pv, _pvt, _vt = C["suit_poly_len"], C["suit_poly_v"], C["suit_poly_vt"], C["suit_vt"]
        _sh = np.zeros(len(C["suit_verts"]), bool); _k0 = 0
        for _n in _plen:
            _uv = _vt[_pvt[_k0:_k0 + int(_n)]]
            if (_uv[:, 0] > 0.74).all() and (_uv[:, 1] > 0.78).all():
                _sh[_pv[_k0:_k0 + int(_n)]] = True
            _k0 += int(_n)
        if _sh.any():
            _sw = C["suit_verts"][_sh]
            _bx, _by, _bz = _sw[:, 0] * SCALE, -_sw[:, 2] * SCALE, (_sw[:, 1] - FOOT) * SCALE
            _ring = _bz > _bz.max() - 0.035
            _cx0 = float(_bx[_ring].mean()); _cyb = float(_by[_ring].mean())
            _rxb = float((_bx[_ring].max() - _bx[_ring].min()) / 2 * 0.86); _ryb = float((_by[_ring].max() - _by[_ring].min()) / 2 * 0.86)
            _zb = float(_bz.max()) - 0.04
            print("collar ring: centre y %.3f, half-sizes %.3f x %.3f, top z %.3f" % (_cyb, _rxb, _ryb, _bz.max()))
        _segs, _rings = 28, 7
        _verts, _faces = [], []
        for _k in range(_rings):
            _u = _k / (_rings - 1)
            _z = _zc + (_zb - _zc) * _u
            _cy_k, _rx_k, _ry_k = _cy0 + (_cyb - _cy0) * _u, _rx + (_rxb - _rx) * _u, _ry + (_ryb - _ry) * _u
            for _j in range(_segs):
                _a = 2 * math.pi * _j / _segs
                _verts.append((_cx0 + math.cos(_a) * _rx_k, _cy_k + math.sin(_a) * _ry_k, _z))
        for _k in range(_rings - 1):
            for _j in range(_segs):
                _a, _b = _k * _segs + _j, _k * _segs + (_j + 1) % _segs
                _faces.append((_a, _b, _b + _segs, _a + _segs))
        _nm = bpy.data.meshes.new("teacher_neck"); _nm.from_pydata(_verts, [], _faces); _nm.update()
        _nmat = bpy.data.materials.new("neck_skin"); _nmat.use_nodes = True
        _nb = next(n for n in _nmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _nc = [float(v) for v in _H["neck_color"]]
        _nb.inputs["Base Color"].default_value = (_nc[0], _nc[1], _nc[2], 1)
        _nb.inputs["Roughness"].default_value = 0.8
        _nm.materials.append(_nmat)
        _no = bpy.data.objects.new("teacher_neck", _nm); scene.collection.objects.link(_no)
        for _p in _nm.polygons:
            _p.use_smooth = True
        _vh, _vn = _no.vertex_groups.new(name="head"), _no.vertex_groups.new(name="neck01")
        for _k in range(_rings):
            _u = _k / (_rings - 1)
            for _j in range(_segs):
                _vh.add([_k * _segs + _j], max(0.0, 1.0 - 1.6 * _u), "REPLACE")
                _vn.add([_k * _segs + _j], min(1.0, 0.2 + 1.6 * _u) if _u < 0.625 else 1.0, "REPLACE")
        _nmd = _no.modifiers.new("rig", "ARMATURE"); _nmd.object = arm_ob
        _no.parent = arm_ob
    # clean round glasses over the photo's own frame (the mesh's rough ring was flattened into the face)
    MATS["glasses"] = make_mat("glasses")
    _r = float(_H["ring_r"])
    for _c in _H["lens3"]:
        bpy.ops.mesh.primitive_torus_add(major_radius=_r, minor_radius=0.0016, major_segments=48, minor_segments=6, rotation=(math.pi / 2, 0, 0),
                                         location=(float(_c[0]), float(_c[1]) - 0.0015, float(_c[2])))
        head_rigid(bpy.context.object, MATS["glasses"])
        bpy.context.object.name = "glasses_ring"
    from mathutils import Vector as _V
    for _c, _e in zip(sorted(_H["lens3"], key=lambda q: q[0]), _H["arm_end"]):
        _p0 = _V((float(_c[0]) + (-1 if _c[0] < 0 else 1) * _r, float(_c[1]) - 0.0015, float(_c[2]) + _r * 0.35))
        _p1 = _V((float(_e[0]), float(_e[1]), float(_e[2])))
        _d = _p1 - _p0
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0014, depth=_d.length, location=(_p0 + _p1) / 2)
        bpy.context.object.rotation_mode = 'QUATERNION'
        bpy.context.object.rotation_quaternion = _d.to_track_quat('Z', 'Y')
        head_rigid(bpy.context.object, MATS["glasses"])
    _a, _b2 = _H["lens3"][0], _H["lens3"][1]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0016, depth=float(abs(_b2[0] - _a[0]) - 2 * _r) + 0.002, rotation=(0, math.pi / 2, 0),
                                        location=(float((_a[0] + _b2[0]) / 2), float(_a[1]) - 0.0015, float(_a[2]) + _r * 0.35))
    head_rigid(bpy.context.object, MATS["glasses"])


# ---- finish the surfaces: corrective smooth after the rig, then one level of subdivision ----
for _ob in (body, bpy.data.objects.get("teacher_suit"), bpy.data.objects.get("teacher_shoes")):
    if _ob is None:
        continue
    _cs = _ob.modifiers.new("corrective", "CORRECTIVE_SMOOTH")
    _crisp = _ob.name == "teacher_suit"
    _cs.factor = 0.25 if _crisp else 0.55
    _cs.iterations = 5 if _crisp else 14
    _cs.smooth_type = "LENGTH_WEIGHTED"
    _cs.rest_source = "ORCO"
    if _crisp:
        continue
    _ss = _ob.modifiers.new("subsurf", "SUBSURF")
    _ss.levels = 1
    _ss.render_levels = 1
    _ss.use_limit_surface = False

# ---- surface realism: skin pores and colour variation, cloth weave, nails ----
def _box_uv(ob, per_m=20.0):
    """box-projected UV from the rest pose (so a texture does not crawl over the skin when the hand moves)"""
    m = ob.data
    uvl = m.uv_layers.new(name="skinUV")
    co = np.array([v.co[:] for v in m.vertices])
    for poly in m.polygons:
        n = np.abs(np.array(poly.normal[:]))
        ax = int(np.argmax(n))
        for li in poly.loop_indices:
            c = co[m.loops[li].vertex_index]
            u, v = ((c[1], c[2]), (c[0], c[2]), (c[0], c[1]))[ax]
            uvl.data[li].uv = (float(u) * per_m, float(v) * per_m)


def _nodes_skin(mt=None):
    mt = mt or MATS["skin"]; nt = mt.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "skinUV"
    # fine pores
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = "F1"; vor.inputs["Scale"].default_value = 70.0
    nt.links.new(uvn.outputs["UV"], vor.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 260.0; nz.inputs["Detail"].default_value = 3.0
    nt.links.new(uvn.outputs["UV"], nz.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "ADD"
    nt.links.new(vor.outputs["Distance"], mx.inputs[0]); nt.links.new(nz.outputs["Fac"], mx.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.22; bp.inputs["Distance"].default_value = 0.0006
    nt.links.new(mx.outputs["Value"], bp.inputs["Height"])
    # long creases (knuckles, wrinkles) stretched across the finger
    cr = nt.nodes.new("ShaderNodeTexNoise"); cr.inputs["Scale"].default_value = 24.0; cr.inputs["Detail"].default_value = 6.0; cr.inputs["Roughness"].default_value = 0.7
    nt.links.new(uvn.outputs["UV"], cr.inputs["Vector"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.12; bp2.inputs["Distance"].default_value = 0.0015
    nt.links.new(cr.outputs["Fac"], bp2.inputs["Height"])
    # real skin pores: ShareTextures "human skin 5" (CC0), its normal map is the base of the surface detail
    _sd = os.path.join(HERE, "suit_tex", "ambient", "skin5", "human_skin_5-2K")
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(_sd, "2K-human_skin_5_normal.jpg")); im.image.colorspace_settings.name = "Non-Color"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.7, 0.7, 0.7)
    nt.links.new(uvn.outputs["UV"], mp.outputs["Vector"].node.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    nmn = nt.nodes.new("ShaderNodeNormalMap"); nmn.inputs["Strength"].default_value = 0.9
    nt.links.new(im.outputs["Color"], nmn.inputs["Color"])
    nt.links.new(nmn.outputs["Normal"], bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bp2.inputs["Normal"])
    nt.links.new(bp2.outputs["Normal"], b.inputs["Normal"])
    # colour variation: blotchy redness, a little darker in the creases
    bl = nt.nodes.new("ShaderNodeTexNoise"); bl.inputs["Scale"].default_value = 5.0; bl.inputs["Detail"].default_value = 4.0
    nt.links.new(uvn.outputs["UV"], bl.inputs["Vector"])
    mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"; mc.inputs["Factor"].default_value = 0.22
    base = b.inputs["Base Color"].default_value
    mc.inputs["A"].default_value = (base[0] * 0.80, base[1] * 0.74, base[2] * 0.74, 1)
    mc.inputs["B"].default_value = (min(base[0] * 0.95, 1), base[1] * 0.66, base[2] * 0.62, 1)
    nt.links.new(bl.outputs["Fac"], mc.inputs["Factor"])
    dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs["Factor"].default_value = 0.35
    nt.links.new(mc.outputs["Result"], dk.inputs["A"])
    gr = nt.nodes.new("ShaderNodeMath"); gr.operation = "MULTIPLY_ADD"; gr.inputs[1].default_value = 0.5; gr.inputs[2].default_value = 0.62
    nt.links.new(mx.outputs["Value"], gr.inputs[0])
    gc = nt.nodes.new("ShaderNodeCombineColor"); 
    for k in ("Red", "Green", "Blue"):
        nt.links.new(gr.outputs["Value"], gc.inputs[k])
    nt.links.new(gc.outputs["Color"], dk.inputs["B"])
    nt.links.new(dk.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5


def _nodes_cloth(ob, weave_scale, strength):
    """a fine woven-cloth bump on top of the asset's own bump, a slight tonal noise, and a sheen"""
    mt = ob.data.materials[0]; nt = mt.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uvn = nt.nodes.new("ShaderNodeUVMap")
    _fd = os.path.join(HERE, "suit_tex", "ambient", "Fabric082A")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (weave_scale, weave_scale, weave_scale)
    nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexImage"); nz.image = bpy.data.images.load(os.path.join(_fd, "Fabric082A_2K-JPG_Displacement.jpg")); nz.image.colorspace_settings.name = "Non-Color"
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = 0.0006
    nt.links.new(nz.outputs["Color"], bp.inputs["Height"])
    old = next((l for l in nt.links if l.to_socket == b.inputs["Normal"]), None)
    if old:
        nt.links.new(old.from_socket, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # tonal mottling of the wool
    mo = nt.nodes.new("ShaderNodeTexNoise"); mo.inputs["Scale"].default_value = 60.0; mo.inputs["Detail"].default_value = 3.0
    nt.links.new(uvn.outputs["UV"], mo.inputs["Vector"])
    mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs["Factor"].default_value = 0.10
    src = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
    if src:
        nt.links.new(src.from_socket, mm.inputs["A"])
        nt.links.new(mo.outputs["Color"], mm.inputs["B"])
        nt.links.new(mm.outputs["Result"], b.inputs["Base Color"])
    for nme, val in (("Sheen Weight", 0.10), ("Sheen Roughness", 0.5), ("Roughness", 0.66)):
        try:
            b.inputs[nme].default_value = val
        except KeyError:
            pass


_box_uv(body)
_nodes_skin()

_nodes_cloth(bpy.data.objects["teacher_suit"], 30.0, 0.9)

# ---- cloth shoes (canvas): dark cloth upper with a woven texture, white rubber sole. The boot shaft is hidden under the trousers. ----
def _canvas_shoes():
    nt = MATS["shoes"].node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = 0.10; ramp.inputs["From Max"].default_value = 0.13
    ramp.inputs["To Min"].default_value = 1.0; ramp.inputs["To Max"].default_value = 0.0; ramp.clamp = True
    nt.links.new(sep.outputs["Z"], ramp.inputs["Value"])          # 1 on the sole, 0 on the upper
    mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"
    mc.inputs["A"].default_value = (0.020, 0.024, 0.040, 1)       # dark navy canvas
    mc.inputs["B"].default_value = (0.80, 0.78, 0.74, 1)          # rubber sole
    nt.links.new(ramp.outputs["Result"], mc.inputs["Factor"])
    nt.links.new(mc.outputs["Result"], b.inputs["Base Color"])
    rg = nt.nodes.new("ShaderNodeMix"); rg.data_type = "FLOAT"
    rg.inputs["A"].default_value = 0.88; rg.inputs["B"].default_value = 0.45
    nt.links.new(ramp.outputs["Result"], rg.inputs["Factor"]); nt.links.new(rg.outputs["Result"], b.inputs["Roughness"])
    # canvas weave on the upper
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (22, 22, 22)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(os.path.join(HERE, "suit_tex", "ambient", "Fabric082A", "Fabric082A_2K-JPG_Displacement.jpg")); im.image.colorspace_settings.name = "Non-Color"
    nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.0008
    nt.links.new(im.outputs["Color"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    for nme, val in (("Specular IOR Level", 0.2),):
        try:
            b.inputs[nme].default_value = val
        except KeyError:
            pass


_canvas_shoes()

# ---- cloth wrinkles: the suit is subdivided (simple, so the cut stays crisp) and displaced by noise stretched across the limb ----
def _wrinkles(ob):
    gv = C["suit_verts"]
    P = np.array([to_b(v)[:] for v in gv])
    ss = ob.modifiers.new("subdiv", "SUBSURF")
    ss.subdivision_type = "SIMPLE"; ss.levels = 1; ss.render_levels = 2
    zones = []
    for sd in ("L", "R"):
        elb = np.array(to_b(HEAD[NAMES.index("lowerarm01." + sd)])[:])
        d = np.linalg.norm(P - elb, axis=1)
        zones.append((f"w_elbow_{sd}", "lowerarm01." + sd, np.exp(-(d / 0.085) ** 2), (0.25, 0.012, 0.25), 0.0075))
        kn = np.array(to_b(HEAD[NAMES.index("lowerleg01." + sd)])[:])
        d = np.linalg.norm(P - kn, axis=1)
        zones.append((f"w_knee_{sd}", "lowerleg01." + sd, np.exp(-(d / 0.14) ** 2) * (np.abs(P[:, 0]) > 0.0), (0.25, 0.015, 0.25), 0.0045))
        sh = np.array(to_b(HEAD[NAMES.index("upperarm01." + sd)])[:]) + np.array([0, 0, -0.04])
        d = np.linalg.norm(P - sh, axis=1)
        zones.append((f"w_pit_{sd}", "upperarm01." + sd, np.exp(-(d / 0.07) ** 2), (0.25, 0.014, 0.25), 0.0025))
    h = P[:, 2]
    waist = np.exp(-((h - 1.04) / 0.075) ** 2) * (np.abs(P[:, 0]) < 0.30)
    zones.append(("w_waist", "spine01", waist, (0.30, 0.016, 0.30), 0.0020))
    hem = np.clip((0.22 - h) / 0.22, 0, 1) ** 1.5
    for sd in ("L", "R"):
        m = hem * (((P[:, 0] > 0) if sd == "L" else (P[:, 0] < 0)))
        zones.append((f"w_hem_{sd}", "lowerleg01." + sd, m, (0.30, 0.016, 0.30), 0.0040))
    for gname, bone, mask, scl, amp in zones:
        vg = ob.vertex_groups.new(name=gname)
        for vi in np.nonzero(mask > 0.02)[0]:
            vg.add([int(vi)], float(mask[vi]), "REPLACE")
        em = bpy.data.objects.new("wr_" + gname, None)
        scene.collection.objects.link(em)
        em.parent = arm_ob; em.parent_type = "BONE"; em.parent_bone = bone
        em.scale = scl
        tex = bpy.data.textures.new("tx_" + gname, "CLOUDS")
        tex.noise_scale = 0.45; tex.noise_depth = 1; tex.noise_basis = "ORIGINAL_PERLIN"
        tex.intensity = 1.0; tex.contrast = 2.2
        dm = ob.modifiers.new("d_" + gname, "DISPLACE")
        dm.texture = tex; dm.texture_coords = "OBJECT"; dm.texture_coords_object = em
        dm.vertex_group = gname; dm.mid_level = 0.45; dm.strength = amp; dm.direction = "NORMAL"
    # smooth the displaced result a touch so the creases read as cloth folds, not noise
    sm = ob.modifiers.new("fold_smooth", "SMOOTH"); sm.factor = 0.5; sm.iterations = 1


_wrinkles(bpy.data.objects["teacher_suit"])

# ---- height: the teacher is about 173 cm (everything hangs on the rig, so one uniform scale does it) ----
_k_h = float(os.environ.get("TEACHER_H", "173")) / 170.0 / 100.0 * 100.0
arm_ob.scale = (_k_h, _k_h, _k_h)

# ---- poses ----
from mathutils import Quaternion as _Q
for pb in arm_ob.pose.bones:
    pb.rotation_mode = "QUATERNION"
_AX, _AZ = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)


def _rot(name, axis3, ang):
    """world-axis rotation (axes given in the web's y-up space) of a bone, in radians"""
    pb = arm_ob.pose.bones.get(name)
    if pb is not None:
        pb.rotation_quaternion = _Q(axis_b(axis3).normalized(), ang)


def _aim(name, child, target):
    """turn bone `name` so that the segment name -> child points along `target` (Blender world direction). Bones are world-aligned at rest,
    so a bone's local rotation is the world rotation conjugated by what its parents already do. Parents must be posed first."""
    bpy.context.view_layer.update()
    pb = arm_ob.pose.bones[name]
    rest = (arm_ob.data.bones[child].head_local - arm_ob.data.bones[name].head_local).normalized()
    qp = pb.parent.matrix.to_quaternion() if pb.parent else Quaternion((1, 0, 0, 0))
    now = qp @ rest
    qw = now.rotation_difference(Vector(target).normalized())
    pb.rotation_quaternion = qp.inverted() @ qw @ qp
    bpy.context.view_layer.update()


def curl_hand(side, palm_dir, amounts=(0.50, 0.65), thumb=0.25):
    """curl the four fingers toward the palm (palm_dir: Blender world direction the palm faces). Wrist and forearm must be posed first."""
    for k in (2, 3, 4, 5):
        for j, a in enumerate(amounts, start=1):
            name, child = f"finger{k}-{j}.{side}", f"finger{k}-{j + 1}.{side}"
            pb = arm_ob.pose.bones.get(name)
            if pb is None or child not in arm_ob.data.bones:
                continue
            bpy.context.view_layer.update()
            rest = (arm_ob.data.bones[child].head_local - arm_ob.data.bones[name].head_local).normalized()
            cur = pb.parent.matrix.to_quaternion() @ rest
            axis = cur.cross(Vector(palm_dir))
            if axis.length < 1e-6:
                continue
            _aim(name, child, Quaternion(axis.normalized(), a) @ cur)


def _rotm(name, axis3, ang):
    """like _rot but multiplies onto the rotation the bone already has"""
    pb = arm_ob.pose.bones.get(name)
    if pb is not None:
        pb.rotation_quaternion = _Q(axis_b(axis3).normalized(), ang) @ pb.rotation_quaternion


def reset_pose():
    for pb in arm_ob.pose.bones:
        pb.rotation_quaternion = _Q((1, 0, 0, 0))


def pose_walk(t):
    """walk cycle at time t seconds (loops every ANIM['duration'])"""
    frames = ANIM["walk"]
    N = len(frames)
    u = (t / ANIM["duration"]) % 1.0 * N
    i0 = int(u) % N
    i1 = (i0 + 1) % N
    f = u - int(u)
    reset_pose()
    for pb in arm_ob.pose.bones:
        r0, r1 = frames[i0].get(pb.name), frames[i1].get(pb.name)
        if r0 is None and r1 is None:
            continue
        q0 = _Q(axis_b(r0[:3]).normalized(), math.radians(r0[3])) if r0 else _Q((1, 0, 0, 0))
        q1 = _Q(axis_b(r1[:3]).normalized(), math.radians(r1[3])) if r1 else _Q((1, 0, 0, 0))
        pb.rotation_quaternion = q0.slerp(q1, f)


LOOK = 0.0            # head yaw toward the viewer (radians), set by the shot
LOOK_SIGN = -1.0
GLANCE_LOOP = 8.0     # seconds between glances


def pose_idle(t, talk=1.0, loop=3.0):
    """standing and explaining: arms down, right hand holding a marker in front of the chest, breathing, small gestures, head turning
    between the board and the class. t in seconds; the motion repeats every `loop` seconds so the clip loops seamlessly."""
    w = 2 * math.pi / loop
    breath = math.sin(w * t) * 0.012
    gest = talk * math.sin(w * t) * 0.5 + 0.5          # 0..1, once per loop
    reset_pose()
    # arms hang at his sides; the right hand holds the marker in front of the chest (Blender world: x = his left, -y = forward, z = up)
    for _cn, _sg in (("clavicle.L", 1.0), ("clavicle.R", -1.0)):          # relaxed shoulders: a little lower, so the sleeve caps do not bunch up
        _pbc = arm_ob.pose.bones.get(_cn)
        if _pbc is not None:
            _pbc.rotation_quaternion = _Q(Vector((0, 1, 0)), _sg * 0.14)
    _aim("upperarm01.L", "lowerarm01.L", (0.09, -0.03, -1.0))
    _aim("lowerarm01.L", "wrist.L", (0.05, -0.32 - 0.05 * breath * 40, -0.95))
    _aim("upperarm01.R", "lowerarm01.R", (-0.16 - 0.04 * gest, -0.10, -1.0))
    _aim("lowerarm01.R", "wrist.R", (0.30, -0.80 + 0.10 * gest, 0.30 + 0.28 * gest))
    curl_hand("L", (-1.0, 0.0, 0.0), (0.35, 0.55))            # the hanging hand: relaxed, fingers curled in toward the thigh
    curl_hand("R", (1.0, 0.0, 0.0), (0.45, 0.70))             # the hand with the marker
    _rot("spine03", _AX, breath * 0.6)
    _rot("neck01", _AX, -breath * 0.5)
    # gaze: most of the time he looks at the viewer (LOOK = head yaw toward the camera, set per shot); now and then a glance to the side,
    # as if at classmates next to the viewer, then back. The glances are spread over a longer cycle than the arm motion.
    u = (t % GLANCE_LOOP) / GLANCE_LOOP
    def _bump(u0, u1):
        return math.sin(math.pi * min(1.0, max(0.0, (u - u0) / (u1 - u0)))) ** 2 if u0 <= u <= u1 else 0.0
    yaw = LOOK + 0.55 * _bump(0.42, 0.56) - 0.45 * _bump(0.82, 0.92)
    _rotm("neck01", (0.0, 1.0, 0.0), LOOK_SIGN * yaw * 0.4)
    _rot("head", (0.0, 1.0, 0.0), LOOK_SIGN * yaw * 0.6)
    _rotm("head", _AX, 0.03 * math.sin(2 * math.pi * t / 3.0))             # a slight nod as he talks
