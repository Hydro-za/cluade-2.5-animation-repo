"""Lighting presets (bpy). Lighting is designed per shot, like a film set:

- Key: a sun lamp whose azimuth is set RELATIVE TO THE CAMERA (key_az), so the face is
  modelled the same way in every shot (a 3/4 key from camera-left by default) instead of
  going flat or back-lit when the camera moves around the set.
- Fill: physical sky (multiple scattering, sun disc off) + a large soft bounce card on the
  side opposite the key, which keeps shadow detail on faces.
- Rim: an area light behind the subject, opposite the camera, to separate the silhouette
  from the background.
- Practicals: emissive windows, shop interiors and street lamps belong to the set
  (environments/locations.py) and are switched on by the preset's 'practicals' level.
"""
import math

import bpy
from mathutils import Vector

PRESETS = {
    "golden_hour_exterior": {
        "sun_elevation": 16, "key_az": -55, "sun_strength": 3.2, "sun_color": (1.0, 0.80, 0.58),
        "sun_angle": 1.2, "sky_strength": 0.10, "sky_elevation": 16, "fill": 55, "fill_color": (0.75, 0.85, 1.0),
        "rim": 220, "rim_color": (1.0, 0.82, 0.6), "practicals": 0.6, "exposure": 0.25,
        "mist": (0.85, 0.80, 0.72, 0.018),
    },
    "overcast_day_exterior": {
        "sun_elevation": 45, "key_az": -40, "sun_strength": 1.0, "sun_color": (0.95, 0.97, 1.0),
        "sun_angle": 12.0, "sky_strength": 0.22, "sky_elevation": 30, "fill": 40, "fill_color": (0.9, 0.95, 1.0),
        "rim": 120, "rim_color": (0.95, 0.97, 1.0), "practicals": 0.2, "exposure": 0.3,
        "mist": (0.80, 0.83, 0.86, 0.025),
    },
    "night_street": {
        "sun_elevation": 35, "key_az": 60, "sun_strength": 0.10, "sun_color": (0.6, 0.72, 1.0),
        "sun_angle": 2.0, "sky_strength": 0.006, "sky_elevation": -4, "fill": 12, "fill_color": (0.55, 0.65, 1.0),
        "rim": 160, "rim_color": (0.6, 0.75, 1.0), "practicals": 1.0, "exposure": 0.6,
        "mist": (0.06, 0.08, 0.12, 0.02),
    },
    # interiors: the room is open on the camera side, so the camera-relative sun still keys the
    # face like a big window; the pendants and window glow are the set's own practicals
    "interior_warm": {
        "sun_elevation": 28, "key_az": -50, "sun_strength": 2.2, "sun_color": (1.0, 0.86, 0.68),
        "sun_angle": 6.0, "sky_strength": 0.15, "sky_elevation": 20, "fill": 45, "fill_color": (1.0, 0.9, 0.78),
        "rim": 160, "rim_color": (1.0, 0.84, 0.62), "practicals": 0.8, "exposure": 0.2,
        "mist": (0.6, 0.5, 0.4, 0.0),
    },
    # airliner cabin by day: bright, airy fill; the cabin's own low sun through the windows
    "cabin_day": {
        "sun_elevation": 22, "key_az": -45, "sun_strength": 1.4, "sun_color": (1.0, 0.86, 0.7),
        "sun_angle": 8.0, "sky_strength": 0.25, "sky_elevation": 25, "fill": 18, "fill_color": (1.0, 0.9, 0.8),
        "rim": 160, "rim_color": (1.0, 0.8, 0.58), "practicals": 0.8, "exposure": 0.55,
        "mist": (0.9, 0.9, 0.9, 0.0),
    },
}


def _obj(name, data, coll):
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, data)
    if ob.name not in coll.objects:
        coll.objects.link(ob)
    return ob


