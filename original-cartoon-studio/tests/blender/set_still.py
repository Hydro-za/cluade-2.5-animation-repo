"""Look-dev still of a location under a lighting preset, from a given camera.

  $BLENDER_PATH -b --factory-startup --python-exit-code 1 -P tests/blender/set_still.py -- OUT.png scale% samples camx camy camz tx ty tz lens [preset]
Env: CS_LOC (location id, default street_corner), CS_DRESSING (JSON), CS_PROPS (comma ids at the set's spots).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from cartoon_studio import geometry as G  # noqa: E402
from cartoon_studio.environments import lighting as L, locations, set_dressing as D  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
out, scale, samples = a[0], int(a[1]), int(a[2])
cam_p, tgt, lens = Vector(map(float, a[3:6])), Vector(map(float, a[6:9])), float(a[9])
preset = a[10] if len(a) > 10 else "golden_hour_exterior"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
coll = G.collection("SET")
loc = locations.BUILDERS[os.environ.get("CS_LOC", "street_corner")](coll, preset,
                                                                  json.loads(os.environ.get("CS_DRESSING", "{}")))
for pid in filter(None, os.environ.get("CS_PROPS", "").split(",")):
    D.story_prop(pid, coll, loc["props"][pid])
L.setup(preset, cam_p, tgt, G.collection("LIGHTS"))
cd = bpy.data.cameras.new("Cam")
cd.sensor_fit, cd.sensor_height, cd.lens = "VERTICAL", 36, lens
cam = bpy.data.objects.new("Cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = cam_p
cam.rotation_euler = (tgt - cam_p).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = samples, True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, scale
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("SET_OK", out, len(loc["objects"]))
