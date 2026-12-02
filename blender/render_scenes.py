"""Pre-render the classroom plates and the teacher's motion with Cycles, for the web page to play.
Run inside Blender:  blender.exe -b --factory-startup --python render_scenes.py -- <clip> [<clip> ...] [--w 960] [--spp 40]
Clips: door_still, walkin, idle_seat, idle_board, push_board, pan_screen, screen_still, info
Frames go to blender/out/frames/<clip>/NNNN.png (existing frames are skipped, so a run can be resumed); encode.py turns them into mp4.
`info` writes web/assets/scene/scene.json: where the boards and the roller screen are in each view (as fractions of the frame).
"""
import sys, os, time, math, json, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index("--") + 1:]
W = int(args[args.index("--w") + 1]) if "--w" in args else 960
SPP = int(args[args.index("--spp") + 1]) if "--spp" in args else 40
clips = [a for a in args if not a.startswith("--") and not a.isdigit()]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FRAMES = os.path.join(HERE, "out", "frames")

import set_classroom as room
import teacher_lib as T
import look_dev
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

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
scene.cycles.samples = SPP
scene.cycles.max_bounces = 8
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, W * 9 // 16, 100
r.image_settings.file_format = "PNG"
r.fps = 24
r.use_persistent_data = True      # keep the scene between frames: only the camera and the teacher change

wx = room.wx
FPS = 24
kids = [o for o in bpy.data.objects if o.parent == T.arm_ob]
if clips != ["info"]:
    look_dev.apply(room, [T.arm_ob] + kids, room.STAND)      # cinematic materials, haze, bevels, teacher key and rim lights, AgX tone


def look_at_camera(cam_loc, teacher_auth):
    """head yaw that turns the face from the way his body points (toward the class, +y) to the camera"""
    tx, ty = wx(teacher_auth[0]), teacher_auth[1]
    T.LOOK = max(-0.9, min(0.9, math.atan2(cam_loc[0] - tx, cam_loc[1] - ty)))
    T.LOOK_SIGN = float(os.environ.get("LOOK_SIGN", "-1"))
    print("LOOK", T.LOOK)


def show_teacher(on):
    for o in [T.arm_ob] + kids:
        o.hide_render = not on


def place(x_auth, y, yaw):
    T.arm_ob.location = (wx(x_auth), y, 0.0)
    T.arm_ob.rotation_euler = (0, 0, yaw)


cam_ob = None


def set_cam(loc, target, mm):
    global cam_ob
    if cam_ob is None:
        cd = bpy.data.cameras.new("rig")
        cd.sensor_width = 36
        cam_ob = room.link(bpy.data.objects.new("rig", cd))
    cam_ob.data.lens = mm
    l = Vector((wx(loc[0]), loc[1], loc[2]))
    t = Vector((wx(target[0]), target[1], target[2]))
    cam_ob.location = l
    cam_ob.rotation_euler = (t - l).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_ob
    look_dev.focus_on(cam_ob, (T.arm_ob.location.x, T.arm_ob.location.y, 1.5), fstop=2.0)       # depth of field on the teacher
    bpy.context.view_layer.update()


def use(key):
    c = room.CAMS[key]
    set_cam(c["loc"], c["target"], c["mm"])


def lerp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def ease(u):
    return u * u * (3 - 2 * u)


def render_frames(name, n, setup):
    d = os.path.join(FRAMES, name)
    os.makedirs(d, exist_ok=True)
    t0 = time.time()
    for i in range(n):
        path = os.path.join(d, f"{i:04d}.png")
        if os.path.exists(path):
            continue
        setup(i, n)
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        if i % 10 == 0:
            print(f"{name} {i}/{n}  {time.time() - t0:.0f}s", flush=True)
    print(f"{name}: {n} frames done, {time.time() - t0:.0f}s", flush=True)


STAND = room.STAND
STAND_L = room.STAND_LESSON
W_LESSON = 1440          # the lesson clips are rendered larger: the teacher's face and the board text are looked at closely
FACE_CLASS = math.pi            # facing the students (+y in world)

