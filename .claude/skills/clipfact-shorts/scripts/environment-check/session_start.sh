#!/usr/bin/env bash
# SessionStart hook: in a Claude Code cloud container (CLAUDE_CODE_REMOTE=true) install Blender + Python deps once,
# then export BLENDER_PATH for the session. Does nothing on a local machine.
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="${CF_INSTALL_DIR:-/opt}"
LOG=/tmp/clipfact-setup.log
if [ ! -f "$DEST/blender/.cf_ok" ]; then
  if bash "$DIR/setup_linux.sh" "$DEST" >"$LOG" 2>&1; then
    touch "$DEST/blender/.cf_ok"
  else
    echo "ClipFact setup failed; see $LOG (tail below). Blender downloads from download.blender.org: the environment needs network access to it." >&2
    tail -20 "$LOG" >&2
    exit 0                                   # never block the session
  fi
fi
[ -n "${CLAUDE_ENV_FILE:-}" ] && echo "export BLENDER_PATH=$DEST/blender/blender" >> "$CLAUDE_ENV_FILE"
echo "ClipFact ready: BLENDER_PATH=$DEST/blender/blender"