def _aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def setup(preset_name, cam_pos, subject_pos, coll, interior=False):
    """Build world + key/fill/rim for a shot. Returns {'preset': dict, 'objects': [...]}."""
    P = PRESETS[preset_name]
    sc = bpy.context.scene
    cam_pos, subject_pos = Vector(cam_pos), Vector(subject_pos)
    look = subject_pos - cam_pos
    cam_yaw = math.atan2(look.y, look.x)  # direction the camera looks, in the ground plane

    # world: physical sky, no sun disc (the sun lamp is the key)
    w = bpy.data.worlds.new("CS_World_" + preset_name)
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(P["sky_elevation"])
    key_dir = cam_yaw + math.pi + math.radians(P["key_az"])  # where the light comes FROM
    sky.sun_rotation = key_dir - math.pi / 2
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = P["sky_strength"]
    sc.world = w

    objs = []
    sun = bpy.data.lights.new("CS_Key", "SUN")
    sun.energy, sun.color, sun.angle = P["sun_strength"], P["sun_color"], math.radians(P["sun_angle"])
    so = _obj("CS_Key", sun, coll)
    el = math.radians(P["sun_elevation"])
    src = Vector((math.cos(key_dir) * math.cos(el), math.sin(key_dir) * math.cos(el), math.sin(el)))
    so.location = subject_pos + src * 20
    _aim(so, subject_pos)
    objs.append(so)
    if interior:  # the roof blocks the sun: a small hard key inside throws the cartoon cast shadows
        sp = bpy.data.lights.new("CS_KeyIn", "SPOT")
        sp.energy, sp.color, sp.shadow_soft_size = P.get("key_in", 300.0), P["sun_color"], 0.12
        sp.spot_size, sp.spot_blend = math.radians(75), 0.35
        sp.cycles.is_caustics_light = False
        ko = _obj("CS_KeyIn", sp, coll)
        flat = Vector((src.x, src.y, 0)).normalized()
        ko.location = subject_pos + flat * 0.9 + Vector((0, 0, max(0.3, 2.05 - subject_pos.z)))  # high: shadows fall to the floor
        _aim(ko, subject_pos - Vector((0, 0, 0.35)))
        ko.visible_camera = False
        objs.append(ko)

    # fill card: big, soft, camera side opposite the key
    fill_dir = cam_yaw + math.pi - math.radians(P["key_az"]) * 0.9
    fd = bpy.data.lights.new("CS_Fill", "AREA")
    fd.shape, fd.size, fd.size_y = "RECTANGLE", 3.0, 2.0
    fd.energy, fd.color = P["fill"], P["fill_color"]
    fo = _obj("CS_Fill", fd, coll)
    fo.location = subject_pos + Vector((math.cos(fill_dir) * 3.2, math.sin(fill_dir) * 3.2, 0.4))
    _aim(fo, subject_pos + Vector((0, 0, 0.2)))
    fd.cycles.is_caustics_light = False
    fo.visible_camera = False
    objs.append(fo)

    # rim: behind the subject, opposite the camera, above head height
    rd = bpy.data.lights.new("CS_Rim", "AREA")
    rd.shape, rd.size = "DISK", 1.2
    rd.energy, rd.color = P["rim"], P["rim_color"]
    ro = _obj("CS_Rim", rd, coll)
    back = Vector((math.cos(cam_yaw), math.sin(cam_yaw), 0))
    side = Vector((-back.y, back.x, 0)) * (1 if P["key_az"] < 0 else -1)
    ro.location = subject_pos + back * 2.2 + side * 1.0 + Vector((0, 0, 1.2))
    _aim(ro, subject_pos + Vector((0, 0, 0.25)))
    ro.visible_camera = False
    objs.append(ro)

    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = P["exposure"]
    return {"preset": P, "objects": objs}


def aerial_haze(preset_name, coll, depth=80.0):
    """Very light volumetric-free depth haze: a mist-coloured world contribution is enough at
    street scale; we tint distant geometry in the compositor instead (see rendering)."""
    return PRESETS[preset_name]["mist"]
