#!/usr/bin/env bash
# Render every storyboard still (50% res) -> renders/board/Sxx.png and a contact sheet.
cd "$(dirname "$0")/.."
B=${BLENDER:-/opt/blender/blender-5.2.5-linux-x64/blender}
for s in ${@:-S01 S02 S03 S04 S05 S06 S07 S08 S09 S10 S11}; do
  $B -b -P scripts/build.py -- $s board 2>&1 | grep -E "DONE|Error|Traceback|line [0-9]+" | head -5
done
