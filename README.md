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
