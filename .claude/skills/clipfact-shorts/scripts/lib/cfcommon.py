"""Shared helpers for every ClipFact script: config, paths, logging, tool discovery, safe subprocess runs.

Import from any script with:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib")); import cfcommon as cf
Works on Windows, macOS and Linux. Only the standard library plus PyYAML.
"""
from __future__ import annotations

import datetime as _dt
import glob
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2]          # .../clipfact-animation-producer
TEMPLATE_CONFIG = SKILL_DIR / "templates" / "production-config.yaml"


def project_dir() -> Path:
    """The user's project root: CLAUDE_PROJECT_DIR, else the nearest parent holding .claude/, else cwd."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    p = Path.cwd().resolve()
    for q in [p, *p.parents]:
        if (q / ".claude").is_dir():
            return q
    return p


def _yaml():
    try:
        import yaml  # type: ignore
        return yaml
    except ImportError:
        pass
    import site                                           # Blender's Python skips user site: `<blender python> -m pip install --user pyyaml`
    sys.path.append(site.getusersitepackages())
    try:
        import yaml  # type: ignore
        return yaml
    except ImportError:
        sys.exit("PyYAML missing: pip install pyyaml (inside Blender: <blender>/<ver>/python/bin/python -m pip install --user pyyaml)")


def deep_merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(production: Path | None = None) -> dict:
    """Skill defaults, overlaid by <production>/production.yaml when given."""
    y = _yaml()
    cfg = y.safe_load(TEMPLATE_CONFIG.read_text(encoding="utf-8"))
    if production:
        f = Path(production) / "production.yaml"
        if f.exists():
            cfg = deep_merge(cfg, y.safe_load(f.read_text(encoding="utf-8")) or {})
    return cfg


def load_yaml(path) -> dict:
    return _yaml().safe_load(Path(path).read_text(encoding="utf-8"))


def save_yaml(path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(_yaml().safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def save_json(path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)                                   # atomic: a crash never leaves half a JSON file


def logger(production: Path | None, name: str) -> logging.Logger:
    """Logs to stderr and, when a production folder is given, to <production>/logs/production.log."""
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    h = logging.StreamHandler(sys.stderr)
    h.setFormatter(fmt)
    log.addHandler(h)
    if production:
        d = Path(production) / "logs"
        d.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(d / "production.log", encoding="utf-8")
        fh.setFormatter(fmt)
        log.addHandler(fh)
    return log


def run(cmd: list, log: logging.Logger | None = None, check: bool = True, retries: int = 0, **kw):
    """Run a command (list form, never shell=True). Retries are for SAFE, idempotent steps only."""
    cmd = [str(c) for c in cmd]
    for attempt in range(retries + 1):
        if log:
            log.info("run%s: %s", f" (retry {attempt})" if attempt else "", " ".join(cmd)[:400])
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
        if r.returncode == 0 or not check:
            return r
        if log:
            log.error("exit %s: %s", r.returncode, (r.stderr or r.stdout)[-2000:])
    raise RuntimeError(f"command failed ({r.returncode}): {' '.join(cmd)[:300]}\n{(r.stderr or r.stdout)[-1500:]}")


def which(name: str) -> str | None:
    return shutil.which(name)


def find_blender(cfg: dict | None = None) -> str | None:
    """Blender executable: config paths.blender, BLENDER_PATH, PATH, then standard install folders."""
    cands = []
    if cfg and cfg.get("paths", {}).get("blender"):
        cands.append(cfg["paths"]["blender"])
    if os.environ.get("BLENDER_PATH"):
        cands.append(os.environ["BLENDER_PATH"])
    w = shutil.which("blender")
    if w:
        cands.append(w)
    if platform.system() == "Windows":
        for root in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            cands += sorted(glob.glob(os.path.join(root, "Blender Foundation", "Blender*", "blender.exe")), reverse=True)
        cands += sorted(glob.glob(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"))
    elif platform.system() == "Darwin":
        cands.append("/Applications/Blender.app/Contents/MacOS/Blender")
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def bpy_module_available() -> bool:
    try:
        import importlib.util
        return importlib.util.find_spec("bpy") is not None
    except Exception:
        return False


def blender_cmd(script: Path, args: list, cfg: dict | None = None) -> list:
    """Command that runs a Blender Python script headless: the blender binary if present, else the bpy module."""
    b = find_blender(cfg)
    if b:
        return [b, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--", *map(str, args)]
    if bpy_module_available():
        return [sys.executable, str(script), *map(str, args)]
    raise RuntimeError("Neither Blender nor the bpy module was found. Run scripts/environment-check/check_env.py.")


def ffprobe_json(path) -> dict:
    r = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    return json.loads(r.stdout)


def now() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")


def production_paths(prod: Path) -> dict:
    prod = Path(prod)
    return {k: prod / v for k, v in {
        "script": "script.md", "config": "production.yaml", "voice": "audio/voice.wav", "words": "audio/words.json",
        "storyboard": "storyboard/storyboard.yaml", "storyboard_md": "storyboard/storyboard.md",
        "shots": "shots", "blend": "blend", "preview": "renders/preview", "final": "renders/final",
        "review": "review", "edit": "edit", "out": "out", "logs": "logs", "assets_lock": "assets.lock.yaml",
        "state": "state.json"}.items()}


def stage_state(prod: Path, stage: str | None = None, status: str | None = None, **info) -> dict:
    """Read or update productions/<slug>/state.json so a production can resume from its last good stage."""
    f = production_paths(prod)["state"]
    st = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"stages": {}}
    if stage:
        st["stages"][stage] = {"status": status, "at": now(), **info}
        save_json(f, st)
    return st
