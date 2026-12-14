"""ClipFact Blender core: scene reset, render profiles, painted materials, ink outlines, sky, light rigs, cameras.

Runs inside Blender (blender -b -P ...) or with the bpy module (pip install bpy). Tested on Blender 5.3 with
Cycles (CPU) and written to EEVEE's 5.x API; every version-sensitive call is wrapped so a missing option degrades
to a warning instead of a crash.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

WARN = []


def warn(msg):
    WARN.append(msg)
    print("[cfb] WARN", msg)


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


# ---------------------------------------------------------------------------------------------------- scene
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def set_render(sc, out_cfg: dict, profile: dict, engine: str, frames: tuple[int, int], fps: int):
    r = sc.render
    r.resolution_x, r.resolution_y = out_cfg["width"], out_cfg["height"]
    r.resolution_percentage = max(5, int(round(profile.get("scale", 1.0) * 100)))
    r.fps = fps
    sc.frame_start, sc.frame_end = frames
    r.engine = engine
    r.film_transparent = False
    r.use_motion_blur = bool(profile.get("motion_blur", False))
    if hasattr(r, "motion_blur_shutter"):
        r.motion_blur_shutter = 0.35                     # cartoon shutter: some smear on whips, crisp holds
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 15
    r.use_overwrite = False                              # resumable: existing frames are skipped
    r.use_placeholder = True                             # parallel/second runs skip frames in progress
    if engine == "CYCLES":
        cy = sc.cycles
        cy.samples = int(profile.get("cycles_samples", 64))
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.03
        cy.use_denoising = bool(profile.get("denoise", True))
        for k, v in (("max_bounces", 4), ("diffuse_bounces", 2), ("glossy_bounces", 1), ("transmission_bounces", 2),
                     ("transparent_max_bounces", 12), ("volume_bounces", 0)):
            try:
                setattr(cy, k, v)
            except Exception:
                pass
        dev = profile.get("_cycles_device", "CPU")
        cy.device = "GPU" if dev in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI") else "CPU"
        if cy.device == "GPU":
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                prefs.compute_device_type = dev
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = d.type != "CPU"
            except Exception as e:
                warn(f"GPU device setup failed, using CPU: {e}")
                cy.device = "CPU"
        if profile.get("tile_size"):
            cy.tile_size = int(profile["tile_size"])
    else:
        ee = sc.eevee
        for k, v in (("taa_render_samples", int(profile.get("eevee_samples", 32))), ("use_shadows", True),
                     ("use_raytracing", True), ("shadow_resolution_scale", 1.0)):
            try:
                setattr(ee, k, v)
            except Exception:
                pass
    vs = sc.view_settings
    try:
        # PBR Neutral keeps albedo white ~white (AgX greys near-white heads to luma ~200) and still rolls off highlights
        vs.view_transform = "Khronos PBR Neutral"
        vs.look = "None"
    except Exception:
        try:
            vs.view_transform = "AgX"
            vs.look = "AgX - Punchy"
        except Exception:
            warn("PBR Neutral / AgX not available; using default view transform")
    vs.exposure, vs.gamma = 0.0, 1.0
    if profile.get("ink") in ("freestyle", "both"):
        enable_freestyle(sc, out_cfg["height"] * profile.get("scale", 1.0))


def enable_freestyle(sc, out_h):
    """Line-art pass: silhouettes + creases + material borders, width scaled to output height."""
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = max(1.0, 4.0 * out_h / 1920)   # ~4 px at 1080x1920
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("ink")
    ls.select_by_visibility = True
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_by_collection = True
    col = bpy.data.collections.get("INK") or bpy.data.collections.new("INK")
    ls.collection = col
    lst = ls.linestyle or bpy.data.linestyles.new("CF_Ink")     # Blender 5 leaves a new lineset without a style
    ls.linestyle = lst
    lst.color = hexrgb("#33222a")[:3]                    # same plum ink as the characters, never black
    lst.thickness = 1.0


# ---------------------------------------------------------------------------------------------------- objects
def link(obj, coll_name="WORLD"):
    sc = bpy.context.scene
    coll = bpy.data.collections.get(coll_name)
    if coll is None:
        coll = bpy.data.collections.new(coll_name)
        sc.collection.children.link(coll)
    coll.objects.link(obj)
    if coll_name in ("WORLD", "PROPS"):
        ink = bpy.data.collections.get("INK") or bpy.data.collections.new("INK")
        if obj.name not in ink.objects:
            ink.objects.link(obj)                        # Freestyle draws only collection INK
    return obj


def mesh_object(name, verts, faces, coll="WORLD"):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    return link(ob, coll)


def box(name, size, loc, mat=None, rot=(0, 0, 0), bevel=0.0, coll="WORLD", ink=True):
    """Axis box, base at loc z (not centred), optional bevel so silhouettes catch a highlight."""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2]
    v = [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_object(name, v, f, coll)
    ob.location = loc
    ob.rotation_euler = rot
    if bevel > 0:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width, m.segments, m.limit_method = bevel, 2, "ANGLE"
    if mat:
        ob.data.materials.append(mat)
    if ink:
        add_ink(ob)
    return ob


def _prim_mesh(kind, kw):
    """Primitive mesh via bmesh (bpy.ops.mesh.*_add slows to ~0.7 s per call in a 5k-object scene).
    Defaults match the bpy.ops primitives so existing sizes are unchanged."""
    import bmesh
    bm = bmesh.new()
    if kind in ("cyl", "cone"):
        r1 = kw.get("radius1", kw.get("radius", 1.0))
        r2 = r1 if kind == "cyl" else kw.get("radius2", 0.0)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=kw.get("vertices", 32), radius1=r1, radius2=r2,
                              depth=kw.get("depth", 2.0))
    elif kind == "sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=kw.get("segments", 32), v_segments=kw.get("ring_count", 16), radius=kw.get("radius", 1.0))
    elif kind == "ico":
        bmesh.ops.create_icosphere(bm, subdivisions=kw.get("subdivisions", 2), radius=kw.get("radius", 1.0))
    elif kind == "plane":
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=kw.get("size", 2.0) / 2)
    elif kind == "torus":
        R, r = kw.get("major_radius", 1.0), kw.get("minor_radius", 0.25)
        M_, N_ = kw.get("major_segments", 48), kw.get("minor_segments", 12)
        vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
               for b in (2 * math.pi * j / N_ for j in range(N_))] for a in (2 * math.pi * i / M_ for i in range(M_))]
        for i in range(M_):
            for j in range(N_):
                bm.faces.new((vs[i][j], vs[(i + 1) % M_][j], vs[(i + 1) % M_][(j + 1) % N_], vs[i][(j + 1) % N_]))
    else:
        raise ValueError(kind)
    me = bpy.data.meshes.new(kind)
    bm.to_mesh(me); bm.free()
    return me


def prim(kind, name, loc, scale=(1, 1, 1), mat=None, rot=(0, 0, 0), coll="WORLD", ink=True, **kw):
    ob = link(bpy.data.objects.new(name, _prim_mesh(kind, kw)), coll)
    ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
    if mat:
        ob.data.materials.append(mat)
    if kind in ("sphere", "ico", "cyl", "cone", "torus"):
        for p in ob.data.polygons:
            p.use_smooth = kind != "cyl" or kw.get("vertices", 32) > 12
    if ink:
        add_ink(ob)
    return ob


# ---------------------------------------------------------------------------------------------------- materials
_ATMOS = {"color": (0.7, 0.8, 0.95), "start": 25.0, "end": 260.0, "max": 0.85}


def set_atmosphere(color_hex, start, end, max_amt=0.85):
    _ATMOS.update(color=hexrgb(color_hex)[:3], start=start, end=end, max=max_amt)
    g = bpy.data.node_groups.get("CF_Atmos")
    if g:
        g.nodes["fogcol"].outputs[0].default_value = (*_ATMOS["color"], 1)
        g.nodes["range"].inputs["From Min"].default_value = start
        g.nodes["range"].inputs["From Max"].default_value = end
        g.nodes["range"].inputs["To Max"].default_value = max_amt


def atmos_group():
    """Aerial perspective as a shader group: Shader in -> mixed toward fog emission by camera distance.
    Engine-agnostic (Cycles + EEVEE) and far cheaper than a volume."""
    g = bpy.data.node_groups.get("CF_Atmos")
    if g:
        return g
    g = bpy.data.node_groups.new("CF_Atmos", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    n, l = g.nodes, g.links
    gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    cam = n.new("ShaderNodeCameraData")
    rng = n.new("ShaderNodeMapRange"); rng.name = "range"
    rng.inputs["From Min"].default_value = _ATMOS["start"]
    rng.inputs["From Max"].default_value = _ATMOS["end"]
    rng.inputs["To Min"].default_value = 0.0
    rng.inputs["To Max"].default_value = _ATMOS["max"]
    rng.clamp = True
    em = n.new("ShaderNodeEmission")
    col = n.new("ShaderNodeRGB"); col.name = "fogcol"
    col.outputs[0].default_value = (*_ATMOS["color"], 1)
    mix = n.new("ShaderNodeMixShader")
    l.new(cam.outputs["View Distance"], rng.inputs["Value"])
    l.new(col.outputs[0], em.inputs["Color"])
    l.new(rng.outputs[0], mix.inputs[0])
    l.new(gi.outputs[0], mix.inputs[1])
    l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], go.inputs[0])
    return g


def _finish(mat, shader_out, nodes, links):
    out = nodes.get("Material Output") or nodes.new("ShaderNodeOutputMaterial")
    grp = nodes.new("ShaderNodeGroup"); grp.node_tree = atmos_group()
    links.new(shader_out, grp.inputs[0])
    links.new(grp.outputs[0], out.inputs["Surface"])
    return mat


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None, None
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    return m, nt.nodes, nt.links


TEX_DIR = Path(__file__).resolve().parents[5] / "assets" / "textures"     # fetch_textures.py (Poly Haven CC0)
_TEX = {}


def tex_set(tid):
    """Manifest entry of a downloaded texture set, or None (then the procedural paint is used)."""
    if "_man" not in _TEX:
        p = TEX_DIR / "manifest.json"
        _TEX["_man"] = json.loads(p.read_text()) if p.exists() else {}
    e = _TEX["_man"].get(tid)
    if e and all((TEX_DIR / f).exists() for f in e["maps"].values()):
        return e
    if ("miss", tid) not in _TEX:
        _TEX[("miss", tid)] = True
        warn(f"texture {tid!r} not downloaded (scripts/production/fetch_textures.py): procedural paint instead")
    return None


def _tex_mean(im):
    """Mean linear RGB of an image: tint / mean keeps a palette colour's brightness on a photo texture."""
    if "cf_mean" not in im:
        import numpy as np
        a = np.empty(len(im.pixels), dtype=np.float32)
        im.pixels.foreach_get(a)
        rgb = a.reshape(-1, 4)[::31, :3]
        lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        im["cf_mean"] = [float(v) for v in lin.mean(0)]
    return list(im["cf_mean"])


