#!/usr/bin/env bash
# Fabrique un épisode : ./build.sh ep1 le-quatrieme-1.mp4
set -euo pipefail
cd "$(dirname "$0")"
rm -rf "$1/f"
python3 minutage.py "$1"
python3 audio.py "$1"
node render.js "$1"
ffmpeg -v error -y -framerate 30 -i "$1/f/%04d.jpg" -i "$1/a.wav" -c:v libx264 -crf 22 -maxrate 6M -bufsize 12M -preset medium \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1.5 -ar 44100 -shortest -movflags +faststart "$2"
