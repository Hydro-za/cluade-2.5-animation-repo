"""Look-dev lineup: every cast variant side by side under neutral 3-point light.

  $BLENDER_PATH -b --factory-startup --python-exit-code 1 -P tests/blender/lineup.py -- OUT.png [scale%] [samples] [face]
"""
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from cartoon_studio.assets import registry  # noqa: E402
from cartoon_studio.characters import customization as C, expressions as E  # noqa: E402
from cartoon_studio.environments import materials as M  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out, scale, samples = args[0], int(args[1]) if len(args) > 1 else 50, int(args[2]) if len(args) > 2 else 24
face = len(args) > 3 and args[3] == "face"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
chars = registry.characters()
if os.environ.get("LINEUP_IDS"):  # e.g. LINEUP_IDS=ponzi,reporter
    chars = {k: chars[k] for k in os.environ["LINEUP_IDS"].split(",")}
exprs = ["happy", "surprised", "skeptical"]
for i, (cid, data) in enumerate(chars.items()):
    ch = C.build_character(cid, data)
    ch["rig"].location.x = (i - (len(chars) - 1) / 2) * 0.95
    ch["rig"].rotation_euler.z = math.radians((i - 1) * -12)
    E.apply(ch["rig"], exprs[i % 3])
    # relax the arms from the A-pose: drop hand IK targets to the sides
    for s, sx in (("L", 1), ("R", -1)):
        pb = ch["rig"].pose.bones[f"hand_ik.{s}"]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((-0.20 * sx, 0.02, -0.08))
bpy.ops.mesh.primitive_plane_add(size=30)
bpy.context.object.data.materials.append(M.paint("Floor", "#bdb6aa", rough=0.8))
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 4, 0), rotation=(math.radians(90), 0, 0))  # backdrop wall
bpy.context.object.data.materials.append(M.paint("Backdrop", "#d8d2c6", rough=0.9))
for name, loc, energy, size, col in (("Key", (-2.5, -3.5, 3.5), 900, 2.0, (1, 0.93, 0.85)),
                                     ("Fill", (3.5, -3.0, 2.0), 260, 3.0, (0.85, 0.9, 1)),
                                     ("Rim", (1.5, 3.0, 3.2), 700, 1.0, (1, 0.97, 0.92))):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.38, 0.42, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.4
sc.world = w
cd = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
if face:
    cd.lens = 85
    cam.location = (0, -3.0, 1.55)
    target = Vector((0, 0, 1.45))
else:
    cd.lens = 35
    cam.location = (0, -6.0, 1.1)
    target = Vector((0, 0, 0.9))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = samples, True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, scale
if face:
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = "AgX"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("LINEUP_OK", out)
