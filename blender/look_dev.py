"""Cinematic look for the classroom, applied on top of set_classroom.py (the geometry and the camera spots are not changed, so the web layout stays valid).

    import look_dev; look_dev.apply(room, teacher_objects)

What it does:
  materials  - real CC0 PBR textures (ambientCG, see shorts-editor/references/3D素材清單.md) keep the *palette colour* of the room (measured from the user's video):
               only the brightness variation, roughness and normal detail come from the texture
  edges      - every box gets a small bevel, so edges catch the light instead of looking like toy blocks
  light      - a volume of faint haze so the lit slots, downlights and cove strips glow; a key light and a rim light that only light the teacher
  camera     - depth of field focused on the teacher (see focus_on)
  tone       - AgX with a little contrast, set in the scene; bloom, vignette and grain are added after rendering by grade.py
"""
import bpy, os, json, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex_room")
AVG = json.load(open(os.path.join(TEX, "avg.json")))


def _img(nt, folder, suffix, cs):
    n = nt.nodes.new("ShaderNodeTexImage")
    fn = f"{folder}_2K-JPG_{suffix}.jpg"
    n.image = bpy.data.images.load(os.path.join(TEX, folder, fn))
    n.image.colorspace_settings.name = cs
    n.projection = "BOX"
    n.projection_blend = 0.25
    return n


def textured(mat, folder, scale=(1, 1, 1), contrast=1.0, bump=0.6, rough_gain=1.0, rough_min=None):
    """keep mat's base colour (the palette), take brightness variation, roughness and normal detail from the texture"""
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    base = tuple(b.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    col = _img(nt, folder, "Color", "sRGB")
    rgh = _img(nt, folder, "Roughness", "Non-Color")
    nor = _img(nt, folder, "NormalGL", "Non-Color")
    for n in (col, rgh, nor):
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(col.outputs["Color"], bw.inputs["Color"])
    dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = AVG[folder]
    nt.links.new(bw.outputs["Val"], dv.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = contrast
    nt.links.new(dv.outputs["Value"], pw.inputs[0])
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        nt.links.new(pw.outputs["Value"], cc.inputs[k])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    mx.inputs["A"].default_value = base
    nt.links.new(cc.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    rg = nt.nodes.new("ShaderNodeMath"); rg.operation = "MULTIPLY"; rg.inputs[1].default_value = rough_gain
    nt.links.new(rgh.outputs["Color"], rg.inputs[0])
    nt.links.new(rg.outputs["Value"], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])


def materials(M):
    textured(M["desk"], "Wood094", (0.9, 0.9, 0.9), contrast=1.15, bump=0.5)
    textured(M["desk_side"], "Wood094", (0.9, 0.9, 0.9), contrast=1.15, bump=0.5)
    textured(M["ledge"], "Wood092", (0.8, 0.8, 0.8), contrast=1.2, bump=0.5)
    textured(M["wood_dark"], "Wood092", (0.8, 0.8, 0.8), contrast=1.2, bump=0.5)
    # the floor: long, narrow, grey-brown planks (stretch the wood grain along the room)
    textured(M["floor"], "Wood094", (3.2, 0.55, 3.2), contrast=1.6, bump=0.5, rough_gain=0.9)
    textured(M["wall"], "PaintedPlaster017", (0.6, 0.6, 0.6), contrast=0.6, bump=0.25)
    textured(M["back_wall"], "PaintedPlaster017", (0.6, 0.6, 0.6), contrast=0.6, bump=0.25)
    textured(M["ceiling"], "OfficeCeiling001", (0.8, 0.8, 0.8), contrast=0.9, bump=0.6)
    # the glass board and the chrome: reflective, so the room shows in them
    b = next(n for n in M["board"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.04
    try:
        b.inputs["Specular IOR Level"].default_value = 0.9
    except KeyError:
        pass
    for k in ("chrome",):
        c = next(n for n in M[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        c.inputs["Roughness"].default_value = 0.18
    # the chair backs are mesh: a little sheen
    c = next(n for n in M["chair"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for nme, val in (("Sheen Weight", 0.4), ("Sheen Roughness", 0.4), ("Roughness", 0.6)):
        try:
            c.inputs[nme].default_value = val
        except KeyError:
            pass


def bevels(width=0.006):
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name.startswith(("floor", "ceiling", "wall_", "chair_", "teacher", "wr_")):
            continue
        if any(m.type == "BEVEL" for m in ob.modifiers):
            continue
        bv = ob.modifiers.new("bevel", "BEVEL")
        bv.width = width
        bv.segments = 2
        bv.limit_method = "ANGLE"
        bv.angle_limit = math.radians(35)
        for p in ob.data.polygons:
            p.use_smooth = False


def haze(density=0.010):
    w = bpy.context.scene.world
    nt = w.node_tree
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = 0.35
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])


def teacher_lights(room, teacher_objs, stand):
    """a key light and a rim light that light only the teacher (light linking), so the room's look is not disturbed"""
    scene = bpy.context.scene
    coll = bpy.data.collections.new("teacher_receivers")
    scene.collection.children.link(coll)
    for o in teacher_objs:
        try:
            coll.objects.link(o)
        except RuntimeError:
            pass
    tx, ty = room.wx(stand[0]), stand[1]

    def lamp(name, kind, size, loc, energy, color, aim):
        ld = bpy.data.lights.new(name, kind)
        if kind == "AREA":
            ld.shape = "RECTANGLE"; ld.size, ld.size_y = size
        ld.energy = energy
        ld.color = color
        o = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        o.light_linking.receiver_collection = coll
        return o
    target = (tx, ty, 1.35)
    lamp("key", "AREA", (1.6, 1.2), (tx + 1.8, ty + 2.6, 2.7), 220, (1.0, 0.93, 0.84), target)        # warm, soft, from the camera side
    lamp("rim", "AREA", (2.4, 0.5), (tx - 0.4, ty - 1.2, 2.7), 35, (0.82, 0.92, 1.0), target)          # cool edge light from behind
    lamp("kick", "AREA", (1.0, 1.0), (tx - 2.0, ty + 1.8, 1.0), 40, (1.0, 0.85, 0.7), target)


def tone(scene):
    vs = scene.view_settings
    for t in ("AgX", "Filmic", "Standard"):
        try:
            vs.view_transform = t
            break
        except TypeError:
            continue
    for lk in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            vs.look = lk
            break
        except TypeError:
            continue
    vs.exposure = -0.15


def focus_on(cam_ob, target_xyz, fstop=1.6):
    d = cam_ob.data
    d.dof.use_dof = True
    d.dof.aperture_fstop = fstop
    d.dof.focus_distance = (Vector(target_xyz) - cam_ob.location).length


def dim_room(k):
    """the room's own lights, scaled: less flat fill means the downlights, slots and cove strips and the pools of light they make start to show"""
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and ob.name.startswith(("ceil_light", "front_fill", "ceiling_bounce")):
            ob.data.energy *= k


def apply(room, teacher_objs=None, stand=None):
    dim_room(float(os.environ.get("ROOM_DIM", "0.5")))
    materials(room.M)
    bevels()
    haze()
    tone(room.scene)
    if teacher_objs:
        teacher_lights(room, teacher_objs, stand)