def _tex_nodes(n, l, tc, T, color, tint, size, coords):
    """Box-projected photo texture (no UVs needed): colour (optionally re-tinted to the palette colour), roughness, height."""
    mp = n.new("ShaderNodeMapping")
    if coords == "world":
        geo = n.new("ShaderNodeNewGeometry"); l.new(geo.outputs["Position"], mp.inputs["Vector"])
    else:
        l.new(tc.outputs["Object"], mp.inputs["Vector"])
    k = 1.0 / (size or T["size_m"])
    mp.inputs["Scale"].default_value = (k, k, k)
    out = {}
    for kind in ("diff", "rough", "disp"):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(TEX_DIR / T["maps"][kind]), check_existing=True)
        if kind != "diff":
            t.image.colorspace_settings.name = "Non-Color"
        t.projection, t.projection_blend = "BOX", 0.3
        l.new(mp.outputs[0], t.inputs["Vector"])
        out[kind] = t.outputs["Color"]
    if tint > 0:                                         # photo detail, palette colour: grey * colour / mean, blended by tint
        mean = _tex_mean(bpy.data.images.load(str(TEX_DIR / T["maps"]["diff"]), check_existing=True))
        lum = max(0.02, 0.2126 * mean[0] + 0.7152 * mean[1] + 0.0722 * mean[2])
        bw = n.new("ShaderNodeRGBToBW"); l.new(out["diff"], bw.inputs[0])
        g = n.new("ShaderNodeMix"); g.data_type = "RGBA"; g.blend_type = "MULTIPLY"; g.inputs["Factor"].default_value = 1.0
        l.new(bw.outputs[0], g.inputs["A"])
        g.inputs["B"].default_value = tuple(c / lum for c in hexrgb(color)[:3]) + (1.0,)
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = tint
        l.new(out["diff"], mx.inputs["A"]); l.new(g.outputs["Result"], mx.inputs["B"])
        out["diff"] = mx.outputs["Result"]
    return out


