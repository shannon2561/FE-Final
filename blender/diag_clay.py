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
    o.rotation_euler = (Vector((0, -0.1, 1.55)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((-0.9, -1.4, 2.1), 40); light((1.1, -1.0, 1.7), 18); light((0, -0.3, 2.8), 12); light((0.2, 1.4, 2.0), 20)
T.reset_pose()
tgt = Vector((0, -0.06, 1.56))
cd = bpy.data.cameras.new("c"); cd.lens = 85; cd.sensor_width = 36
co = bpy.data.objects.new("c", cd); scene.collection.objects.link(co); scene.camera = co
def shot(yaw, path, W=700, H=800, dist=0.85):
    scene.render.resolution_x, scene.render.resolution_y = W, H
    a = math.radians(yaw)
    co.location = tgt + Vector((math.sin(a), -math.cos(a), 0.0)) * dist
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
tgt = Vector((0.0, -0.03, 1.55))
ob = bpy.data.objects["teacher_head_new"]
m = bpy.data.materials.new("clay"); m.diffuse_color = (0.6,0.6,0.6,1); m.use_nodes=True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.6,0.6,0.6,1)
ob.data.materials.clear(); ob.data.materials.append(m)
for name, yaw in {"k_r": -90, "k_q": -40}.items():
    shot(yaw, os.path.join(out, f"{name}.png"), 800, 800, dist=0.5)
