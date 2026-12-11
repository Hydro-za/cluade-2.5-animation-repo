#!/usr/bin/env bash
# One-time setup for Linux (Claude Code cloud containers, Ubuntu/Debian). Safe to re-run.
set -e
cd "$(dirname "$0")"
SUDO=""; [ "$(id -u)" != "0" ] && command -v sudo >/dev/null && SUDO="sudo"
need=""
command -v ffmpeg >/dev/null || need="$need ffmpeg"
ldconfig -p 2>/dev/null | grep -q libEGL.so.1 || need="$need libegl1"
ldconfig -p 2>/dev/null | grep -q libfontconfig.so.1 || need="$need libfontconfig1"
if [ -n "$need" ]; then
  echo "[setup] apt install:$need"
  $SUDO apt-get update -qq && DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq $need >/dev/null
fi
PY=${PYTHON:-python3}
$PY -c "import skia, numpy, PIL, soundfile" 2>/dev/null || {
  echo "[setup] pip install -r requirements.txt"
  $PY -m pip install -q -r requirements.txt 2>/dev/null || $PY -m pip install -q --break-system-packages -r requirements.txt
}
# Voice models (~340 MB) are only needed for the Kokoro fallback voice; fetch them now so the first TTS run is quick.
if [ "${DOCU_SKIP_MODELS:-0}" != "1" ]; then
  $PY -c "import sys; sys.path.insert(0, 'tools'); import tts; tts.ensure_models()" || echo "[setup] WARNING: Kokoro model download failed (network?). Use your own voiceover, or allow github.com."
fi
echo "[setup] ok: $($PY -c 'import skia; print("skia", skia.__version__)'), $(ffmpeg -version | head -1 | cut -d' ' -f1-3)"
