"""Tune the classroom materials so the render matches the palette measured from the video.
Run inside Blender (background):  blender.exe -b --factory-startup --python calibrate.py
Samples one patch per surface (projected through the student camera), compares it with palette.json, rescales the
material's base colour and repeats. Writes calibration.json (linear colours), which set_classroom.py picks up.
"""
import sys, os, json, time, bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import set_classroom as room
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = room.scene
r = scene.render
r.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"; prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"; scene.cycles.denoiser = "OPTIX"; scene.cycles.use_denoising = True
except Exception as e:
    print("cpu", e)
scene.cycles.samples = 24
scene.view_settings.view_transform = "Standard"; scene.view_settings.look = "None"
W, H = 480, 270
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
r.image_settings.file_format = "PNG"

cam = room.make_camera("door")
scene.camera = cam
R1 = room.R0 + room.PITCH
ax = room.wx
# material -> (palette key, a point on that surface in authored coordinates)
TARGETS = {
    "desk_top": ("desk_top", (0.0, room.CY + room.R0 + 0.26, room.DESK_H + 0.04)),
    "wall": ("wall_side", (room.HALF_W - 0.03, 1.0, 2.6)),
    "back_wall": ("wall_back", (room.HALF_W - 0.03, 7.6, 1.9)),
    "ceiling": ("ceiling", (1.5, 3.0, room.CEIL)),
    "chair": ("chair_back", None),   # filled below: back of a chair one row ahead
}
# a chair back in row 1, near the middle
for ob in bpy.data.objects:
    if ob.name.startswith("chair_0_1_"):
        loc = ob.location.copy()
        TARGETS["chair"] = ("chair_back", (ax(loc.x), loc.y + 0.24, loc.z + 0.95))
        break
SCALE_TOGETHER = {"desk_top": ["desk_front"]}   # the desk front panels follow the top


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hex255(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])


def render_and_read():
    path = os.path.join(room.HERE, "out", "_cal.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False); img.reload()
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., :3]   # already display-referred (Standard): sRGB-encoded
    bpy.data.images.remove(img)
    return px[::-1]   # top row first


def sample(px, world_pt):
    co = world_to_camera_view(scene, cam, Vector((ax(world_pt[0]), world_pt[1], world_pt[2])))
    x, y = int(co.x * W), int((1 - co.y) * H)
    if not (3 <= x < W - 3 and 3 <= y < H - 3) or co.z <= 0:
        return None
    return np.median(px[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3), axis=0)


def to_lin_img(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


for it in range(7):
    px = render_and_read()
    worst = 0
    for mname, (pkey, pt) in TARGETS.items():
        s = sample(px, pt)
        if s is None:
            print(f"  {mname}: sample point off-screen"); continue
        target = lin(hex255(room.pal(pkey)))
        got = to_lin_img(s)
        ratio = np.clip(target / np.maximum(got, 1e-4), 0.5, 2.0) ** 0.85
        m = bpy.data.materials[mname]
        b = m.node_tree.nodes["Principled BSDF"]
        old = np.array(b.inputs["Base Color"].default_value[:3])
        new = np.clip(old * ratio, 0.012, 0.92)
        b.inputs["Base Color"].default_value = (*new, 1)
        for extra in SCALE_TOGETHER.get(mname, []):
            be = bpy.data.materials[extra].node_tree.nodes["Principled BSDF"]
            be.inputs["Base Color"].default_value = (*np.clip(np.array(be.inputs["Base Color"].default_value[:3]) * ratio, 0.012, 0.92), 1)
        err = np.abs(got - target).max() / max(target.max(), 0.15)
        worst = max(worst, err)
        print(f"  iter {it} {mname:10s} got {np.round(got*255**0,3)} target {np.round(target,3)} rel.err {err:.2f}")
    print(f"iter {it}: worst relative error {worst:.2f}")
    if worst < 0.06:
        break

out = {}
for name in ("desk_top", "desk_front", "wall", "back_wall", "ceiling", "chair"):
    m = bpy.data.materials[name]
    out[name] = list(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
json.dump(out, open(room.CAL_FILE, "w"), indent=1)
print("saved", room.CAL_FILE)
