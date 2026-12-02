"""Gather everything needed to build the skinned teacher in Blender, from the MakeHuman (CC0) data the character system reads.
Run with the shorts-editor venv:  ../../shorts-editor/.venv/Scripts/python prep_teacher.py
Writes teacher_data.npz and teacher_anim.json next to this file.
No third-party code is executed; the MakeHuman and CMU files are only read as data.
"""
import sys, json, math
from pathlib import Path
from types import SimpleNamespace
import os
import numpy as np

SE = Path("C:/Users/johnn/shorts-editor")
sys.path.insert(0, str(SE / "scripts"))
from human3d import load_mesh, morph, Rig, tris_of, TARGETS, load_garment, garment_on  # noqa: E402
import mocap  # noqa: E402

HERE = Path(__file__).resolve().parent
mesh, groups = load_mesh()
# a slim, older East-Asian man; the teacher in the photo is lean with a long face
want = {"asian-male-old": 0.8, "asian-male-young": 0.2,
        "universal-male-old-averagemuscle-minweight": 0.6, "universal-male-old-averagemuscle-averageweight": 0.3,
        "universal-male-young-averagemuscle-minweight": 0.2}
# proportions measured from his photos (授課照.jpg, 儀態影片.mp4; see measure_recipe.py): torso a little longer, shoulders and hips a little narrower.
# These are MakeHuman's own modifiers, so the suit (a MakeHuman clothing proxy) refits to the body exactly as designed.
# a little less thin than before (the first version looked too slight): more of the average-weight body, barely narrowed shoulders and hips
want["universal-male-old-averagemuscle-minweight"] = 0.2      # a little sturdier in the torso and limbs than the lean first version, nothing more
want["universal-male-old-averagemuscle-averageweight"] = 0.65
want.update({"torso-scale-vert-incr": 0.45, "neck-scale-vert-incr": 0.6, "neck-scale-horiz-incr": 0.35})        # a longer, sturdier neck (it looked too short and thin)
recipe = {k: v for k, v in want.items() if k in TARGETS}
print("recipe used:", recipe, "| missing:", [k for k in want if k not in TARGETS])
base = morph(mesh, recipe)
rig = Rig(groups)

tris = tris_of(groups["body"])
used = np.unique(tris)
remap = -np.ones(len(base), int)
remap[used] = np.arange(len(used))
V = base[used]
T = remap[tris]
print("body verts", len(V), "tris", len(T), "height (units)", V[:, 1].max() - V[:, 1].min())

# ---- bones ----
names = list(rig.order)
idx = {n: i for i, n in enumerate(names)}
parent = [idx[rig.bones[n]["parent"]] if rig.bones[n].get("parent") in idx else -1 for n in names]
def joint_of(n):
    """rig.joint, plus the single-vertex joints it does not know about"""
    info = rig.bones[n]["head"]
    if "vertex_index" in info:
        return base[info["vertex_index"]]
    return rig.joint(base, n)


