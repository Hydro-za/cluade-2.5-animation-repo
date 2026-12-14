"""Action pose sheet: one cast member per action, posed at a chosen time, rendered in a row.

  $BLENDER_PATH -b --factory-startup --python-exit-code 1 -P tests/blender/pose_sheet.py -- OUT.png [t_seconds] [variant]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from cartoon_studio import geometry as G  # noqa: E402
from cartoon_studio.animation import performance as PF  # noqa: E402
from cartoon_studio.assets import registry  # noqa: E402
from cartoon_studio.characters import customization as C  # noqa: E402
from cartoon_studio.environments import materials as M  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
t = float(a[1]) if len(a) > 1 else 1.0
variant = a[2] if len(a) > 2 else "crop_navy"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
acts = list(PF.ACTIONS)
target = Vector((0, -3.0, 1.0))  # in front of and below every character
n = 90  # 3 s actions; sampled at t
for i, act in enumerate(acts):
    ch = C.build_character(f"p{i}", registry.characters()[variant])
    rig = ch["rig"]
    rig.location = ((i - (len(acts) - 1) / 2) * 1.1, 0, 0)
    bpy.context.view_layer.update()
    inv = rig.matrix_world.inverted()
    tgt = target + Vector((rig.location.x + 1.0, 0, 0))
    perf = PF.Performer(rig, f"p{i}", [{"frame": 0, "action": act, "expression": "neutral", "look_at": "T"}], [],
                        n, lambda w, inv=inv: inv @ Vector(w), lambda name, tgt=tgt: tgt, seed=i)
    PF.bake(perf)
    lbl = bpy.data.curves.new(f"lbl{i}", "FONT")
    lbl.body, lbl.size, lbl.align_x = act, 0.12, "CENTER"
    lo = bpy.data.objects.new(f"lbl{i}", lbl)
    sc.collection.objects.link(lo)
    lo.location, lo.rotation_euler = (rig.location.x, -0.6, 0.02), (0, 0, 0)
    lo.data.materials.append(M.paint("Lbl", "#111111"))
bpy.ops.mesh.primitive_plane_add(size=40)
bpy.context.object.data.materials.append(M.paint("Floor", "#cfc8bc", rough=0.8))
for name, loc, e in (("Key", (-4, -6, 6), 2500), ("Fill", (5, -5, 2), 900)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size = e, 4
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
sc.world = w
cd = bpy.data.cameras.new("Cam")
cd.lens = 50
cam = bpy.data.objects.new("Cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = (0.0, -10.5, 1.3)
cam.rotation_euler = (Vector((0, 0, 0.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.frame_set(int(t * 30) + 1)
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 12, True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 2600, 900, 70
sc.view_settings.view_transform = "AgX"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("POSES_OK", out)
