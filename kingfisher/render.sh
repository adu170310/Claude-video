#!/usr/bin/env bash
# Rebuild the film: footage -> mattes -> track -> composite -> score -> master.
# Needs ffmpeg, numpy, scipy, opencv-python-headless, skia-python, onnxruntime. SKIP_MATTES=1 reuses work/.
set -euo pipefail
cd "$(dirname "$0")"; W=work; FOOT=assets/kingfisher_source.mp4; mkdir -p $W/src out
MODELS=https://github.com/danielgatis/rembg/releases/download/v0.0.0
if [ -z "${SKIP_MATTES:-}" ]; then
  ffmpeg -v error -y -i $FOOT $W/src/%04d.png
  for m in isnet-general-use BiRefNet-general-bb_swin_v1_tiny-epoch_232; do [ -f $W/$m.onnx ] || curl -fsSL -o $W/$m.onnx $MODELS/$m.onnx; done
  ( cd $W; python3 ../src/matte.py isnet-general-use.onnx mi 4 1:289          # fast: every frame, for tracking
    for r in 90:91 124:186 241:266; do python3 ../src/matte.py BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx mb 4 $r; done )  # fine: wings over type
fi
python3 src/film.py --work $W prep
N=$(cd src && python3 -c "from timeline import *; print(NOUT)"); rm -f $W/seg_*.mkv; S=$(( (N + 3) / 4 )); P=()
for a in 0 $S $((2*S)) $((3*S)); do python3 src/film.py --work $W render $a $((a+S)) & P+=($!); done
for p in "${P[@]}"; do wait "$p"; done
python3 src/score.py $W $FOOT
ls $W/seg_*.mkv | sed "s|.*/|file '|;s|$|'|" > $W/list.txt
# two-stage loudness: measure, then gain + true-peak limiter to -14 LUFS / -1 dBTP
I=$(ffmpeg -hide_banner -nostats -i $W/mix.wav -af ebur128 -f null - 2>&1 | awk '/I:/{v=$2} END{print v}')
G=$(python3 -c "print(round(-14-($I)+${TRIM:-0.3},2))")
ffmpeg -v error -y -f concat -safe 0 -i $W/list.txt -i $W/mix.wav -map 0:v -map 1:a \
  -vf "scale=in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset slow -crf 17 -maxrate 14M -bufsize 24M -profile:v high -bf 2 -g 12 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -af "volume=${G}dB,aresample=192000,alimiter=limit=0.70:attack=5:release=80:level=false,aresample=48000" -c:a aac -b:a 320k -movflags +faststart -shortest \
  out/kingfisher_1080x1920.mp4
echo "out/kingfisher_1080x1920.mp4"
