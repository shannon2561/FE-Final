"""Render still key frames of the classroom. Run inside Blender (background):

    blender.exe -b --factory-startup --python render_keyframes.py -- <cam: door|seat|both> <out_dir> [width] [samples]

Uses the same render settings as render_shot.py (Cycles, OptiX), but plain "Standard" colour so the result can be
compared against the palette measured from the video.
"""
import sys, os, time, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index("--") + 1:]
which = args[0] if args else "both"
out = os.path.abspath(args[1]) if len(args) > 1 else "C:/Users/johnn/fe-exercises/blender/out"
W = int(args[2]) if len(args) > 2 else 1280
SAMPLES = int(args[3]) if len(args) > 3 else 48
os.makedirs(out, exist_ok=True)

import set_classroom as room

scene = room.scene
r = scene.render
r.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_denoising = True
except Exception as e:
    print("GPU setup failed, using CPU:", e)
scene.cycles.samples = SAMPLES
scene.cycles.max_bounces = 6
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, W * 9 // 16, 100
r.image_settings.file_format = "PNG"

for key in (["door", "seat"] if which == "both" else [which]):
    cam = room.make_camera(key)
    scene.camera = cam
    r.filepath = os.path.join(out, f"classroom_{key}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"{key}: {time.time() - t:.1f}s -> {r.filepath}")
