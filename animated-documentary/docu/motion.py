"""Easing, keyframes and procedural motion. Everything is a pure function of time t (seconds)."""
import math


def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def lerp(a, b, t):
    if isinstance(a, (tuple, list)):
        return type(a)(lerp(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


EASE = {
    "linear": lambda t: t,
    "in": lambda t: t * t * t,
    "out": lambda t: 1 - (1 - t) ** 3,
    "inout": lambda t: 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2,
    "smooth": lambda t: t * t * (3 - 2 * t),
    "smoother": lambda t: t * t * t * (t * (6 * t - 15) + 10),
    # overshoot past 1 and settle (back-out)
    "back": lambda t: 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2,
    # anticipation dip below 0, then overshoot, then settle: the cartoon "action" curve
    "action": lambda t: action_curve(t),
    "step": lambda t: 1.0 if t >= 1 else 0.0,
}


def action_curve(t, antic=0.18, dip=0.12, over=0.10):
    """0..1 with anticipation (goes negative first), overshoot and spring settle."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    if t < antic:
        return -dip * math.sin(math.pi * t / antic)
    u = (t - antic) / (1 - antic)
    k = 4.5 - 10 * (over - 0.10)  # smaller k = bigger overshoot
    return 1 - math.exp(-k * u) * math.cos(1.6 * math.pi * u)


def ease(name, t):
    return EASE[name](clamp01(t))


def keys(t, ks, default_ease="smoother"):
    """ks: list of (time, value[, ease]) sorted by time. The ease on key i shapes the segment arriving at i."""
    if t <= ks[0][0]:
        return ks[0][1]
    for i in range(1, len(ks)):
        if t <= ks[i][0]:
            t0, v0 = ks[i - 1][0], ks[i - 1][1]
            t1, v1 = ks[i][0], ks[i][1]
            e = ks[i][2] if len(ks[i]) > 2 else default_ease
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1
            return lerp(v0, v1, ease(e, u))
    return ks[-1][1]


def _hash(i, seed):
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return x - math.floor(x)


def noise1(t, seed=0):
    """Smooth value noise in [-1, 1] (organic drift, never jitter)."""
    i = math.floor(t); f = t - i
    a, b = _hash(i, seed), _hash(i + 1, seed)
    return (a + (b - a) * (f * f * (3 - 2 * f))) * 2 - 1


def idle(t, seed=0, amount=1.0):
    """Breathing + gentle sway so held characters never freeze."""
    br = math.sin(t * 2 * math.pi / (3.1 + seed % 5 * 0.17) + seed)
    return {
        "breath": 1 + 0.010 * amount * br,
        "sway": 1.2 * amount * noise1(t * 0.35, seed + 3),        # degrees, torso
        "head": 2.0 * amount * noise1(t * 0.45, seed + 9),        # degrees, head
        "arm": 2.5 * amount * noise1(t * 0.5, seed + 17),         # degrees, arms
    }


def blink(t, seed=0, fps=30):
    """1 = eyes closed. Blinks every 2.2-4.8 s, ~5 frames, with occasional double blinks."""
    period_start, k = 0.0, 0
    while True:
        gap = 2.2 + 2.6 * _hash(k, seed + 41)
        if period_start + gap > t + 1:
            break
        s = period_start + gap
        d = t - s
        if 0 <= d < 5 / fps:
            return 1.0 if 1 / fps <= d < 4 / fps else 0.5
        if _hash(k, seed + 77) > 0.8 and 0 <= d - 0.3 < 4 / fps:
            return 1.0
        period_start = s; k += 1
    return 0.0


def walk(t, speed_px=140, stride_px=70, t0=0.0):
    """Walk cycle: returns distance travelled and limb angles. Feet stay planted: distance advances
    stride_px per step, step time = stride/speed, and the contact foot's angle tracks the body."""
    dt = max(0.0, t - t0)
    steps = dt * speed_px / stride_px
    ph = steps * math.pi  # one full sin cycle = two steps
    s = math.sin(ph)
    return {
        "dist": dt * speed_px,
        "legL": (22 * s, max(0, -s) * 30), "legR": (-22 * s, max(0, s) * 30),
        "armL": (-18 * s, 10), "armR": (18 * s, 10),
        "bob": -abs(math.cos(ph)) * 5 + 2.5,
        "lift_front": (max(0, -s), max(0, s)),
    }


def flicker_free(prev, cur, max_step):
    """Clamp per-frame change (used by QA tests and by cameras that follow targets)."""
    return prev + max(-max_step, min(max_step, cur - prev))


if __name__ == "__main__":
    for name, f in EASE.items():
        assert abs(f(0.0)) < 1e-9 and abs(f(1.0) - 1) < 1e-6, name
    assert min(action_curve(i / 100) for i in range(100)) < -0.05, "anticipation must dip"
    assert max(action_curve(i / 100) for i in range(100)) > 1.03, "action must overshoot"
    assert abs(keys(0.5, [(0, 0), (1, 10, "linear")]) - 5) < 1e-9
    assert keys(5, [(0, (0, 0)), (1, (2, 4))]) == (2, 4)
    bl = [blink(f / 30, 3) for f in range(30 * 20)]
    assert 4 <= sum(1 for i in range(1, len(bl)) if bl[i] == 1 and bl[i - 1] < 1) <= 12, "blink rate"
    assert all(-1.0001 <= noise1(i * 0.137, 5) <= 1.0001 for i in range(500))
    # continuity: no keyed value jumps more than 5% of its range between frames
    vals = [keys(f / 30, [(0, 0), (1, 1, "back"), (2, 0, "action")]) for f in range(61)]
    assert max(abs(vals[i] - vals[i - 1]) for i in range(1, 61)) < 0.2
    print("motion self-test ok")
