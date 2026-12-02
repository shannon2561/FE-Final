"""Teacher head review renders: the same angles as the reference photos, plus a 360-degree turntable.
blender.exe -b --factory-startup --python face_review.py -- <abs out dir>"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
from mathutils import Vector
import teacher_lib as T
scene = T.scene
scene.render.engine = "CYCLES"
try:
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
except Exception: pass
scene.cycles.samples = 48; scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.5, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
def light(loc, e, sz=1.2):
    l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = sz
    o = bpy.data.objects.new("a", l); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, -0.1, 0.9)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((-1.8, -2.8, 2.6), 160); light((2.2, -2.0, 1.8), 70); light((0, -0.5, 3.6), 50); light((0.4, 2.8, 2.4), 80)
T.reset_pose()
if os.environ.get('IDLE'): T.pose_idle(0.3, talk=0.0)
for _o in bpy.data.objects:
    if _o.type == "MESH" and not _o.name.startswith(("teacher", "glasses", "Cylinder")):
        print("HIDE", _o.name); _o.hide_render = True
tgt = Vector((0, 0, 0.88))
cd = bpy.data.cameras.new("c"); cd.lens = 50; cd.sensor_width = 36
co = bpy.data.objects.new("c", cd); scene.collection.objects.link(co); scene.camera = co
def shotb(yaw, path, W=700, H=1250, dist=4.2):
    scene.render.resolution_x, scene.render.resolution_y = W, H
    a = math.radians(yaw)
    co.location = tgt + Vector((math.sin(a), -math.cos(a), 0.0)) * dist
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
import sys as _s
_tz = float(os.environ.get("TZ_", "1.05")); _d = float(os.environ.get("DIST_", "1.9"))
for _o in bpy.data.objects:
    if _o.name.startswith(("teacher_head_new", "glasses", "Cylinder", "teacher_suit")): _o.hide_render = True
tgt = Vector((0.0, 0, _tz))
pre = os.environ.get("PRE", "c_")
for name, yaw in {"front": 0, "q": 35, "side": 90}.items():
    shotb(yaw, os.path.join(out, f"{pre}{name}.png"), 900, 900, _d)
