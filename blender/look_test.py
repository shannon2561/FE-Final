"""One still for judging the look: blender -b --factory-startup --python look_test.py -- <out.png> [seat|board] [spp] [width] [nolook]"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]; view = args[1] if len(args) > 1 else "seat"; spp = int(args[2]) if len(args) > 2 else 64; W = int(args[3]) if len(args) > 3 else 1440
nolook = "nolook" in args
import set_classroom as room
import teacher_lib as T
from mathutils import Vector
import look_dev
scene = room.scene
wx = room.wx
kids = [o for o in bpy.data.objects if o.parent == T.arm_ob]
STAND = room.STAND if view == "seat" else room.STAND_LESSON
T.arm_ob.location = (wx(STAND[0]), STAND[1], 0.0)
T.arm_ob.rotation_euler = (0, 0, math.pi)
T.LOOK = 0.0
T.pose_idle(0.6, talk=1.0, loop=2.0)
c = room.CAMS[view]
cd = bpy.data.cameras.new("cam"); cd.sensor_width = 36; cd.lens = c["mm"]
cam = bpy.data.objects.new("cam", cd); scene.collection.objects.link(cam)
cam.location = Vector((wx(c["loc"][0]), c["loc"][1], c["loc"][2]))
cam.rotation_euler = (Vector((wx(c["target"][0]), c["target"][1], c["target"][2])) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
if not nolook:
    look_dev.apply(room, [T.arm_ob] + kids, STAND)
    look_dev.focus_on(cam, (wx(STAND[0]), STAND[1], 1.6))
r = scene.render
r.engine = "CYCLES"
try:
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"; scene.cycles.denoiser = "OPTIX"; scene.cycles.use_denoising = True
except Exception as e:
    print("gpu", e)
scene.cycles.samples = spp
scene.cycles.max_bounces = 8
if nolook:
    scene.view_settings.view_transform = "Standard"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, W * 9 // 16, 100
r.image_settings.file_format = "PNG"
r.filepath = out
bpy.ops.render.render(write_still=True)
print("DONE", out)
