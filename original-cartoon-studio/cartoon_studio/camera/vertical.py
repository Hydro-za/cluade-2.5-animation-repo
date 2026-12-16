"""9:16 camera (bpy): framing from shot size, angle and subject; motivated moves; focus;
and a safe-area check that every build runs.

Conventions (see WORLD_BIBLE):
- Sensor fit is VERTICAL with a 36 mm sensor height, so `lens` sets the vertical view.
- Shot size sets lens + how much of the subject's height the frame covers.
- The subject's eye line sits on the upper third (EYE_LINE from the top); the bottom
  SUBTITLE_ZONE of the frame is kept for captions, so faces and key props stay above it.
- Default azimuth is a 3/4 view, 25 deg off the subject's facing direction.
"""
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from ..assets.registry import ANGLES, SHOT_SIZES

SENSOR_H = 36.0
EYE_LINE = 0.36          # eyes this far from the top of frame
SAFE_X = (0.08, 0.92)    # horizontal safe area
SAFE_TOP = 0.06          # nothing essential above this
SUBTITLE_ZONE = (0.70, 0.86)  # from the top: caption band
F_STOP = {"establishing": 11, "wide": 8, "medium_wide": 5.6, "medium": 4, "medium_close": 3.2,
          "close_up": 2.8, "extreme_close_up": 2.8, "insert": 2.8}
MOVES = {  # movement -> (distance scale start, end, yaw deg start, end, lateral m start, end, rise m start, end)
    "locked": (1, 1, 0, 0, 0, 0, 0, 0),
    "slow_push_in": (1.12, 1.0, 0, 0, 0, 0, 0, 0),
    "push_in": (1.35, 1.0, 0, 0, 0, 0, 0, 0),
    "pull_out": (1.0, 1.35, 0, 0, 0, 0, 0, 0),
    "pan_left": (1, 1, 0, 0, 0, 0, 0, 0),     # handled as target sweep below
    "pan_right": (1, 1, 0, 0, 0, 0, 0, 0),
    "truck_left": (1, 1, 0, 0, 0.45, -0.45, 0, 0),
    "truck_right": (1, 1, 0, 0, -0.45, 0.45, 0, 0),
    "orbit_left": (1, 1, -14, 14, 0, 0, 0, 0),
    "orbit_right": (1, 1, 14, -14, 0, 0, 0, 0),
    "reveal_up": (1.05, 1.0, 0, 0, 0, 0, -0.6, 0),
    "follow": (1, 1, 0, 0, 0, 0, 0, 0),
    "push_in_fast": (1.45, 1.0, 0, 0, 0, 0, 0, 0),      # eased over the first 40% of the shot
    "arc_left": (1.08, 1.0, -30, 8, 0, 0, 0, 0),
    "arc_right": (1.08, 1.0, 30, -8, 0, 0, 0, 0),
    "crane_up": (1.08, 1.0, 0, 0, 0, 0, -0.55, 0.45),
    "crane_down": (1.0, 1.08, 0, 0, 0, 0, 0.7, -0.1),
    "dolly_zoom": (1.8, 1.0, 0, 0, 0, 0, 0, 0),          # lens tracks distance: subject size holds
}
FAST = ("push_in_fast",)


def ease(t):
    """Ease-in-out (cubic): camera moves start and land softly."""
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def frame_params(size, lens=None):
    f, h = SHOT_SIZES[size]
    lens = lens or f
    dist = h * lens / SENSOR_H
    return lens, h, dist


