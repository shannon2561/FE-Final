"""The classroom (教室), built in Blender by code. Import it from a script that runs inside Blender:

    import set_classroom as room     # builds everything; then room.scene, room.SUN_DIR, room.CAMS, room.use_depth_pass()

World units are metres, Z up. The front wall (whiteboards) is the plane y = 0 and the room runs up +y to the back wall
(y = BACK). x runs left to right as seen by the students, who face -y. Rows of curved desks step up toward the back.

Layout follows the user's photo from the door (門口角度照片.jpg) and the white-light frames of 教室影片8.mp4: students face the front wall that carries the roller screens, the two glass boards and the orange ledge; the main door is in the left end wall right next to the front wall; the lectern niche, blinds and grey alcove are on the right end wall. Colours come
from blender/palette.json (measured: as the phone saw them under auto exposure; assumed: marked there). Everything uses plain
Principled colours, so the same objects export to glTF for the web version.
Layout numbers (camera spots, board position) are written to blender/classroom_layout.json for the web build.

Handedness: the numbers in this file are written the way a student facing the front wall sees the room (negative x is
the student's left: the roller screens, the lectern and the whiteboards; positive x is the right: the grey alcove). Students
face -y, so in Blender's right-handed world that is the mirror image; wx() flips x when anything is put into the scene, and
classroom_layout.json holds world coordinates.
"""
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "C:/Users/johnn/fe-exercises/blender"
PAL = json.load(open(os.path.join(HERE, "palette.json"), encoding="utf-8"))

# ---------- dimensions ----------
HALF_W = 5.5        # room is 11 m wide
BACK = 9.8          # y of the back wall
CEIL = 3.25         # ceiling height
CY = -5.5           # centre of the desk arcs, well in front of the front wall: the arcs are gentle, as in the photo
ROWS = 5
R0, PITCH = 7.55, 1.3  # radius of the first desk, distance between rows
STEP = 0.17         # each row is this much higher than the one in front
DESK_H = 0.75
SEG_X = [(-3.3, -1.8), (-1.0, 1.0), (1.8, 4.4)]   # three desk segments per row (x range at the desk), two aisles


def wx(x):
    """authored x (student's view) -> world x"""
    return -x


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def pal(key):
    for grp in ("measured", "assumed"):
        if key in PAL[grp]:
            return PAL[grp][key]["hex"]
    raise KeyError(key)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection
_mats = {}


CAL_FILE = os.path.join(HERE, "calibration.json")
CAL = json.load(open(CAL_FILE)) if os.path.exists(CAL_FILE) else {}   # written by calibrate.py: linear base colours that make the render match the palette


def mat(name, hexcol, rough=0.7, metal=0.0, emit=None):
    """One material per (name); emit = (hex, strength) makes it a light source."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*CAL[name], 1) if name in CAL else (*hex_rgb(hexcol), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*hex_rgb(emit[0]), 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    _mats[name] = m
    return m


def link(ob):
    col.objects.link(ob)
    return ob


def mesh_object(name, bm, material):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    return link(bpy.data.objects.new(name, me))


def box(name, size, loc, material, rot_z=0.0, rot=None):
    """size = (x, y, z) full lengths, loc = centre."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    ob = mesh_object(name, bm, material)
    ob.location = (wx(loc[0]), loc[1], loc[2])
    ob.rotation_euler = rot if rot else (0, 0, -rot_z)
    return ob


def slab(name, pts, z0, z1, material):
    """Prism over a 2D polygon (list of (x, y)), from z0 to z1. Top face is an n-gon (Blender tessellates it)."""
    bm = bmesh.new()
    top = [bm.verts.new((wx(x), y, z1)) for x, y in pts]
    bot = [bm.verts.new((wx(x), y, z0)) for x, y in pts]
    n = len(pts)
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, material)


