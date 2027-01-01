#!/bin/bash
# Fabrique la bande-annonce. Il faut : pip install bpy==5.2.6 pillow scipy (Python 3.13) et ffmpeg. Environ 1 h 15 sur 4 cœurs.
cd "$(dirname "$0")"; mkdir -p f g
SUITE=1 REG="c.use_light_tree=False" python scene.py f 60 8 0,186
python titre.py g 60 10 0-142
python audio.py && python montage.py