def build(name, coll, spec, subject_eye, subject_facing_deg, n_frames, follow=None, centred=False):
    """Create and animate the shot camera.

    spec: manifest camera dict (size, angle, movement, optional lens, azimuth, lateral, height_offset)
    subject_eye: world position of the subject's eyes (or a prop centre for inserts)
    follow: optional callable frame -> Vector, the subject's eye position per frame
    centred: frame the subject at mid-height (props) instead of on the eye line (characters)
    """
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit, cd.sensor_height = "VERTICAL", SENSOR_H
    cam = bpy.data.objects.new(name, cd)
    coll.objects.link(cam)
    bpy.context.scene.camera = cam
    lens, h, dist = frame_params(spec["size"], spec.get("lens"))
    if "frame_h" in spec:  # explicit frame height in metres (big subjects: a whole airliner)
        h = spec["frame_h"]
        dist = h * lens / SENSOR_H
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.05, 400
    pitch = math.radians(ANGLES[spec["angle"]])  # +: camera above looking down
    az = math.radians(subject_facing_deg + spec.get("azimuth", 25))
    start_d, end_d, y0, y1, l0, l1, r0, r1 = MOVES[spec["movement"]]
    pan = {"pan_left": (0.5, -0.5), "pan_right": (-0.5, 0.5)}.get(spec["movement"], (0, 0))

    focus = bpy.data.objects.new(name + "_focus", None)
    coll.objects.link(focus)
    cd.dof.use_dof = True
    cd.dof.focus_object = focus
    cd.dof.aperture_fstop = spec.get("fstop", F_STOP[spec["size"]])

    mv = spec["movement"]
    punch = spec.get("punch_in")     # frame of a story hit: quick 20% push that holds
    shake = spec.get("handheld", 0.0)  # degrees of handheld drift (0 = tripod)
    per_frame = mv in ("follow", "dolly_zoom") or follow or punch is not None or shake
    step = 1 if per_frame else max(1, n_frames - 1)
    keys = sorted(set(list(range(0, n_frames, step)) + [n_frames - 1]))
    for fr in keys:
        u = fr / max(1, n_frames - 1)
        t = ease(min(1.0, u / 0.4)) if mv in FAST else ease(u)
        eye = Vector(follow(fr)) if follow else Vector(subject_eye)
        k = start_d + (end_d - start_d) * t
        if punch is not None:
            k *= 1 - 0.2 * ease((fr - punch) / 5.0)
        d = dist * k
        if mv == "dolly_zoom":
            cd.lens = lens * k  # frame height at the subject stays constant
            cd.keyframe_insert("lens", frame=fr + 1)
        yaw = az + math.radians(y0 + (y1 - y0) * t)
        # facing direction vector of the subject = where the camera sits
        out = Vector((math.sin(yaw), -math.cos(yaw), 0))
        # 'lateral' (m, camera-right) centres a two-shot instead of the subject alone
        lat = Vector((math.cos(yaw), math.sin(yaw), 0)) * (l0 + (l1 - l0) * t + spec.get("lateral", 0.0))
        # aim point: eyes on the upper third -> aim below the eyes by (0.5 - EYE_LINE) of frame height
        frame_h = h if mv == "dolly_zoom" else h * d / dist
        aim = eye - Vector((0, 0, (0.0 if centred else 0.5 - EYE_LINE) * frame_h)) + lat
        aim += Vector((math.cos(yaw), math.sin(yaw), 0)) * (pan[0] + (pan[1] - pan[0]) * t) * frame_h * 0.4
        pos = aim + out * d * math.cos(pitch) + Vector((0, 0, d * math.sin(pitch) + r0 + (r1 - r0) * t))
        pos.z = max(0.25, pos.z)
        cam.location = pos
        cam.rotation_euler = (aim - pos).to_track_quat("-Z", "Y").to_euler()
        if shake:
            ph = fr / 30.0
            cam.rotation_euler.x += math.radians(shake * (0.6 * math.sin(2.1 * ph) + 0.4 * math.sin(5.3 * ph + 1)))
            cam.rotation_euler.z += math.radians(shake * (0.5 * math.sin(1.7 * ph + 2) + 0.3 * math.sin(4.1 * ph)))
        focus.location = eye
        for ob, paths in ((cam, ("location", "rotation_euler")), (focus, ("location",))):
            for p in paths:
                ob.keyframe_insert(p, frame=fr + 1)
    return cam


def check_framing(cam, points, frame):
    """Warnings for named world points outside the 9:16 safe area at a frame.

    points: {'hero.face': Vector, ...}. Faces must sit above the subtitle band."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    warn = []
    for name, p in points.items():
        v = world_to_camera_view(sc, cam, Vector(p))
        x, y_top = v.x, 1 - v.y
        if v.z <= 0:
            warn.append(f"f{frame} {name}: behind camera")
        elif not (SAFE_X[0] <= x <= SAFE_X[1]) or y_top < SAFE_TOP:
            warn.append(f"f{frame} {name}: outside safe area (x={x:.2f}, y={y_top:.2f} from top)")
        elif name.endswith(".face") and y_top > SUBTITLE_ZONE[0]:
            warn.append(f"f{frame} {name}: face in the subtitle band (y={y_top:.2f} from top)")
    return warn