def arc(r, a0, a1, n=24):
    return [(r * math.sin(a0 + (a1 - a0) * k / n), CY + r * math.cos(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def ring_prism(name, r0, r1, a0, a1, z0, z1, material, n=20):
    """Curved block between radii r0 < r1 and angles a0..a1 (the desks)."""
    outer = arc(r1, a0, a1, n)
    inner = arc(r0, a1, a0, n)
    return slab(name, outer + inner, z0, z1, material)


# ---------- materials (palette) ----------
M = {
    "floor": mat("floor", pal("floor"), 0.55),
    "wall": mat("wall", pal("wall_side"), 0.9),
    "back_wall": mat("back_wall", pal("wall_back"), 0.9),
    "ceiling": mat("ceiling", pal("ceiling"), 0.9),
    "desk": mat("desk_top", pal("desk_top"), 0.45),
    "desk_side": mat("desk_front", "#c98f2a", 0.6),     # the front panels are the same bamboo as the top, a little darker
    "wood_dark": mat("wood_dark", pal("wall_frame"), 0.55),
    "door": mat("door", pal("door"), 0.6),
    "ledge": mat("ledge", pal("ledge"), 0.5),
    "blind": mat("blind", pal("blind"), 0.9),
    "dark": mat("dark_corridor", "#2c3a3c", 0.9),
    "chair": mat("chair", pal("chair_back"), 0.8),
    "chrome": mat("chrome", "#9a9a9e", 0.3, metal=0.8),
    "board": mat("glass_board", pal("glass_whiteboard"), 0.12),
    "screen": mat("screen", pal("projector_screen"), 0.9),
    "slot": mat("slot", pal("ceiling_slot"), 0.4),
    "white": mat("white_plastic", "#e8e8e4", 0.5),
    "grey": mat("grey", "#5a5a60", 0.6),
    "cove": mat("cove_light", "#ffb869", 0.5, emit=("#ffa550", 5.0)),
    "downlight": mat("downlight", "#fff6e6", 0.5, emit=("#fff2d8", 28.0)),
    "slot_edge": mat("slot_edge", "#fffaf0", 0.5, emit=("#fff4e0", 14.0)),
}

# ---------- shell ----------
box("floor", (2 * HALF_W, BACK, 0.2), (0, BACK / 2, -0.1), M["floor"])
box("ceiling", (2 * HALF_W, BACK, 0.2), (0, BACK / 2, CEIL + 0.1), M["ceiling"])
box("wall_front", (2 * HALF_W + 0.4, 0.2, CEIL), (0, -0.1, CEIL / 2), M["back_wall"])
box("wall_back", (2 * HALF_W + 0.4, 0.2, CEIL), (0, BACK + 0.1, CEIL / 2), M["wall"])
box("wall_left", (0.2, BACK + 0.4, CEIL), (-HALF_W - 0.1, BACK / 2, CEIL / 2), M["wall"])
box("wall_right", (0.2, BACK + 0.4, CEIL), (HALF_W + 0.1, BACK / 2, CEIL / 2), M["wall"])

# ---------- tiers ----------
for i in range(ROWS):
    R = R0 + PITCH * i
    edge = R - 0.1
    th = min(1.3, math.asin(min(0.999, (HALF_W - 0.02) / edge))) if edge > HALF_W else 1.3
    pts = [(edge * math.sin(-th + 2 * th * k / 30), CY + edge * math.cos(-th + 2 * th * k / 30)) for k in range(31)]
    pts = [(max(-HALF_W + 0.01, min(HALF_W - 0.01, x)), y) for x, y in pts]
    pts += [(HALF_W - 0.01, BACK - 0.01), (-HALF_W + 0.01, BACK - 0.01)]
    if i > 0:
        slab(f"tier{i}", pts, -0.05, STEP * i, M["floor"])
        # a thin aluminium nosing on each riser
        nose = [(edge * math.sin(-th + 2 * th * k / 30), CY + edge * math.cos(-th + 2 * th * k / 30)) for k in range(31)]
        nose = [(max(-HALF_W + 0.01, min(HALF_W - 0.01, x)), y) for x, y in nose]
        ring = nose + [(x, y + 0.04) for x, y in reversed(nose)]
        slab(f"nosing{i}", ring, STEP * i - 0.01, STEP * i + 0.012, M["chrome"])

# ---------- chair (one mesh, many instances) ----------
cb = bmesh.new()


def part(bm, size, loc, mi, tilt=0.0, spin=0.0):
    m0 = len(bm.faces)
    g = bmesh.ops.create_cube(bm, size=1.0)
    verts = g["verts"]
    bmesh.ops.scale(bm, vec=size, verts=verts)
    bmesh.ops.rotate(bm, verts=verts, cent=(0, 0, 0), matrix=Matrix.Rotation(tilt, 3, "X"))
    if spin:
        bmesh.ops.rotate(bm, verts=verts, cent=(0, 0, 0), matrix=Matrix.Rotation(spin, 3, "Z"))
    bmesh.ops.translate(bm, verts=verts, vec=loc)
    for f in list(bm.faces)[m0:]:
        f.material_index = mi


# chair faces +y toward the front wall in local space: local -y = forward (toward the desk), back rest on +y side
part(cb, (0.46, 0.44, 0.08), (0, 0.0, 0.45), 0)                       # seat cushion
part(cb, (0.43, 0.06, 0.50), (0, 0.235, 0.77), 0, tilt=-0.12)         # one mesh backrest panel, tall and slightly tilted back
part(cb, (0.05, 0.05, 0.30), (0, 0.10, 0.27), 1)                      # gas lift
part(cb, (0.05, 0.05, 0.12), (0, 0.18, 0.55), 1)                      # back support arm
for k in range(5):                                                    # five-star base, one arm every 72 degrees
    an = k * 2 * math.pi / 5 + 0.3
    part(cb, (0.30, 0.04, 0.035), (0.15 * math.cos(an), 0.15 * math.sin(an), 0.05), 1, tilt=0.0, spin=an)
bmesh.ops.bevel(cb, geom=list(cb.edges), offset=0.014, segments=1, affect="EDGES")   # round the edges: the real chairs are moulded, not boxes
chair_me = bpy.data.meshes.new("chair")
cb.to_mesh(chair_me)
cb.free()
chair_me.materials.append(M["chair"])
chair_me.materials.append(M["chrome"])

# ---------- desks and chairs ----------
DOOR_Y = 1.15                      # main door in the left end wall, just behind the front wall
DOOR_CAM = (-HALF_W + 0.45, 1.25)    # standing just inside the door (the user's photo)
REAR_DOOR_X = 3.9                  # second door in the back wall, near the right corner
SEAT_ROW, SEAT_X = 1, 0.0     # the seat the student camera sits in (no chair there)
SEAT_POS = None
chairs = []
for i in range(ROWS):
    R = R0 + PITCH * i
    z = STEP * i
    for s, (xa, xb) in enumerate(SEG_X):
        a0 = math.asin(max(-0.95, min(0.95, xa / R)))
        a1 = math.asin(max(-0.95, min(0.95, xb / R)))
        ring_prism(f"desk_front_{i}_{s}", R, R + 0.045, a0, a1, z, z + DESK_H, M["desk_side"])
        ring_prism(f"desk_top_{i}_{s}", R, R + 0.52, a0, a1, z + DESK_H, z + DESK_H + 0.04, M["desk"])
        # chairs spaced about 0.66 m apart along the arc, behind the desk
        rc = R + 1.0
        L = (a1 - a0) * rc
        n = max(2, int(L / 0.66))
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            x, y = rc * math.sin(a), CY + rc * math.cos(a)
            if abs(x - DOOR_CAM[0]) < 1.0 and abs(y - DOOR_CAM[1]) < 1.0:
                continue
            if i == SEAT_ROW and s == 1 and abs(x - SEAT_X) < 0.45 and SEAT_POS is None:
                SEAT_POS = (x, y, z, a)
                continue
            ob = link(bpy.data.objects.new(f"chair_{i}_{s}_{k}", chair_me))
            ob.location = (wx(x), y, z)
            ob.rotation_euler = (0, 0, a)      # local +y is the backrest, so the chair faces the centre of the arcs
            chairs.append(ob)

# ---------- front wall (y = 0): ledge, boards, cove, screens ----------
BOARD_Z0, BOARD_Z1 = 0.80, 2.55     # one wide glass board (the user did not want it split in two)
BOARDS = [(0.1, 3.8)]   # right next to the projector screen (0.2 m gap); the teacher stands to its right
for bi, (bx, bw) in enumerate(BOARDS):
    box(f"board_{bi}", (bw, 0.03, BOARD_Z1 - BOARD_Z0), (bx, 0.02, (BOARD_Z0 + BOARD_Z1) / 2), M["board"])
    box(f"board_frame_t{bi}", (bw + 0.06, 0.05, 0.04), (bx, 0.03, BOARD_Z1 + 0.02), M["chrome"])
    box(f"board_frame_b{bi}", (bw + 0.06, 0.05, 0.04), (bx, 0.03, BOARD_Z0 - 0.02), M["chrome"])
    box(f"board_frame_l{bi}", (0.04, 0.05, BOARD_Z1 - BOARD_Z0), (bx - bw / 2 - 0.02, 0.03, (BOARD_Z0 + BOARD_Z1) / 2), M["chrome"])
    box(f"board_frame_r{bi}", (0.04, 0.05, BOARD_Z1 - BOARD_Z0), (bx + bw / 2 + 0.02, 0.03, (BOARD_Z0 + BOARD_Z1) / 2), M["chrome"])
# warm wood panel above the boards with a cove light, the orange ledge and cabinet below
box("panel_top", (6.35, 0.06, 0.38), (1.225, 0.03, 2.90), M["wood_dark"])
box("panel_cove", (6.35, 0.05, 0.05), (1.225, 0.09, 3.03), M["cove"])
box("wood_panel", (6.35, 0.06, 0.62), (1.225, 0.03, 0.45), M["wood_dark"])
box("wood_ledge", (6.35, 0.30, 0.06), (1.225, 0.15, 0.78), M["ledge"])
box("wood_ledge_front", (6.35, 0.03, 0.40), (1.225, 0.30, 0.58), M["ledge"])
# two roller screens at the door end of the front wall (lowered: white when the projector is off)
for si, (x0, x1) in enumerate(((-4.0, -2.0), (2.3, 4.3))):      # one screen to the left of the board, one to the right
    xc = (x0 + x1) / 2
    box(f"screen_{si}", (x1 - x0, 0.03, 1.95), (xc, 0.06, 1.95), M["screen"])
    box(f"screen_bar_{si}", (x1 - x0 + 0.04, 0.07, 0.05), (xc, 0.08, 0.95), M["grey"])
    box(f"screen_case_{si}", (x1 - x0 + 0.06, 0.20, 0.16), (xc, 0.12, 3.0), M["grey"])
box("front_cove", (10.0, 0.06, 0.05), (0.0, 0.10, 3.17), M["cove"])

# ---------- left end wall: the main door, a plain cream wall beyond it ----------
box("door_main", (0.06, 0.95, 2.05), (-HALF_W + 0.03, DOOR_Y, 1.025), M["door"])
box("door_main_win", (0.07, 0.14, 0.6), (-HALF_W + 0.035, DOOR_Y - 0.28, 1.5), M["board"])
box("door_main_frame", (0.08, 1.1, 0.08), (-HALF_W + 0.04, DOOR_Y, 2.09), M["door"])
box("door_main_open", (0.5, 0.04, 2.0), (-HALF_W - 0.25, DOOR_Y, 1.0), M["dark"])   # the dim corridor beyond

# ---------- right end wall: lectern niche + stool, two blinds, grey alcove ----------
RX = HALF_W - 0.02
box("niche", (0.04, 1.6, 2.0), (RX, 1.0, 1.7), M["wall"])
box("lectern", (0.55, 1.05, 0.95), (HALF_W - 0.30, 1.5, 0.475), M["desk"])
box("lectern_top", (0.60, 1.10, 0.04), (HALF_W - 0.30, 1.5, 0.97), M["wood_dark"])
box("lectern_cart", (0.45, 0.45, 0.75), (HALF_W - 0.95, 1.05, 0.40), M["chrome"])
box("stool_seat", (0.38, 0.38, 0.06), (HALF_W - 1.9, 0.9, 0.66), M["chair"])
box("stool_stem", (0.06, 0.06, 0.62), (HALF_W - 1.9, 0.9, 0.31), M["chrome"])
box("stool_base", (0.4, 0.4, 0.03), (HALF_W - 1.9, 0.9, 0.015), M["chrome"])
for k, (y0, y1) in enumerate(((2.1, 3.9), (3.95, 5.75))):
    box(f"blind_{k}", (0.03, y1 - y0, 1.9), (RX, (y0 + y1) / 2, 1.9), M["blind"])
    box(f"blind_frame_{k}", (0.06, y1 - y0 + 0.08, 0.06), (RX, (y0 + y1) / 2, 2.88), M["wood_dark"])
box("alcove", (0.04, 3.4, 1.9), (RX, 7.6, 1.9), M["back_wall"])
box("alcove_frame_top", (0.10, 3.6, 0.10), (RX - 0.03, 7.6, 2.88), M["wood_dark"])
box("alcove_frame_bot", (0.10, 3.6, 0.10), (RX - 0.03, 7.6, 0.93), M["wood_dark"])
box("alcove_frame_a", (0.10, 0.10, 2.0), (RX - 0.03, 5.8, 1.9), M["wood_dark"])
box("alcove_frame_b", (0.10, 0.10, 2.0), (RX - 0.03, 9.4, 1.9), M["wood_dark"])
box("alcove_cove", (0.05, 3.4, 0.05), (RX - 0.08, 7.6, 2.80), M["cove"])

# ---------- back wall: second door near the right corner ----------
box("door_back", (0.95, 0.06, 2.05), (REAR_DOOR_X, BACK - 0.03, 1.025), M["door"])
box("door_back_win", (0.14, 0.07, 0.6), (REAR_DOOR_X - 0.28, BACK - 0.035, 1.5), M["board"])
box("door_back_frame", (1.1, 0.08, 0.08), (REAR_DOOR_X, BACK - 0.04, 2.09), M["door"])

# ---------- ceiling: diagonal black slots with a lit edge, downlights, two projectors ----------
SLOT_ANG = math.radians(-24)
for k, (sx, sy) in enumerate([(-2.8, 1.6), (-0.4, 2.4), (2.0, 3.2), (4.3, 4.0),
                              (-3.8, 4.6), (-1.4, 5.5), (1.0, 6.3), (3.4, 7.1),
                              (-2.4, 8.2), (0.2, 9.0)]):
    box(f"slot_{k}", (0.20, 2.6, 0.02), (sx, sy, CEIL - 0.005), M["slot"], rot_z=SLOT_ANG)
    box(f"slot_edge_{k}", (0.02, 2.6, 0.015), (sx + 0.10 * math.cos(SLOT_ANG), sy + 0.10 * math.sin(SLOT_ANG), CEIL - 0.017),
        M["slot_edge"], rot_z=SLOT_ANG)
for k in range(12):
    x = -4.8 + k * 0.88
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.02, location=(wx(x), 0.75, CEIL - 0.01))
    o = bpy.context.object
    o.data.materials.append(M["downlight"])
for k, (px, py) in enumerate([(1.6, 6.0), (-3.4, 3.0)]):
    box(f"projector_{k}", (0.42, 0.32, 0.14), (px, py, CEIL - 0.45), M["white"])
    box(f"projector_pole_{k}", (0.05, 0.05, 0.3), (px, py, CEIL - 0.22), M["white"])
    box(f"projector_lens_{k}", (0.08, 0.08, 0.08), (px, py - 0.18, CEIL - 0.45), M["grey"])
for k, (sx, sz) in enumerate([(-3.6, 2.9), (3.6, 2.9)]):
    box(f"speaker_{k}", (0.24, 0.12, 0.2), (sx, 0.08, sz), M["grey"])

# ---------- lights ----------
def area(name, size, loc, energy, color=(1.0, 0.97, 0.93)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size
    ld.energy = energy
    ld.color = color
    o = link(bpy.data.objects.new(name, ld))
    o.location = (wx(loc[0]), loc[1], loc[2])
    o.rotation_euler = (0, 0, 0)     # a default area light points down (-Z)
    return o


LIGHT_ENERGY = float(os.environ.get("ROOM_LIGHT", 110))
for k, (lx, ly) in enumerate([(-2.8, 2.0), (2.6, 2.0), (-2.8, 5.8), (2.6, 5.8), (0.0, 8.8)]):
    area(f"ceil_light_{k}", (4.0, 3.0), (lx, ly, CEIL - 0.15), LIGHT_ENERGY)
area("front_fill", (5.0, 1.0), (0.0, 1.2, CEIL - 0.2), LIGHT_ENERGY * 0.6, (1.0, 0.96, 0.9))
# a weak light pointing up: in the real room the lamps and cove strips bounce off the ceiling tiles; without it the ceiling is too dark
_up = area("ceiling_bounce", (9.0, 8.0), (0.0, BACK / 2, CEIL - 0.35), float(os.environ.get("ROOM_UP", 140)), (1.0, 0.97, 0.93))
_up.rotation_euler = (math.pi, 0, 0)

world = bpy.data.worlds.new("room")
scene.world = world
world.use_nodes = True
bgn = world.node_tree.nodes["Background"]
bgn.inputs["Color"].default_value = (0.05, 0.05, 0.06, 1)
bgn.inputs["Strength"].default_value = 0.3
SUN_DIR = Vector((0.15, -0.25, 0.96)).normalized()   # no sun indoors; character shading uses a soft light from above and slightly front

# ---------- cameras and layout export ----------
SEAT_EYE = 1.24   # eye height above the seat floor when sitting (a little above the backs of the chairs in front)
if SEAT_POS is None:
    raise RuntimeError("no free seat found for the student camera")
sx_, sy_, sz_, sa_ = SEAT_POS
_eye = (sx_, sy_ - 0.05, sz_ + SEAT_EYE)
STAND = (2.35, 0.6)       # where the teacher stands to teach: between the roller screen and the glass board, close to the board
STAND_LESSON = (1.3, 0.9)   # during a lesson he stands in front of the right end of the board, close to the camera, so his face is big
CAMS = {
    # standing just inside the main door (left end wall), looking along the front wall toward the lectern end (the photo the user took)
    "door": {"loc": (DOOR_CAM[0], DOOR_CAM[1], 1.55), "target": (5.0, 3.6, 1.2), "mm": 14.0},
    # first person, sitting in the second row; the wide view of the whole front wall (chapter menu on the boards, teacher beside them)
    "seat": {"loc": _eye, "target": (-0.2, 0.0, 1.7), "mm": 19.0},
    # same seat, zoomed to the boards and the teacher standing beside them (the lesson)
    "board": {"loc": (0.1, 3.37, 1.55), "target": (0.1, 0.0, 1.55), "mm": 29.0},   # straight in front of the board, level, no skew
    # same seat, turned left to the roller screen (the wiki concept pages)
    "screen": {"loc": _eye, "target": (-3.0, 0.0, 1.9), "mm": 45.0},
}
# surfaces the web page draws on, as four corners (x, y, z) in authored coordinates: lower-left, lower-right, upper-right, upper-left as a student sees them
QUADS = {
    "boards": [(-1.8, 0.03, BOARD_Z0), (2.0, 0.03, BOARD_Z0), (2.0, 0.03, BOARD_Z1), (-1.8, 0.03, BOARD_Z1)],
    "lesson": [(-1.8, 0.03, BOARD_Z0), (1.2, 0.03, BOARD_Z0), (1.2, 0.03, BOARD_Z1), (-1.8, 0.03, BOARD_Z1)],
    "screen": [(-4.0, 0.08, 0.975), (-2.0, 0.08, 0.975), (-2.0, 0.08, 2.925), (-4.0, 0.08, 2.925)],
}
LAYOUT = {
    "units": "metres, Z up, front wall y=0, students face -y",
    "room": {"half_width": HALF_W, "back": BACK, "ceiling": CEIL},
    "rows": {"count": ROWS, "r0": R0, "pitch": PITCH, "step": STEP, "arc_centre_y": CY},
    "boards": [{"x": wx(bx), "width": bw, "z0": BOARD_Z0, "z1": BOARD_Z1} for bx, bw in BOARDS],
    "doors": {"main_left": {"x": wx(-HALF_W), "y": DOOR_Y}, "back_right": {"x": wx(REAR_DOOR_X), "y": BACK}},
    "teacher": {"lectern": (wx(HALF_W - 0.3), 1.5), "stand": (wx(STAND[0]), STAND[1]), "walk_in_from": (wx(-HALF_W + 0.5), DOOR_Y)},
    "quads": {k: [(wx(x), y, z) for x, y, z in v] for k, v in QUADS.items()},
    "cameras": {k: {"loc": (wx(v["loc"][0]), v["loc"][1], v["loc"][2]), "target": (wx(v["target"][0]), v["target"][1], v["target"][2]), "mm": v["mm"]} for k, v in CAMS.items()},
}
json.dump(LAYOUT, open(os.path.join(HERE, "classroom_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def make_camera(key, name=None):
    c = CAMS[key]
    cd = bpy.data.cameras.new(name or key)
    cd.lens = c["mm"]
    cd.sensor_width = 36
    o = link(bpy.data.objects.new(name or key, cd))
    loc = Vector((wx(c["loc"][0]), c["loc"][1], c["loc"][2]))
    tgt = Vector((wx(c["target"][0]), c["target"][1], c["target"][2]))
    o.location = loc
    o.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    return o


def use_depth_pass():
    """Depth render for occlusion: distance from the lens as grey (1 = 255 m), 16 bit."""
    dm = bpy.data.materials.new("depth")
    dm.use_nodes = True
    nt = dm.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    camd = nt.nodes.new("ShaderNodeCameraData")
    dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 255.0
    nt.links.new(camd.outputs["View Z Depth"], dv.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(dv.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    bpy.context.view_layer.material_override = dm
    bgn.inputs["Color"].default_value = (1, 1, 1, 1)
    bgn.inputs["Strength"].default_value = 1.0
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.render.filter_size = 0.01
    scene.render.image_settings.color_mode = "BW"
    scene.render.image_settings.color_depth = "16"


def use_clay_pass():
    """Grey clay preview: one grey material and the lights, a few samples are enough to judge framing."""
    clay = bpy.data.materials.new("clay")
    clay.use_nodes = True
    b = clay.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.55, 0.55, 0.55, 1)
    b.inputs["Roughness"].default_value = 0.9
    bpy.context.view_layer.material_override = clay
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.cycles.samples = 4
    scene.cycles.use_adaptive_sampling = False


print(f"classroom: {len(bpy.data.objects)} objects, {len(chairs)} chairs, student seat {tuple(round(v, 2) for v in SEAT_POS[:3])}")
