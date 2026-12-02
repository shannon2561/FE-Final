"""Render the teacher's head from the same angles as the reference sheet (front, 3/4, profile) for comparison.
blender.exe -b --factory-startup --python face_preview.py -- <out_prefix> [--spp 32]"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index("--") + 1:]
prefix = args[0]
spp = int(args[args.index("--spp") + 1]) if "--spp" in args else 32
import numpy as np
from mathutils import Vector
import teacher_lib as T
scene = T.scene
scene.render.engine = "CYCLES"
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
except Exception as e: print("cpu", e)
scene.cycles.samples = spp
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 700, 800
scene.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.45, 0.45, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
def light(name, loc, energy, size=1.5):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size
    o = bpy.data.objects.new(name, l); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.65)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light("key", (-1.2, -1.6, 2.3), 220); light("fill", (1.5, -1.2, 1.8), 90); light("top", (0, -0.5, 3.2), 60)
T.reset_pose()
hp = T.to_b(T.HEAD[T.NAMES.index("head")])
tgt = Vector((hp.x, hp.y, hp.z + 0.09))
cd = bpy.data.cameras.new("c"); cd.lens = 85; cd.sensor_width = 36
co = bpy.data.objects.new("c", cd); scene.collection.objects.link(co); scene.camera = co
views = {"front": 0, "q_left": 40, "q_right": -40, "left": 90, "right": -90}      # yaw of the camera around the head, degrees
dist = 1.25
for name, yaw in views.items():
    a = math.radians(yaw)
    # the teacher faces -y in Blender (MakeHuman forward is -y after to_b); camera sits in front of him
    co.location = tgt + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0.0))
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    scene.render.filepath = f"{prefix}_{name}.png"
    bpy.ops.render.render(write_still=True)
