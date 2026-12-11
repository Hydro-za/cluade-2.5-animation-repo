"""Load a storyboard JSON and resolve every time anchor against the narration's word timings.

Time anchors (anywhere a time is accepted):
  1.25      seconds from the scene start
  "w42"     start of word 42 (absolute, converted to scene time) - minus `lead` for scene starts
  "w42e"    end of word 42
  "p0.5"    fraction of the scene's length
Scene starts accept "w<i>" or absolute seconds. Scene end = next scene's start (last: audio end + tail).
"""
import json, math, re
from pathlib import Path

LEAD = 0.12  # cuts land this many seconds before their word (picture leads sound slightly)


class Storyboard:
    def __init__(self, path):
        self.path = Path(path)
        self.root = self.path.parent
        sb = json.loads(self.path.read_text(encoding="utf-8"))
        self.sb = sb
        self.fps = sb.get("fps", 30)
        self.size = tuple(sb.get("size", [1920, 1080]))
        wj = json.loads((self.root / sb["words"]).read_text(encoding="utf-8"))
        self.words = wj["words"]
        self.audio_dur = wj["duration"]
        self.duration = self.audio_dur + sb.get("tail", 0.0)
        self.frames = int(math.ceil(self.duration * self.fps))
        self.scenes = sb["scenes"]
        starts = [self.abs_time(s["start"], lead=True) for s in self.scenes]
        starts[0] = 0.0
        for i, s in enumerate(self.scenes):
            s["_t0"] = starts[i]
            s["_t1"] = starts[i + 1] if i + 1 < len(starts) else self.duration
            s["_len"] = s["_t1"] - s["_t0"]
            if s["_len"] <= 0:
                raise ValueError(f"scene {s['id']} has non-positive length; check its start anchor order")
        self.captions = sb.get("captions", {"enabled": False})
        self.caption_groups = make_caption_groups(self.words, self.captions.get("max_words", 7)) if self.captions.get("enabled") else []

    def abs_time(self, a, lead=False):
        if isinstance(a, (int, float)):
            return float(a)
        m = re.fullmatch(r"w(\d+)(e?)", a)
        if not m:
            raise ValueError(f"bad absolute anchor {a!r}")
        w = self.words[int(m.group(1))]
        return (w["end"] if m.group(2) else w["start"]) - (LEAD if lead else 0)

    def rel(self, a, scene):
        """Anchor -> seconds from scene start."""
        if isinstance(a, (int, float)):
            return float(a)
        if isinstance(a, str) and a.startswith("p"):
            return float(a[1:]) * scene["_len"]
        return self.abs_time(a) - scene["_t0"]

    def scene_at(self, t):
        for i, s in enumerate(self.scenes):
            if s["_t0"] <= t < s["_t1"]:
                return i
        return len(self.scenes) - 1

    def scene_frames(self, i):
        s = self.scenes[i]
        return int(round(s["_t0"] * self.fps)), int(round(s["_t1"] * self.fps))


def make_caption_groups(words, max_words=7):
    """Phrase-sized caption chunks: break at sentence ends, at commas once >=3 words, and at max_words."""
    groups, cur = [], []
    for w in words:
        cur.append(w)
        end_sent = re.search(r"[.!?][\"')]*$", w["w"])
        comma = w["w"].endswith((",", ";", ":"))
        if end_sent or (comma and len(cur) >= 3) or len(cur) >= max_words:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        start = g[0]["start"] - 0.05
        end = g[-1]["end"] + 0.35
        if i + 1 < len(groups):
            end = min(end, groups[i + 1][0]["start"] - 0.05)
        out.append({"start": start, "end": end, "text": " ".join(w["w"] for w in g)})
    return out
