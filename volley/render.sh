#!/usr/bin/env bash
# Rebuild the reel: footage -> mattes -> logo clean-up + ball track -> composite -> sound -> master.
# Needs ffmpeg, libegl1, numpy, scipy, opencv-python-headless, skia-python, onnxruntime. SKIP_PREP=1 reuses work/, SKIP_RENDER=1 only remasters.
set -euo pipefail
cd "$(dirname "$0")"; W=work; FOOT=assets/volley_source.mp4; mkdir -p $W/src out
MODELS=https://github.com/danielgatis/rembg/releases/download/v0.0.0
if [ -z "${SKIP_PREP:-}" ]; then
  ffmpeg -v error -y -i $FOOT -vf "scale=1080:1920:flags=lanczos+accurate_rnd,unsharp=5:5:0.45:5:5:0" $W/src/%04d.png
  for m in isnet-general-use BiRefNet-general-bb_swin_v1_tiny-epoch_232; do [ -f $W/$m.onnx ] || curl -fsSL -o $W/$m.onnx $MODELS/$m.onnx; done
  ( cd $W; python3 ../src/matte.py isnet-general-use.onnx mi 4 1:145                               # fast: every frame with the player
    python3 ../src/matte.py BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx mb 4 98:99 )          # fine: the freeze
  python3 src/prep.py $W
fi
if [ -z "${SKIP_RENDER:-}" ]; then
N=$(cd src && python3 -c "from timeline import *; print(NOUT)"); rm -f $W/seg_*.mkv; S=$(( (N + 11) / 12 ))
for k in $(seq 0 11); do echo $((k*S)) $((k*S+S)); done | xargs -P4 -L1 python3 src/film.py --work $W render
fi
python3 src/score.py $W $FOOT
ls $W/seg_*.mkv | sed "s|.*/|file '|;s|$|'|" > $W/list.txt
# two-stage loudness: measure, then gain + true-peak limiter to about -14 LUFS / -1 dBTP or lower
I=$(ffmpeg -hide_banner -nostats -i $W/mix.wav -af ebur128 -f null - 2>&1 | awk '/I:/{v=$2} END{print v}')
G=$(python3 -c "print(round(-14-($I)+${TRIM:-0.6},2))")
ffmpeg -v error -y -f concat -safe 0 -i $W/list.txt -i $W/mix.wav -map 0:v -map 1:a \
  -vf "scale=in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset slow -crf 17 -maxrate 14M -bufsize 24M -profile:v high -bf 2 -g 24 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -af "volume=${G}dB,aresample=192000,alimiter=limit=0.78:attack=5:release=80:level=false,aresample=48000" -c:a aac -b:a 320k -movflags +faststart -shortest \
  out/athlo_volley_reel_1080x1920.mp4
echo "out/athlo_volley_reel_1080x1920.mp4"
