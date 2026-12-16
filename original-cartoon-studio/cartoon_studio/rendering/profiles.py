"""Render profiles. The settings used are written into each shot's render.json, so a
final is never silently rendered at preview quality.

Measured on the cloud dev box (4-core Xeon, no GPU, Blender 5.3.1): a simple
1080x1920 frame is ~27 s in Cycles CPU at 32 spp vs ~35 s in EEVEE on software GL,
so every profile uses Cycles there. On a machine with a GPU, set engine per profile.
"""
PROFILES = {
    # Motion check: quarter resolution, very low samples; judge timing and acting, not looks.
    "animatic": {"engine": "CYCLES", "scale": 25, "samples": 6, "denoise": True,
                 "motion_blur": False, "label": "ANIMATIC (quarter-res, motion only)"},
    # Fast blocking/animation review: half resolution, low samples, denoised.
    "preview": {"engine": "CYCLES", "scale": 50, "samples": 16, "denoise": True,
                "motion_blur": False, "label": "PREVIEW (half-res, not final)"},
    # Representative frames for look approval at full resolution.
    "lookdev": {"engine": "CYCLES", "scale": 100, "samples": 64, "denoise": True,
                "motion_blur": False, "label": "LOOKDEV"},
    # Delivery: full 1080x1920, 30 fps.
    "final": {"engine": "CYCLES", "scale": 100, "samples": 96, "denoise": True,
              "motion_blur": True, "label": "FINAL"},
    # Delivery on the 4-core CPU box: full 1080x1920, fewer samples; the flat toon look
    # denoises cleanly with OIDN. Motion blur off (doubles time, smears the ink lines).
    # Bounces (max, diffuse, glossy, transmission) trimmed: ~20% faster, slightly deeper shadows.
    "final_cpu": {"engine": "CYCLES", "scale": 100, "samples": 6, "denoise": True, "bounces": (4, 2, 1, 4),
                  "motion_blur": False, "label": "FINAL (CPU)"},
}


def get(name):
    if name not in PROFILES:
        raise SystemExit(f"unknown profile {name!r} (have: {', '.join(PROFILES)})")
    return dict(PROFILES[name], name=name)