def mat_paint(name, color, var=0.10, scale=2.5, rough=0.85, grime=0.25, pattern=None, color2=None, emit=0.0, base_grime=0.0,
              tex=None, tint=1.0, tex_size=None, coords="object", bump=0.6):
    """Hand-painted stylised surface: low-frequency colour wobble, brush-stroke noise, crease/grime darkening (AO),
    optional brick/plank/cobble pattern. Never a flat plastic colour.
    tex: a photo texture set id (fetch_textures.py) box-projected instead of the flat colour + pattern; tint 0..1 re-colours
    it to `color` (1 = painted surface in the palette colour, 0 = the photo's own colour); tex_size = metres per tile."""
    m, n, l = new_mat(name)
    if n is None:
        return m
    T = tex_set(tex) if tex else None
    tc = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3.0
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.3, 0.7
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 1 - var, 1 + var
    l.new(noise.outputs["Fac"], ramp.inputs["Value"])
    base = n.new("ShaderNodeRGB"); base.outputs[0].default_value = hexrgb(color)
    mul = n.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    TX = _tex_nodes(n, l, tc, T, color, tint, tex_size, coords) if T else None
    l.new(TX["diff"] if TX else base.outputs[0], mul.inputs["A"])
    val2rgb = n.new("ShaderNodeCombineColor")
    for i in range(3):
        l.new(ramp.outputs[0], val2rgb.inputs[i])
    l.new(val2rgb.outputs[0], mul.inputs["B"])
    col_out = mul.outputs["Result"]
    if pattern and not TX:
        col_out = _pattern(n, l, tc, pattern, col_out, hexrgb(color2 or "#2a2024"))
    if base_grime > 0:                                   # weathering: darker, dirtier toward the ground (object z 0 -> base_grime m)
        sz = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sz.inputs[0])
        mr0 = n.new("ShaderNodeMapRange")
        mr0.inputs["From Min"].default_value, mr0.inputs["From Max"].default_value = 0.0, base_grime
        mr0.inputs["To Min"].default_value, mr0.inputs["To Max"].default_value = 0.55, 0.0
        l.new(sz.outputs["Z"], mr0.inputs["Value"])
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
        l.new(tc.outputs["Object"], nz.inputs["Vector"])
        mm = n.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
        l.new(mr0.outputs[0], mm.inputs[0]); l.new(nz.outputs["Fac"], mm.inputs[1])
        dm = n.new("ShaderNodeMix"); dm.data_type = "RGBA"; dm.blend_type = "MULTIPLY"
        l.new(mm.outputs[0], dm.inputs["Factor"]); l.new(col_out, dm.inputs["A"])
        dm.inputs["B"].default_value = (0.45, 0.42, 0.38, 1)
        col_out = dm.outputs["Result"]
    col_flat = col_out                                   # bump from paint, not from AO (AO per bump tap is slow)
    if grime > 0:
        ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.35; ao.samples = 4   # default 16 rays: the main CPU cost
        g2 = n.new("ShaderNodeMix"); g2.data_type = "RGBA"; g2.blend_type = "MULTIPLY"
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = grime, 0.0
        l.new(ao.outputs["AO"], mr.inputs["Value"])
        l.new(mr.outputs[0], g2.inputs["Factor"])
        l.new(col_out, g2.inputs["A"])
        g2.inputs["B"].default_value = (0.45, 0.43, 0.42, 1)        # creases darken in the surface's own hue
        col_out = g2.outputs["Result"]
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    rr = n.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = max(0.05, rough - 0.15), min(1.0, rough + 0.08)
    l.new((TX["rough"] if TX else noise.outputs["Fac"]), rr.inputs["Value"]); l.new(rr.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.3
    bmp = n.new("ShaderNodeBump")
    if TX:                                               # real height map: mortar joints, cracks, grain catch the light
        bmp.inputs["Strength"].default_value = bump; bmp.inputs["Distance"].default_value = 0.03
        l.new(TX["disp"], bmp.inputs["Height"])
    else:
        bmp.inputs["Strength"].default_value = 0.35; bmp.inputs["Distance"].default_value = 0.02
        bw = n.new("ShaderNodeRGBToBW"); l.new(col_flat, bw.inputs[0]); l.new(bw.outputs[0], bmp.inputs["Height"])
    l.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    l.new(col_out, bsdf.inputs["Base Color"])
    if emit > 0:
        l.new(col_out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return _finish(m, bsdf.outputs[0], n, l)


def _pattern(n, l, tc, pattern, col_in, seam_col):
    """Brick, plank, cobble or shingle seams painted in as dark tints (no real geometry, no UVs needed)."""
    kind, sc = (pattern.split(":") + ["1"])[:2]
    sc = float(sc)
    mapping = n.new("ShaderNodeMapping")
    l.new(tc.outputs["Object"], mapping.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    l.new(col_in, mix.inputs["A"])
    mix.inputs["B"].default_value = seam_col
    if kind in ("brick", "slab"):
        b = n.new("ShaderNodeTexBrick")
        b.inputs["Mortar"].default_value = (0, 0, 0, 1)
        if kind == "slab":                               # square paving slabs on the ground plane, sc = slab size in m
            b.offset = 0.5
            b.inputs["Scale"].default_value = 1.0 / sc
            b.inputs["Brick Width"].default_value, b.inputs["Row Height"].default_value = 1.0, 1.0
            b.inputs["Mortar Size"].default_value, b.inputs["Mortar Smooth"].default_value = 0.022, 0.3
            b.inputs["Color1"].default_value = (1, 1, 1, 1); b.inputs["Color2"].default_value = (0.78, 0.77, 0.75, 1)
            l.new(mapping.outputs[0], b.inputs["Vector"])
        else:
            b.inputs["Scale"].default_value = 4.0 * sc
            b.inputs["Mortar Size"].default_value = 0.018
            b.inputs["Color1"].default_value = (1, 1, 1, 1); b.inputs["Color2"].default_value = (0.86, 0.86, 0.86, 1)
            # project on x+y so both wall orientations get bricks
            sep = n.new("ShaderNodeSeparateXYZ"); comb = n.new("ShaderNodeCombineXYZ"); add = n.new("ShaderNodeMath")
            l.new(mapping.outputs[0], sep.inputs[0]); l.new(sep.outputs["X"], add.inputs[0]); l.new(sep.outputs["Y"], add.inputs[1])
            l.new(add.outputs[0], comb.inputs["X"]); l.new(sep.outputs["Z"], comb.inputs["Y"])
            l.new(comb.outputs[0], b.inputs["Vector"])
        inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        l.new(b.outputs["Fac"], inv.inputs[1])
        mulc = n.new("ShaderNodeMix"); mulc.data_type = "RGBA"; mulc.blend_type = "MULTIPLY"; mulc.inputs["Factor"].default_value = 1
        l.new(col_in, mulc.inputs["A"]); l.new(b.outputs["Color"], mulc.inputs["B"])
        l.new(mulc.outputs["Result"], mix.inputs["A"])
        l.new(b.outputs["Fac"], mix.inputs["Factor"])
        return mix.outputs["Result"]
    if kind == "stripe":                                 # vertical wallpaper stripes on x+y (both wall orientations)
        sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
        add = n.new("ShaderNodeMath"); l.new(sep.outputs["X"], add.inputs[0]); l.new(sep.outputs["Y"], add.inputs[1])
        mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 6.0 * sc
        l.new(add.outputs[0], mul.inputs[0])
        sin = n.new("ShaderNodeMath"); sin.operation = "SINE"; l.new(mul.outputs[0], sin.inputs[0])
        gt = n.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.2
        l.new(sin.outputs[0], gt.inputs[0])
        l.new(gt.outputs[0], mix.inputs["Factor"])
        return mix.outputs["Result"]
    vor = n.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = {"cobble": 2.2, "plank": 1.0, "shingle": 3.0, "tile": 1.6}.get(kind, 2.0) * sc
    if kind in ("plank", "shingle"):
        mapping.inputs["Scale"].default_value = (0.25, 3.0, 1.0) if kind == "plank" else (1.0, 1.0, 2.2)
    l.new(mapping.outputs[0], vor.inputs["Vector"])
    edge = n.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.0, 0.06
    edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 0.85, 0.0
    l.new(vor.outputs["Distance"], edge.inputs["Value"])
    l.new(edge.outputs[0], mix.inputs["Factor"])
    return mix.outputs["Result"]


def mat_emit(name, color, strength=3.0):
    m, n, l = new_mat(name)
    if n is None:
        return m
    e = n.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = hexrgb(color); e.inputs["Strength"].default_value = strength
    return _finish(m, e.outputs[0], n, l)


def mat_glass(name, tint="#9cc7e0", clear=False):
    """Dark reflective pane (a room behind it), or clear=True: see-through shop glass (give it visible_shadow=False)."""
    m, n, l = new_mat(name)
    if n is None:
        return m
    b = n.new("ShaderNodeBsdfPrincipled")
    c = hexrgb(tint)
    if clear:
        b.inputs["Base Color"].default_value = c
        b.inputs["Transmission Weight"].default_value = 1.0
        b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value = 0.02, 1.05
        return _finish(m, b.outputs[0], n, l)
    # a room behind the pane: lighter low (floor bounce), dark at the top (ceiling), soft blotches (furniture, curtains)
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sep.inputs[0])
    grad = n.new("ShaderNodeMapRange"); l.new(sep.outputs["Z"], grad.inputs["Value"])
    grad.inputs["To Min"].default_value, grad.inputs["To Max"].default_value = 0.42, 0.14
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; l.new(tc.outputs["Generated"], nz.inputs["Vector"])
    blot = n.new("ShaderNodeMapRange"); l.new(nz.outputs["Fac"], blot.inputs["Value"])
    blot.inputs["To Min"].default_value, blot.inputs["To Max"].default_value = 0.6, 1.35
    k = n.new("ShaderNodeMath"); k.operation = "MULTIPLY"; l.new(grad.outputs[0], k.inputs[0]); l.new(blot.outputs[0], k.inputs[1])
    tint_ = n.new("ShaderNodeMix"); tint_.data_type = "RGBA"; tint_.blend_type = "MULTIPLY"; tint_.inputs["Factor"].default_value = 1.0
    tint_.inputs["A"].default_value = (c[0], c[1], c[2], 1); l.new(k.outputs[0], tint_.inputs["B"])
    l.new(tint_.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.05     # real glass: crisp reflections of sky and the street opposite
    b.inputs["Specular IOR Level"].default_value = 0.5
    return _finish(m, b.outputs[0], n, l)


def mat_ink():
    """Inverted-hull outline: shows only the hull's back faces (the rim around a silhouette)."""
    m = bpy.data.materials.get("CF_Ink")
    if m:
        return m
    m, n, l = new_mat("CF_Ink")
    geo = n.new("ShaderNodeNewGeometry")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.006, 0.005, 0.007, 1); em.inputs["Strength"].default_value = 1
    mix = n.new("ShaderNodeMixShader")
    l.new(geo.outputs["Backfacing"], mix.inputs[0])
    l.new(em.outputs[0], mix.inputs[1])        # hull faces whose flipped normal faces the camera = the rim -> ink
    l.new(tr.outputs[0], mix.inputs[2])        # the hull's outer skin (seen from behind) -> invisible
    out = n.get("Material Output") or n.new("ShaderNodeOutputMaterial")
    l.new(mix.outputs[0], out.inputs["Surface"])
    try:
        m.use_backface_culling = False             # the rim IS the back faces: culling hid all ink in EEVEE
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    return m


INK_WIDTH = 0.022
INK = {"mode": "none"}        # none | hull | freestyle | both  (set from the render profile / environment spec)


def add_ink(ob, width=None):
    """Inverted-hull ink: constant world width, so lines thin naturally with distance (5 px near -> 3 px far).
    OFF by default: 3 of the 5 reference videos have no ink on 3D sets (painted look); turn on per set style."""
    if ob.type != "MESH" or INK["mode"] not in ("hull", "both"):
        return
    if not any(mm and mm.name == "CF_Ink" for mm in ob.data.materials):
        ob.data.materials.append(mat_ink())
    idx = [i for i, mm in enumerate(ob.data.materials) if mm and mm.name == "CF_Ink"][0]
    s = ob.modifiers.new("ink", "SOLIDIFY")
    s.thickness = (width or INK_WIDTH) / max(1e-4, min(ob.scale))
    s.offset = 1.0
    s.use_flip_normals = False                 # verified in a Cycles test render: True turns the whole hull black
    s.use_rim = False
    s.material_offset = idx
    s.use_quality_normals = True


# ---------------------------------------------------------------------------------------------------- sky + light
LIGHTS = {
    # sun_el = elevation deg, sun_az_rel = azimuth relative to the camera's view direction (deg, + = from the right)
    # tint: unused since characters went 3D (kept so older plans still load)
    "day":    dict(sky_top="#4a8ae6", sky_hor="#e6ecf2", sun="#fff0da", sun_str=4.8, sun_el=38, sun_az_rel=-55,
                   fill="#eef0f2", fill_str=0.45, rim_str=0.0, fog="#dfe3ea", fog_start=30, fog_end=320, world_str=1.0,
                   tint="#fff6ee"),
    "golden": dict(sky_top="#ffb877", sky_hor="#ffd59a", sun="#ffb36b", sun_str=4.8, sun_el=7, sun_az_rel=155,
                   fill="#9a8c9a", fill_str=0.5, rim_str=2.0, fog="#ffcf98", fog_start=20, fog_end=260, world_str=0.75,
                   tint="#ffd9b0"),
    "night":  dict(sky_top="#0b1430", sky_hor="#24365e", sun="#9fb4ff", sun_str=0.7, sun_el=40, sun_az_rel=-30,
                   fill="#3b4c8f", fill_str=0.6, rim_str=0.8, fog="#1d2b4f", fog_start=15, fog_end=180, world_str=0.6,
                   tint="#9aa6e0"),
    "interior": dict(sky_top="#d8c9b0", sky_hor="#f4e6cc", sun="#ffcf8a", sun_str=3.2, sun_el=35, sun_az_rel=-70,
                     fill="#d4dae0", fill_str=0.6, rim_str=0.6, fog="#f4e6cc", fog_start=60, fog_end=400, world_str=0.5,
                     tint="#ffe9cf"),
    # refs v001: lantern-lit timber interiors, warm brown shadows, dark world; kits add warm point lights
    "lantern": dict(sky_top="#2a1a10", sky_hor="#4a2e1a", sun="#ffb96b", sun_str=1.8, sun_el=55, sun_az_rel=-60,
                    fill="#8a5a3a", fill_str=0.7, rim_str=0.8, fog="#5a3820", fog_start=8, fog_end=60, world_str=0.6,
                    tint="#ffd2a0"),
    "storm": dict(sky_top="#3c4658", sky_hor="#8a93a3", sun="#c9d2e6", sun_str=1.4, sun_el=50, sun_az_rel=-40,
                  fill="#6c7fd8", fill_str=0.8, rim_str=0.0, fog="#8f98a8", fog_start=10, fog_end=140, world_str=0.7,
                  tint="#dfe4ef"),
}


def sky(preset: str):
    L = LIGHTS[preset]
    w = bpy.data.worlds.new("CF_Sky")
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    n, l = w.node_tree.nodes, w.node_tree.links
    for nd in list(n):
        n.remove(nd)
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Generated"], sep.inputs[0])
    rmp = n.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[0].color = 0.0, hexrgb(L["sky_hor"])
    rmp.color_ramp.elements[1].position, rmp.color_ramp.elements[1].color = 0.45, hexrgb(L["sky_top"])
    l.new(sep.outputs["Z"], rmp.inputs["Fac"])
    bg = n.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = L["world_str"]
    amb = n.new("ShaderNodeHueSaturation"); amb.inputs["Saturation"].default_value = 0.3      # ambient light: sky hue, not sky blue
    l.new(rmp.outputs["Color"], amb.inputs["Color"])
    lp = n.new("ShaderNodeLightPath"); pick = n.new("ShaderNodeMix"); pick.data_type = "RGBA"
    l.new(lp.outputs["Is Camera Ray"], pick.inputs["Factor"])
    l.new(amb.outputs["Color"], pick.inputs["A"]); l.new(rmp.outputs["Color"], pick.inputs["B"])
    l.new(pick.outputs["Result"], bg.inputs["Color"])
    out = n.new("ShaderNodeOutputWorld")
    l.new(bg.outputs[0], out.inputs["Surface"])
    set_atmosphere(L["fog"], L["fog_start"], L["fog_end"])
    return w


def light_rig(preset: str, cam_yaw_deg: float, target=(0, 0, 1.0)):
    """Key sun (camera-relative so every shot is lit from a flattering side), cool fill opposite, optional rim."""
    L = LIGHTS[preset]
    objs = []
    az = math.radians(cam_yaw_deg + L["sun_az_rel"])
    el = math.radians(L["sun_el"])
    sun = bpy.data.lights.new("CF_Key", "SUN")
    sun.energy, sun.color, sun.angle = L["sun_str"], hexrgb(L["sun"])[:3], math.radians(2.5)
    o = bpy.data.objects.new("CF_Key", sun)
    d = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))   # direction TO the sun
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    objs.append(link(o, "LIGHTS"))
    fill = bpy.data.lights.new("CF_Fill", "SUN")
    fill.energy, fill.color, fill.angle = L["fill_str"], hexrgb(L["fill"])[:3], math.radians(30)
    fo = bpy.data.objects.new("CF_Fill", fill)
    fd = Vector((-d.x, -d.y, 0.6)).normalized()
    fo.rotation_euler = fd.to_track_quat("Z", "Y").to_euler()
    fill.use_shadow = False
    objs.append(link(fo, "LIGHTS"))
    if L["rim_str"] > 0:
        rim = bpy.data.lights.new("CF_Rim", "SUN")
        rim.energy, rim.color, rim.angle = L["rim_str"], hexrgb(L["sun"])[:3], math.radians(5)
        rim.use_shadow = False
        ro = bpy.data.objects.new("CF_Rim", rim)
        rd = Vector((-math.sin(math.radians(cam_yaw_deg)), math.cos(math.radians(cam_yaw_deg)), 0.35)).normalized()
        ro.rotation_euler = rd.to_track_quat("Z", "Y").to_euler()
        objs.append(link(ro, "LIGHTS"))
    return objs


