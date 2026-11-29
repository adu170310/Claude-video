#!/usr/bin/env bash
# Render every shot for a quality level (animatic|final). Resumable: finished frames are skipped.
#   ./scripts/render_all.sh animatic            all shots
#   ./scripts/render_all.sh final S05 S06       some shots
cd "$(dirname "$0")/.."
Q=${1:-animatic}; shift
B=${BLENDER:-/opt/blender/blender-5.2.5-linux-x64/blender}
for s in ${@:-S01 S02 S03 S04 S05 S06 S07 S08 S09 S10 S11}; do
  $B -b -P scripts/build.py -- $s $Q 2>&1 | grep -E "DONE|Error|Traceback|line [0-9]+" | head -5
done
