#!/usr/bin/env bash
# Génère les images 3D, le son, puis la vidéo finale.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:-a-la-caisse.mp4}"
rm -rf f
python3 minutage.py
python3 audio.py
node render.js
ffmpeg -v error -y -framerate 30 -i f/%04d.jpg -i a.wav -c:v libx264 -crf 21 -maxrate 8M -bufsize 16M -preset medium \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1.5 -ar 44100 -shortest -movflags +faststart "$OUT"