def point_light(name, loc, color, power, radius=0.25):
    pl = bpy.data.lights.new(name, "POINT")
    pl.energy, pl.color, pl.shadow_soft_size = power, hexrgb(color)[:3], radius
    o = bpy.data.objects.new(name, pl)
    o.location = loc
    return link(o, "LIGHTS")


# ---------------------------------------------------------------------------------------------------- camera
def smoother(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t, p=3.0):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** p


def look_rot(pos, look, roll_deg=0.0):
    d = (Vector(look) - Vector(pos)).normalized()
    q = d.to_track_quat("-Z", "Y")
    e = q.to_euler()
    if roll_deg:
        e = (q @ Euler((0, 0, math.radians(roll_deg))).to_quaternion()).to_euler()
    return e


def camera(name="CF_Cam", lens=35.0, sensor=36.0):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_fit, cd.sensor_width, cd.sensor_height = lens, "VERTICAL", sensor, sensor   # vertical fit: lens behaves the same in 9:16
    cd.clip_start, cd.clip_end = 0.05, 2000
    ob = bpy.data.objects.new(name, cd)
    link(ob, "CAMERA")
    bpy.context.scene.camera = ob
    return ob


def ease_back(t, s=1.15):
    """Cubic in-out with a small overshoot (refs: 3-5 frame settle past the mark)."""
    if t < 0.5:
        return 4 * t * t * t
    u = 2 * t - 2
    return 1 + u * u * ((s + 1) * u + s) / 2