head = np.array([joint_of(n) for n in names])
print("bones:", len(names))
for n in ("root", "spine05", "spine03", "clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "upperleg01.L", "lowerleg01.L", "foot.L", "head"):
    if n in idx:
        print(f"  {n:14s} head {np.round(head[idx[n]], 2)} parent {names[parent[idx[n]]] if parent[idx[n]] >= 0 else None}")

# ---- skin weights: top 4 bones per vertex ----
W = np.zeros((len(base), len(names)))
for b, (ids, wts) in rig.weights.items():
    if b in idx:
        W[ids, idx[b]] += wts
Wfull = W.copy()          # 衣服的權重要用整個底模（衣服頂點掛在底模頂點上）
W = W[used]
top = np.argsort(-W, axis=1)[:, :4]
tw = np.take_along_axis(W, top, axis=1)
tw = tw / np.maximum(tw.sum(axis=1, keepdims=True), 1e-9)
unweighted = int((W.sum(axis=1) < 1e-6).sum())
print("vertices without weights:", unweighted)
dom = np.array(names)[top[:, 0]]

# ---- region of each vertex: 0 skin, 1 jacket, 2 trousers, 3 shoes, 4 hair, 5 cap ----
y_top = V[:, 1].max()
waist = y_top - 6.75
eye_y = np.mean([base[sorted({i for f in groups[f"helper-{k}-eye"] for i in f})].mean(axis=0)[1] for k in "lr"])
zc = head[idx["head"]][2]


def chain_of(b):
    out = []
    while b:
        out.append(b)
        b = rig.bones[b].get("parent")
    return out


def region_of_bone(b):
    ch = chain_of(b)
    first = b
    if any(n.startswith(("head", "neck", "jaw", "eye", "tongue", "levator", "oculi", "orbicularis", "temporalis", "risorius", "zygomaticus")) for n in ch[:6])             and not any(n.startswith(("clavicle", "shoulder", "upperarm")) for n in ch[:3]):
        return 0
    if first.startswith(("wrist", "finger", "metacarpal")) or any(n.startswith(("wrist", "finger", "metacarpal")) for n in ch[:3]):
        return 0
    if first.startswith(("foot", "toe")) or any(n.startswith(("foot", "toe")) for n in ch[:3]):
        return 3
    if any(n.startswith(("upperleg", "lowerleg", "pelvis")) for n in ch):
        return 2
    if any(n.startswith(("clavicle", "shoulder", "upperarm", "lowerarm", "spine", "breast", "scapula", "serratus")) for n in ch) or b == "root":
        return 1
    return 0


bone_region = {n: region_of_bone(n) for n in names}
region = np.array([bone_region[b] for b in dom])
# the head: cap on the crown, grey hair behind and above the ears
is_head = np.array([any(n.startswith(("head", "jaw", "eye")) for n in chain_of(b)[:3]) for b in dom])
for i in np.where(is_head)[0]:
    y, z = V[i, 1], V[i, 2]
    if y > eye_y + 0.7:
        region[i] = 5
    elif y > eye_y - 0.2 and z < zc - 0.25:
        region[i] = 4
# trousers below the jacket hem: the jacket stops at the hips
region[(region == 1) & (V[:, 1] < waist - 0.6)] = 2
# hands stay skin even where an arm weight bleeds into them
face_region = np.array([np.bincount(region[t], minlength=6).argmax() for t in T])
print("faces per region (skin, jacket, trousers, shoes, hair, cap):", np.bincount(face_region, minlength=6))

np.savez_compressed(HERE / "teacher_data.npz", verts=V, tris=T, parent=np.array(parent), head=head,
                    top=top.astype(int), tw=tw, face_region=face_region, eye_y=eye_y, y_top=y_top)
json.dump({"names": names}, open(HERE / "teacher_bones.json", "w"))

# ---- walk cycle from CMU 07_01 ----
lib = json.load(open(SE / "references" / "cmu_mocap" / "library.json", encoding="utf-8"))["walk"]
skel = mocap.Skeleton(SE / "references" / "cmu_mocap" / lib["asf"])
frames = mocap.load_motion(SE / "references" / "cmu_mocap" / lib["amc"])
a, b = int(lib["start"] * len(frames)), int(lib["end"] * len(frames))
actor = SimpleNamespace(rig=rig, base=base)
rt = mocap.Retarget(skel, actor)
N = 24
sel = np.linspace(a, b, N, endpoint=False).astype(int)
walk = []
for k in sel:
    rot = rt.frame(frames[k], legs=True)
    walk.append({bn: [float(v) for v in ax] + [float(deg)] for bn, (ax, deg) in rot.items()})
json.dump({"duration": (b - a) / 120.0, "source_frames": [a, b], "walk": walk}, open(HERE / "teacher_anim.json", "w"))
print(f"walk: {len(sel)} frames from {a}..{b} of {len(frames)} (CMU 07_01), bones animated: {len({k for f in walk for k in f})}")


# ---- 衣服：照角色系統的做法，用 MakeHuman 的 CC0 衣服模型（每個頂點掛在三個底模頂點上，所以跟著身體形狀和動作走）----
# 西裝（含襯衫）、短髮、皮鞋。權重 = 掛點權重的加權平均。
eye_z = np.mean([base[sorted({i for f in groups[f"helper-{k}-eye"] for i in f})].mean(axis=0)[2] for k in "lr"])


def garment_data(pack, item, fringe_up=0.0):
    g = load_garment(pack, item)
    if fringe_up:   # 照 characters.asset_hair：整束瀏海往上抬，露出眉眼（壓縮會變直線，所以用位移）
        rest = garment_on(g, base)
        ahead = np.clip((rest[:, 2] - (eye_z - 0.75)) / 0.35, 0, 1)
        g["off"][:, 1] += fringe_up * ahead * np.clip((eye_y + 1.3 - rest[:, 1]) / 0.7, 0, 1)
    pos = garment_on(g, base)
    Wg = (Wfull[g["idx"]] * g["wts"][..., None]).sum(axis=1)       # (garment verts, bones)
    top4 = np.argsort(-Wg, axis=1)[:, :4]
    tw4 = np.take_along_axis(Wg, top4, axis=1)
    tw4 = tw4 / np.maximum(tw4.sum(axis=1, keepdims=True), 1e-9)
    return g, pos, top4.astype(int), tw4

out = {}
for key, (pack, item) in {"suit": ("suits01", "toigo_male_suit_tie_and_jacket"),
                          "hair": ("hair01", "culturalibre_hair_05"),
                          "shoes": ("shoes01", "toigo_ankle_boots_male")}.items():
    g, pos, t4, w4 = garment_data(pack, item, fringe_up=0.7 if key == "hair" else 0.0)
    out[f"{key}_verts"], out[f"{key}_tris"], out[f"{key}_top"], out[f"{key}_tw"] = pos, g["tris"], t4, w4
    out[f"{key}_tri_uv"] = g["tri_uv"]
    out[f"{key}_delete"] = g["delete"]
    print(key, item, "verts", len(pos), "tris", len(g["tris"]), "hides body verts", len(g["delete"]))
# the suit's own polygons and texture coordinates (per face corner), so it can wear its original cloth texture in Blender
import zipfile
_z = zipfile.ZipFile(SE / "references" / "mh_assets" / "zips" / "suits01.zip")
_lines = _z.read("clothes/toigo_male_suit_tie_and_jacket/jacket_tie_pants.obj").decode("utf8", "ignore").splitlines()
_vt = np.array([[float(c) for c in l.split()[1:3]] for l in _lines if l.startswith("vt ")])
_plen, _pv, _pvt = [], [], []
for l in _lines:
    if l.startswith("f "):
        cs = [c.split("/") for c in l.split()[1:]]
        _plen.append(len(cs)); _pv += [int(c[0]) - 1 for c in cs]; _pvt += [int(c[1]) - 1 for c in cs]
out["suit_poly_len"], out["suit_poly_v"], out["suit_poly_vt"], out["suit_vt"] = np.array(_plen), np.array(_pv), np.array(_pvt), _vt

# ---- the jacket: shorter, a trimmer waist, squarer shoulders (his jacket looked too long and baggy) ----
import scipy.sparse as _sp
from scipy.sparse.csgraph import connected_components as _cc
_plen_a, _pv_a, _pvt_a = np.array(_plen), np.array(_pv), np.array(_pvt)
_rows, _cols, _k0 = [], [], 0
for _L in _plen_a:
    _ids = _pvt_a[_k0:_k0 + _L]; _k0 += _L
    _rows += list(_ids); _cols += list(np.roll(_ids, -1))
_nc, _lab = _cc(_sp.coo_matrix((np.ones(len(_rows)), (_rows, _cols)), shape=(len(_vt), len(_vt))), directed=False)
_SC = 1.70 / (V[:, 1].max() - V[:, 1].min()); _FOOT = V[:, 1].min()
_sv = out["suit_verts"].copy()
_hh = (_sv[:, 1] - _FOOT) * _SC
_poly_isl = np.array([_lab[_pvt_a[k]] for k in np.concatenate(([0], np.cumsum(_plen_a)[:-1]))])
_body = np.zeros(len(_sv), bool); _k0 = 0
for _i, _L in enumerate(_plen_a):
    _vs = _pv_a[_k0:_k0 + _L]; _k0 += _L
    _isl = _poly_isl[_i]
    _m = _poly_isl == _isl
    # body panels of the jacket: texture islands on the left of the atlas (u < 0.31) that reach down to the hips
    _uv = _vt[_pvt_a[_k0 - _L:_k0]]
    if _uv[:, 0].max() < 0.31:
        _body[_vs] = True
print("jacket body panel vertices:", int(_body.sum()))
_body0 = np.zeros(len(_sv), bool); _k1 = 0
for _L in _plen_a:
    _vs = _pv_a[_k1:_k1 + _L]; _uv = _vt[_pvt_a[_k1:_k1 + _L]]; _k1 += _L
    if _uv[:, 0].max() < 0.75 and not (_uv[:, 0].min() > 0.55 and _uv[:, 1].max() < 0.55):
        _body0[_vs] = True
_hem = _hh[_body].min()
_href = _hem + 0.30
_shift = float(os.environ.get("JACKET_SHORTEN", "0.075"))
_kk = (0.30 - _shift) / 0.30
_low = _body & (_hh < _href)
_hn = _href - (_href - _hh) * _kk
_sv[_low, 1] = _FOOT + _hn[_low] / _SC
# a trimmer waist: pull the jacket in a little at waist height (the chest and the hem keep their ease)
_wc = np.clip(1 - np.abs(_hh - 1.00) / 0.16, 0, 1); _wc = _wc * _wc * (3 - 2 * _wc)
_cxz = np.array([0.0, 0.0])
_ctr = np.array([np.median(V[:, 0]), np.median(V[:, 2])])
_wf = 1 - float(os.environ.get("WAIST_IN", "0.0")) * _wc
_sv[_body, 0] = _ctr[0] + (_sv[_body, 0] - _ctr[0]) * _wf[_body]
_sv[_body, 2] = _ctr[1] + (_sv[_body, 2] - _ctr[1]) * _wf[_body]
# squarer shoulders: lift and widen the outer shoulder line a little (a padded shoulder)
_ax = np.abs(_sv[:, 0]) * _SC
_sq = np.clip((_ax - 0.13) / 0.07, 0, 1); _sq = _sq * _sq * (3 - 2 * _sq)
_sq *= np.clip((_hh - 1.24) / 0.08, 0, 1) * np.clip((1.46 - _hh) / 0.06, 0, 1)
_sv[:, 1] += float(os.environ.get("SHOULDER_UP", "0.0")) * _sq / _SC
_sv[:, 0] += np.sign(_sv[:, 0]) * 0.0 * _sq / _SC          # a padded shoulder: the tip also stands a little further out
# ---- padded shoulder: the shoulder line runs flat from the neck to the shoulder point, then drops off sharply (a shelf, not a slope) ----
_tr = np.array(out["suit_tris"])
_fn = np.cross(_sv[_tr[:, 1]] - _sv[_tr[:, 0]], _sv[_tr[:, 2]] - _sv[_tr[:, 0]])
_vn = np.zeros_like(_sv)
for _c in range(3):
    np.add.at(_vn, _tr[:, _c], _fn)
_vn /= np.maximum(np.linalg.norm(_vn, axis=1, keepdims=True), 1e-9)
_hh2 = (_sv[:, 1] - _FOOT) * _SC; _ax2 = np.abs(_sv[:, 0]) * _SC
_reg = (_hh2 > 1.30) & _body0
_tip = float(os.environ.get("SH_TIP", "0.200"))
print("shoulder: widest x of the jacket above 1.30 m = %.3f" % _ax2[_reg].max())
_st = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
_wx = np.where(_ax2 < _tip, _st((_ax2 - 0.07) / (_tip - 0.07)), 1 - _st((_ax2 - _tip) / 0.04))
_up = np.clip(_vn[:, 1], 0, 1) ** 1.2
_pad = float(os.environ.get("SH_PAD", "0.03"))
_sv[:, 1] += _pad * _wx * _up * _reg / _SC
out["suit_verts"] = _sv.astype(out["suit_verts"].dtype)
print("jacket hem raised by %.3f m, waist in %.0f%%" % (_shift, 100 * float(os.environ.get("WAIST_IN", "0.0"))))
print("suit polygons", len(_plen), "uv coords", len(_vt))
out["used"] = used
np.savez_compressed(HERE / "teacher_clothes.npz", **out)
print("wrote teacher_clothes.npz")
