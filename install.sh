#!/usr/bin/env sh
# Install or update the ui-demo-video skill into ~/.claude/skills/ui-demo-video. Safe to run again.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/ui-demo-video"
PY="$(command -v python3 || command -v python)"

mkdir -p "$DST"
for item in SKILL.md scripts references assets; do
  rm -rf "$DST/$item"
  cp -R "$SRC/$item" "$DST/$item"
done
find "$DST" -name __pycache__ -type d -prune -exec rm -rf {} +
echo "Copied skill to $DST"

"$PY" -m pip install --quiet --upgrade playwright imageio-ffmpeg pillow
"$PY" -m playwright install chromium

cat <<EOF

Done. Next steps:
  1. Set a voice key (OpenRouter is the default provider):
       export OPENROUTER_API_KEY=...        # add to your shell profile
     Optional: ELEVENLABS_API_KEY, DEEPGRAM_API_KEY, OPENAI_API_KEY
  2. Restart Claude Code, then ask: "make a demo video of <your app or URL>"
  3. Or try the example without any key:
       $PY "$SRC/scripts/selftest.py"
EOF