def bake_camera(cam, keys: list, frames: tuple[int, int], creep=0.0025, kicks=(), dof=None, ease="smoother",
                wobble=0.0, seed=0):
    """keys: [{f, pos, look, lens?, roll?}] in shot-local frames. Between keys: smootherstep (or ease-out burst).
    Every hold creeps a slow push-in (no dead-static frames); kicks = [(frame, strength)] flip-shakes over 7 frames."""
    f0, f1 = frames
    keys = sorted(keys, key=lambda k: k["f"])
    cd = cam.data
    for f in range(f0, f1 + 1):
        lf = f - f0
        a = keys[0]
        b = keys[-1]
        for i in range(len(keys) - 1):
            if keys[i]["f"] <= lf <= keys[i + 1]["f"]:
                a, b = keys[i], keys[i + 1]
                break
        if lf <= keys[0]["f"]:
            a = b = keys[0]
        span = max(1, b["f"] - a["f"])
        t = (lf - a["f"]) / span if a is not b else 0.0
        t = ease_back(t) if b.get("ease") == "back" else ease_out(t) if ease == "burst" else smoother(t)
        pa, pb = Vector(a["pos"]), Vector(b["pos"])
        la, lb = Vector(a["look"]), Vector(b["look"])
        pos, look = pa.lerp(pb, t), la.lerp(lb, t)
        lens = a.get("lens", 35) + (b.get("lens", a.get("lens", 35)) - a.get("lens", 35)) * t
        roll = a.get("roll", 0) + (b.get("roll", a.get("roll", 0)) - a.get("roll", 0)) * t
        # creep: dolly gently toward the look point the whole shot (reads as life, never as a move)
        pos = pos.lerp(look, min(0.5, creep * lf))
        for kf, ks in kicks:
            k = lf - kf
            if 0 <= k < 7:
                amp = ks * (1 - k / 7) * (1 if k % 2 == 0 else -1)
                pos = pos + Vector((amp * 0.04, 0, amp * 0.03))
                roll += amp * 1.2
        cam.location = pos
        cam.rotation_euler = look_rot(pos, look, roll)
        if wobble:                                         # soft handheld: ~0.3-0.6 deg, 60-90 frame periods
            ph = [(seed >> (4 * i)) % 628 / 100 for i in range(6)]
            w = math.radians(wobble)
            cam.rotation_euler.x += w * 0.6 * (math.sin(lf * 2 * math.pi / 83 + ph[0]) + 0.4 * math.sin(lf * 2 * math.pi / 37 + ph[1]))
            cam.rotation_euler.z += w * 0.6 * (math.sin(lf * 2 * math.pi / 71 + ph[2]) + 0.4 * math.sin(lf * 2 * math.pi / 29 + ph[3]))
            cam.rotation_euler.y += w * 0.3 * math.sin(lf * 2 * math.pi / 97 + ph[4])
        cd.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cd.keyframe_insert("lens", frame=f)
        if dof:
            dist = (look - pos).length if dof.get("focus") is None else (Vector(dof["focus"]) - pos).length
            cd.dof.use_dof = True
            cd.dof.focus_distance = dist
            cd.dof.aperture_fstop = dof.get("fstop", 2.8)
            cd.dof.keyframe_insert("focus_distance", frame=f)
    try:
        for fc in cam.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    except Exception:
        pass                                              # 5.x layered actions: per-frame keys make this moot


# ---------------------------------------------------------------------------------------------------- utils
def seeded(seed):
    return random.Random(seed)


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