for clip in clips:
    if clip == "door_still":
        show_teacher(False)
        use("door")
        render_frames("door_still", 1, lambda i, n: None)
    elif clip == "screen_still":
        show_teacher(True)
        place(STAND[0], STAND[1], FACE_CLASS)
        T.pose_idle(0)
        use("screen")
        render_frames("screen_still", 1, lambda i, n: None)
    elif clip == "walkin":
        # from the door along the front wall to where he teaches, turn to face the class, settle
        show_teacher(True)
        use("seat")
        start = (-room.HALF_W + 0.55, room.DOOR_Y)
        speed = 1.7
        dist = math.hypot(STAND[0] - start[0], STAND[1] - start[1])
        t_walk = dist / speed
        t_turn, t_hold = 0.8, 1.0
        look_at_camera(room.CAMS["seat"]["loc"], STAND)
        total = t_walk + t_turn + t_hold
        n = int(total * FPS)
        dx, dy = STAND[0] - start[0], STAND[1] - start[1]
        heading = math.atan2(-dx * -1, -dy) if False else None
        # world forward of the rig is -y; authored +x is world -x, so walking toward authored +x means yaw = -pi/2 (plus the small y drift)
        yaw_walk = -math.pi / 2 + math.atan2(dy, dx) * -1 * -1 * 0.0

        def setup(i, n):
            t = i / FPS
            if t < t_walk:
                u = t / t_walk
                x, y = start[0] + dx * u, start[1] + dy * u
                place(x, y, -math.pi / 2)
                T.pose_walk(t)
            elif t < t_walk + t_turn:
                u = ease((t - t_walk) / t_turn)
                place(STAND[0], STAND[1], -math.pi / 2 + (FACE_CLASS - (-math.pi / 2)) * u)
                T.pose_idle(0)
            else:
                place(STAND[0], STAND[1], FACE_CLASS)
                T.pose_idle(0)
        render_frames("walkin", n, setup)
    elif clip in ("idle_seat", "idle_board"):
        show_teacher(True)
        use("seat" if clip == "idle_seat" else "board")
        pos = STAND if clip == "idle_seat" else STAND_L
        place(pos[0], pos[1], FACE_CLASS)
        r.resolution_x, r.resolution_y = (W_LESSON, W_LESSON * 9 // 16) if clip == "idle_board" else (W, W * 9 // 16)
        loop = 2.0
        look_at_camera(room.CAMS["seat" if clip == "idle_seat" else "board"]["loc"], pos)
        n = int(T.GLANCE_LOOP * FPS)          # one full glance cycle, so the clip still loops
        render_frames(clip, n, lambda i, n: T.pose_idle(i / FPS, talk=1.0, loop=loop))
    elif clip == "push_board":
        # the camera moves in from the seat to the board. He starts where he stood during the menu; the zoom crops him out of the frame,
        # then he walks in from the right edge to where he teaches, turns to face the class and settles.
        show_teacher(True)
        r.resolution_x, r.resolution_y = W_LESSON, W_LESSON * 9 // 16
        a, b = room.CAMS["seat"], room.CAMS["board"]
        N = 84
        look_at_camera(room.CAMS["board"]["loc"], STAND_L)
        X0 = 4.0                      # authored x of the start of the walk: outside the frame in the board view
        state_ = {"gone": None}

        def off_right(x_auth, y):
            p0 = world_to_camera_view(scene, cam_ob, Vector((wx(x_auth - 0.45), y, 1.0)))     # his left-most edge on screen (authored +x is screen right)
            return p0.x > 1.02

        def setup(i, n):
            u = ease(i / (n - 1))
            set_cam(lerp(a["loc"], b["loc"], u), lerp(a["target"], b["target"], u), a["mm"] + (b["mm"] - a["mm"]) * u)
            if state_["gone"] is None:
                if off_right(STAND[0], STAND[1]):
                    state_["gone"] = i
                else:
                    place(STAND[0], STAND[1], FACE_CLASS)
                    T.pose_idle(i / FPS, talk=1.0, loop=2.0)
                    return
            g = state_["gone"]
            t_end = n * 0.84
            if i < t_end:
                w_ = (i - g) / max(1.0, t_end - g)
                x = X0 + (STAND_L[0] - X0) * w_
                place(x, STAND_L[1], math.pi / 2)
                T.pose_walk(i / FPS)
            else:
                t_ = (i - t_end) / (n - t_end)
                place(STAND_L[0], STAND_L[1], math.pi / 2 + (FACE_CLASS - math.pi / 2) * ease(min(1.0, t_ * 1.6)))
                T.pose_idle(0)
        render_frames("push_board", N, setup)
    elif clip == "pull_seat":
        # leaving the lesson: the camera pulls back from the board to the seat while he walks off to the right and then back in to where he
        # stands during the menu, and turns to face the class (a real walk, not the push played backwards)
        show_teacher(True)
        r.resolution_x, r.resolution_y = W_LESSON, W_LESSON * 9 // 16
        a, b = room.CAMS["board"], room.CAMS["seat"]
        N = 84
        look_at_camera(room.CAMS["seat"]["loc"], STAND)
        X0 = 4.0
        W_ = math.atan2(0, 1)          # unused

        def setup(i, n):
            u = ease(i / (n - 1))
            set_cam(lerp(a["loc"], b["loc"], u), lerp(a["target"], b["target"], u), a["mm"] + (b["mm"] - a["mm"]) * u)
            f = i / n
            if f < 0.10:                                   # turn from the class toward the right
                place(STAND_L[0], STAND_L[1], math.pi + (math.pi / 2) * ease(f / 0.10))
                T.pose_idle(i / FPS, talk=1.0, loop=2.0)
            elif f < 0.38:                                 # walk out of the frame on the right
                w_ = (f - 0.10) / 0.28
                place(STAND_L[0] + (X0 - STAND_L[0]) * w_, STAND_L[1], 3 * math.pi / 2)
                T.pose_walk(i / FPS)
            elif f < 0.44:                                 # out of sight
                place(X0, STAND[1], math.pi / 2)
                T.pose_walk(i / FPS)
            elif f < 0.86:                                 # back in from the right to the menu spot
                w_ = (f - 0.44) / 0.42
                place(X0 + (STAND[0] - X0) * w_, STAND[1], math.pi / 2)
                T.pose_walk(i / FPS)
            else:                                          # turn to the class and settle
                t_ = (f - 0.86) / 0.14
                place(STAND[0], STAND[1], math.pi / 2 + (FACE_CLASS - math.pi / 2) * ease(min(1.0, t_ * 1.5)))
                T.pose_idle(0)
        render_frames("pull_seat", N, setup)
    elif clip == "seat_still":
        show_teacher(True)
        use("seat")
        place(STAND[0], STAND[1], FACE_CLASS)
        look_at_camera(room.CAMS["seat"]["loc"], STAND)
        render_frames("seat_still", 1, lambda i, n: T.pose_idle(0.6, talk=1.0, loop=2.0))
    elif clip == "test_lesson":
        show_teacher(True)
        use("board")
        place(STAND_L[0], STAND_L[1], FACE_CLASS)
        r.resolution_x, r.resolution_y = W_LESSON, W_LESSON * 9 // 16
        render_frames("test_lesson", 1, lambda i, n: T.pose_idle(0.6, talk=1.0, loop=2.0))
    elif clip == "pan_screen":
        show_teacher(True)
        place(STAND[0], STAND[1], FACE_CLASS)
        T.pose_idle(0)
        a, b = room.CAMS["board"], room.CAMS["screen"]
        def setup(i, n):
            u = ease(i / (n - 1))
            set_cam(a["loc"], lerp(a["target"], b["target"], u), a["mm"])
        render_frames("pan_screen", 30, setup)
    elif clip == "info":
        out = {"width": W, "height": W * 9 // 16, "views": {}}
        for key in ("seat", "board", "door"):
            use(key)
            q = {}
            for name, pts in room.QUADS.items():
                corners = []
                for (x, y, z) in pts:
                    co = world_to_camera_view(scene, cam_ob, Vector((wx(x), y, z)))
                    corners.append([round(co.x, 4), round(1 - co.y, 4), round(co.z, 3)])   # x, y from the top-left, depth
                q[name] = corners
            out["views"][key] = q
        out["teacher"] = {"stand": list(STAND), "seconds": {"idle_loop": float(T.GLANCE_LOOP)}}
        d = os.path.join(ROOT, "web", "assets", "scene")
        os.makedirs(d, exist_ok=True)
        json.dump(out, open(os.path.join(d, "scene.json"), "w"), indent=1)
        print("wrote scene.json")
