"""Fit the teacher's MakeHuman head to the reference photos (the user's sheet of the teacher's face from five angles).

Idea: MediaPipe's face-landmark model finds the same 478 canonical points on the photo and on a bare render of our head.
Each landmark on our head is ray-cast to the mesh, so we know which surface point it is. The difference between where it sits
on the photo (after a similarity alignment) and where it sits on our head is a displacement; it is spread over the whole head
with Gaussian-weighted nearest control points. Result: blender/face_delta.npz, which teacher_lib.py adds to the vertices.

Run:  blender.exe -b --factory-startup --python face_fit.py -- <absolute out dir>
Needs C:\\Users\\johnn\\tools\\face_venv (mediapipe) and face_work/face_landmarker.task (Google's public face landmarker model).
"""
import sys, os, math, json, subprocess
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
FACE_VENV = r"C:\Users\johnn\tools\face_venv\Scripts\python.exe"
WORK = r"C:\Users\johnn\tools\face_work"
HERE = os.path.dirname(os.path.abspath(__file__))

import teacher_lib as T

scene = T.scene
# ---- bare head render: no hair, no glasses, soft even light ----
for o in bpy.data.objects:
    if o.name.startswith("teacher_hair") or o.name.startswith("glasses"):
        o.hide_render = True
scene.render.engine = "CYCLES"
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
except Exception as e:
    print("cpu", e)
scene.cycles.samples = 32
scene.cycles.use_denoising = True
W, H = 700, 800
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
skin = T.MATS["skin"]
skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.17, 0.12, 1)
T.reset_pose()
hp = T.to_b(T.HEAD[T.NAMES.index("head")])
tgt = Vector((hp.x, hp.y, hp.z + 0.09))
cd = bpy.data.cameras.new("c"); cd.lens = 85; cd.sensor_width = 36
co = bpy.data.objects.new("c", cd); scene.collection.objects.link(co); scene.camera = co
co.location = tgt + Vector((0, -1.25, 0))
co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
scene.render.filepath = os.path.join(OUT, "mh_front.png")
bpy.ops.render.render(write_still=True)

# ---- landmarks on our head (render) and on the photo ----
subprocess.run([FACE_VENV, os.path.join(WORK, "det_one.py"), os.path.join(OUT, "mh_front.png"), os.path.join(OUT, "mh_front.json")], cwd=WORK, check=True)
mh = np.array(json.load(open(os.path.join(OUT, "mh_front.json"))))            # px, px, px(z)
ph = json.load(open(os.path.join(WORK, "landmarks.json")))["front"]
photo = np.array(ph["lm"]) * np.array([ph["size"][0], ph["size"][1], ph["size"][0]])

# ---- 2D similarity (with rotation) photo -> our render, least squares on the face landmarks ----
FOV_PX = 85 / 36 * max(W, H)


def procrustes(A, B):
    """scale s, rotation R, translation t with s*R@A + t ~ B (2D)"""
    ca, cb = A.mean(0), B.mean(0)
    A0, B0 = A - ca, B - cb
    U, S, Vt = np.linalg.svd(A0.T @ B0)
    R = (U @ Vt).T
    if np.linalg.det(R) < 0:
        R = (U @ np.diag([1, -1]) @ Vt).T
    s = S.sum() / (A0 ** 2).sum()
    return s, R, cb - s * R @ ca


s, R, t = procrustes(photo[:, :2], mh[:, :2])
photo_xy = (s * (R @ photo[:, :2].T)).T + t
# depth: the photo's relative depth in our pixel scale; compare with the depth MediaPipe reports for our own render
dz_px = s * (photo[:, 2] - photo[:, 2].mean()) - (mh[:, 2] - mh[:, 2].mean())
print(f"similarity: scale {s:.3f}, rot {math.degrees(math.atan2(R[1,0], R[0,0])):.1f} deg")

