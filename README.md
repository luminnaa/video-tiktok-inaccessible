# video-tiktok-inaccessible

Vidéo TikTok originale : un stickman court sur le toit d'un train (18 s, 1080×1920).

- `stickman-train-partie1.mp4` : la vidéo prête à publier
- `scene.js` : le dessin et l'animation
- `render.js` : le rendu des images avec Chromium
- `audio.py` : la musique et les bruitages
- `build.sh` : l'assemblage de la vidéo

## Refaire la vidéo

Il faut Node.js, Playwright avec Chromium, Python avec NumPy, et ffmpeg.

```bash
npm install
npm run build
```

## La porte (dossier `porte/`)

Vidéo 3D avec des personnages et des mini-dialogues (environ 50 s, 1080×1920).

- `la-porte.mp4` : première version, voix en charabia
- `la-porte-voix.mp4` : version avec de vraies voix françaises
- `dialogues.json` : le texte des dialogues
- `voix.py` : la synthèse des voix (dossier `voix/`) et le minutage (`story.json`)
- `scene.js` : les personnages, le décor et l'animation (three.js)
- `audio.py` : la musique, les bruitages et le mixage des voix
- `render.js` et `build.sh` : le rendu et l'assemblage

Pour la refaire : `npm install`, puis `bash porte/build.sh`.

Pour changer les dialogues : modifier `dialogues.json`, puis `pip install 'sherpa-onnx<1.13'` et `python3 porte/voix.py DOSSIER_DES_MODELES`. Les modèles `vits-piper-fr_FR-*` viennent des [versions de sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models).

Voix de synthèse Piper, entraînées sur SIWIS (CC BY 4.0) et UPMC (CC BY-SA 4.0).
