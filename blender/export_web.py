"""Export the classroom to web/assets/classroom.glb plus classroom_materials.json (display colours for Three.js).
Run:  blender.exe -b --factory-startup --python export_web.py
The web page re-colours every material by name with the colour in the json (the palette measured from the video),
because Three.js lights the scene differently from the Cycles render the albedo was calibrated for.
"""
import sys, os, json, shutil, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import set_classroom as room

root = os.path.dirname(room.HERE)
out_dir = os.path.join(root, "web", "assets")
os.makedirs(out_dir, exist_ok=True)


def lin_to_hex(c):
    def enc(v):
        v = max(0.0, min(1.0, v))
        return round(255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))
    return "#%02x%02x%02x" % tuple(enc(v) for v in c)


PALKEY = {"desk_top": "desk_top", "wall": "wall_side", "back_wall": "wall_back", "ceiling": "ceiling", "chair": "chair_back"}
mats = {}
for m in bpy.data.materials:
    b = m.node_tree.nodes["Principled BSDF"]
    base = b.inputs["Base Color"].default_value[:3]
    em = b.inputs["Emission Strength"].default_value
    entry = {"color": lin_to_hex(base), "emissive": em > 0.0, "rough": round(b.inputs["Roughness"].default_value, 2)}
    if m.name in PALKEY:
        entry["color"] = room.pal(PALKEY[m.name])          # the colour the video shows
    if em > 0:
        entry["color"] = lin_to_hex(b.inputs["Emission Color"].default_value[:3])
    mats[m.name] = entry
# front panels of the desks: same bamboo, a little darker than the (measured) top
top = mats["desk_top"]["color"]
mats["desk_front"]["color"] = "#%02x%02x%02x" % tuple(int(int(top[i:i + 2], 16) * 0.78) for i in (1, 3, 5))
json.dump(mats, open(os.path.join(out_dir, "classroom_materials.json"), "w"), indent=1)
shutil.copy(os.path.join(room.HERE, "classroom_layout.json"), out_dir)

# only the geometry: no lights, no cameras
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, "classroom.glb"), export_format="GLB", export_apply=True,
                          export_cameras=False, export_lights=False, export_yup=True)
print("exported", os.path.getsize(os.path.join(out_dir, "classroom.glb")) // 1024, "KB")