# ---- ray cast each landmark of our render onto the head mesh ----
V = T.V
verts = np.array([T.to_b(v)[:] for v in V])
tris = T.T
head_ok = np.zeros(len(V), bool)
for i in range(len(V)):
    head_ok[i] = T.NAMES[int(T.TOP[i, 0])] in ("head", "jaw")
sel = head_ok[tris].all(axis=1)
tv = verts[tris[sel]]                                   # (n,3,3)
cam_loc = np.array(co.location[:])
M = np.array(co.matrix_world.to_3x3())
right, up, fwd = M[:, 0], M[:, 1], -M[:, 2]


def ray(px, py):
    x = (px - W / 2) / FOV_PX
    y = -(py - H / 2) / FOV_PX
    d = fwd + x * right + y * up
    return d / np.linalg.norm(d)


def intersect(o, d):
    a, b, c = tv[:, 0], tv[:, 1], tv[:, 2]
    e1, e2 = b - a, c - a
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-12
    f = np.where(ok, 1 / np.where(ok, det, 1), 0)
    sv = o - a
    u = f * (sv * h).sum(1)
    q = np.cross(sv, e1)
    v = f * (q * d).sum(1)
    tt = f * (e2 * q).sum(1)
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0)
    if not hit.any():
        return None
    k = np.where(hit, tt, 1e9).argmin()
    return o + d * tt[k]


ctrl_src, ctrl_dst = [], []
for i in range(len(mh)):
    X = intersect(cam_loc, ray(mh[i, 0], mh[i, 1]))
    if X is None:
        continue
    depth = float(np.dot(X - cam_loc, fwd))
    mpp = depth / FOV_PX                                  # metres per pixel at this depth
    dx, dy = photo_xy[i] - mh[i, :2]
    disp = right * dx * mpp - up * dy * mpp - fwd * dz_px[i] * mpp * 0.6     # toward the camera when the photo is more protruding
    ctrl_src.append(X)
    ctrl_dst.append(disp)
ctrl_src, ctrl_dst = np.array(ctrl_src), np.array(ctrl_dst)
print("control points:", len(ctrl_src), " mean |disp| mm:", float(np.linalg.norm(ctrl_dst, axis=1).mean() * 1000))

# anchors: the back of the head and the neck stay where they are
hv_idx = np.where(head_ok)[0]
back = verts[hv_idx][:, 1] > tgt.y + 0.02                 # Blender +y is behind the head
low = verts[hv_idx][:, 2] < tgt.z - 0.16
anc = verts[hv_idx][back | low]
anc = anc[:: max(1, len(anc) // 150)]
ctrl_src = np.vstack([ctrl_src, anc])
ctrl_dst = np.vstack([ctrl_dst, np.zeros((len(anc), 3))])

# ---- spread over all vertices (Gaussian-weighted nearest control points) ----
SIGMA = 0.022
delta = np.zeros_like(verts)
pts = verts[hv_idx]
d2 = ((pts[:, None, :] - ctrl_src[None, :, :]) ** 2).sum(2)
wgt = np.exp(-d2 / (2 * SIGMA ** 2)) + 1e-9
dd = (wgt[:, :, None] * ctrl_dst[None, :, :]).sum(1) / wgt.sum(1)[:, None]
# fade out toward the neck so the head blends into the body
fade = np.clip((pts[:, 2] - (tgt.z - 0.17)) / 0.05, 0, 1)
delta[hv_idx] = dd * fade[:, None]
print("max vertex move mm:", float(np.linalg.norm(delta, axis=1).max() * 1000))
# store in MakeHuman axes/units (x, y up, z forward), the same space as V:  to_b(p) = (p0*S, -p2*S, (p1-F)*S)
dm = np.stack([delta[:, 0], delta[:, 2], -delta[:, 1]], axis=1) / T.SCALE
np.savez(os.path.join(HERE, "face_delta.npz"), delta=dm)
print("wrote face_delta.npz")
