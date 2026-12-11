#!/usr/bin/env bash
# Headless Linux / cloud container setup for ClipFact (Debian/Ubuntu). Renders with Cycles on CPU; no GPU or display.
# Usage: bash setup_linux.sh [install_dir]   (default /opt)   then: export BLENDER_PATH=<install_dir>/blender/blender
set -euo pipefail
DEST="${1:-/opt}"
BL_VER="${BL_VER:-5.3.1}"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
$SUDO apt-get update
# libcairo2: cairocffi runtime; fonts-dejavu-core: caption fallback font; the X/GL libs are what Blender loads even with -b
$SUDO apt-get install -y --no-install-recommends python3 python3-pip ffmpeg curl xz-utils ca-certificates \
  libcairo2 fonts-dejavu-core libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 libegl1
python3 -m pip install --user -r "$(dirname "$0")/../../requirements.txt" || \
  python3 -m pip install --user --break-system-packages -r "$(dirname "$0")/../../requirements.txt"
if [ ! -x "$DEST/blender/blender" ]; then
  url="https://download.blender.org/release/Blender${BL_VER%.*}/blender-${BL_VER}-linux-x64.tar.xz"
  curl -fL "$url" | $SUDO tar -xJ -C "$DEST"
  $SUDO mv "$DEST/blender-${BL_VER}-linux-x64" "$DEST/blender"
fi
BPY=$(ls "$DEST"/blender/*/python/bin/python3* | head -1)
"$BPY" -m ensurepip --user >/dev/null 2>&1 || true
"$BPY" -m pip install --user pyyaml          # cfcommon falls back to Blender's user site-packages
"$DEST/blender/blender" -b --factory-startup --python-expr "import sys; sys.path.append(__import__('site').getusersitepackages()); import yaml; print('CF_SETUP_OK')"
python3 "$(dirname "$0")/../rendering/post_grade.py" --selftest
echo "export BLENDER_PATH=$DEST/blender/blender"
