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

## Le sapin (dossier `sapin/`)

Vidéo 3D avec des personnages réalistes et une voix off absurde (environ 56 s, 1080×1920).

- `le-sapin.mp4` : la vidéo prête à publier
- `texte.json` : le texte de la voix off et les pauses
- `voix.py` : la synthèse de la voix ; `minutage.py` : la durée des plans (`story.json`)
- `perso.py` : la fabrication des personnages (dossier `perso/`)
- `perso.js`, `cast.js` : le squelette, les visages, la peau et les vêtements
- `decor.js`, `scene.js` : le décor et la mise en scène, plan par plan
- `audio.py`, `render.js`, `build.sh` : le son, le rendu et l'assemblage

Pour la refaire : `npm install`, puis `bash sapin/build.sh`.

Corps, vêtements et cheveux : [MakeHuman](http://www.makehumancommunity.org/) et sa communauté (CC0). Voix : Supertonic 3, de Supertone (modèle sous licence OpenRAIL-M).

## Le sport (dossier `sport/`)

Épisode 2 avec Gérard : la bonne résolution du 1er janvier (environ 68 s, 1080×1920).

- `le-sport.mp4` : la vidéo prête à publier
- `texte.json` : la voix off et les réponses (H : le héros, G : Gérard, N : le Père Noël) ; `voix/` : les voix enregistrées
- `minutage.py` : le minutage, calculé d'après les voix
- `scene.js`, `audio.py`, `render.js`, `build.sh` : la mise en scène, le son, le rendu et l'assemblage

Les personnages et le décor viennent du dossier `sapin/`. Pour refaire la vidéo : `npm install`, puis `bash sport/build.sh`. Pour refaire les voix : voir `voix-ia/`.

Voix : Qwen3-TTS, de l'équipe Qwen (licence Apache 2.0). Ce sont des voix inventées, qui n'imitent personne.

## À la caisse (dossier `caisse/`)

Vidéo 3D au rythme rapide : les trois étapes à suivre quand quelqu'un te double à la caisse (environ 34 s, 33 plans, 1080×1920). La fin s'enchaîne avec le début.

- `a-la-caisse.mp4` : la vidéo prête à publier
- `texte.json` : la voix off et les pauses ; `voix/` : les voix enregistrées
- `minutage.py` : le minutage et les petits sous-titres, calculés d'après les voix
- `decor.js` : le supermarché, la rue, la cuisine et les objets ; `scene.js` : la mise en scène, plan par plan
- `audio.py`, `render.js`, `build.sh` : le son, le rendu et l'assemblage

Les personnages viennent du dossier `sapin/`. Pour refaire la vidéo : `npm install`, puis `bash caisse/build.sh`. Pour refaire les voix : voir `voix-ia/`.

Voix : Qwen3-TTS, de l'équipe Qwen (licence Apache 2.0).

## Le Quatrième (dossier `serie/`)

Mini-série 2D en 3 épisodes d'environ une minute (1080×1920) : trois colocataires découvrent un quatrième habitant.

- `le-quatrieme-1.mp4`, `le-quatrieme-2.mp4`, `le-quatrieme-3.mp4` : les épisodes prêts à publier
- `humains.js` : les personnages (Inès, Théo, Malik, Michel, Sam) ; `decors.js` : l'appartement ; `outils.js` : les outils de dessin
- `scene.js` : la mise en scène de l'épisode 1 et les sous-titres ; `suite.js` : celle des épisodes 2 et 3
- `ep1/`, `ep2/`, `ep3/` : pour chaque épisode, le texte (`texte.json`), les voix, le minutage (`story.json`) et les bruitages (`sons.py`)
- `voix.py`, `minutage.py`, `audio.py`, `render.js`, `build.sh` : les voix, le minutage, le son, le rendu et l'assemblage

Pour refaire un épisode : `npm install`, puis `bash serie/build.sh ep1 le-quatrieme-1.mp4`. Pour refaire ses voix : `python3 serie/voix.py ep1 MODELE_SUPERTONIC MODELE_WHISPER` (avec `sherpa-onnx==1.13.8`, `pyworld`, `scipy` et `setuptools<80`).

Voix : Supertonic 3, de Supertone (modèle sous licence OpenRAIL-M).

## Les voix (dossier `voix-ia/`)

- `personnages.json` : la description de chaque voix ; `personnages/` : un échantillon de chacune
- `inventer.py` : crée une voix à partir de sa description (modèle `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`)
- `dire.py` : fait dire un texte aux personnages (modèle `Qwen/Qwen3-TTS-12Hz-1.7B-Base`)
- `pose.py` : coupe les silences et égalise le volume

Il faut `qwen-tts`, `sherpa-onnx`, `scipy` et ffmpeg.

## Gérard, la bande-annonce (dossier `cinema/`)

Fausse bande-annonce de film d'action, avec un rendu cinéma : Gérard marche la nuit sous la pluie avec sa baguette (environ 14 s, 1080×1920, 24 images par seconde).

- `gerard-bande-annonce.mp4` : la vidéo prête à publier
- `scene.py` : la rue, la pluie, la lumière et la caméra (Blender, moteur Cycles)
- `mouv.py` et `marche.bvh` : un vrai mouvement humain appliqué au personnage
- `titre.py` : le titre en lettres de métal
- `pellicule.py` et `montage.py` : la finition (halos, grain), les textes et l'assemblage
- `audio.py` : la musique, la pluie et le mixage des voix (dossier `son/`)
- `build.sh` : tout refaire, en environ 1 h 15

Personnage et vêtements : [MakeHuman](http://www.makehumancommunity.org/) et sa communauté (CC0). Police : Anton (licence OFL). Voix : Qwen3-TTS, de l'équipe Qwen (licence Apache 2.0) ; ce sont des voix inventées.

Mouvement : « The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. » Conversion BVH de Bruce Hahne.

## Cendre, épisode 1 (dossier `anime/`)

Mini-série originale : Noé, 20 ans, porte les sacs des autres. Abandonné face à un monstre, il meurt, et une vieille armure lui donne sept vies (environ 57 s, 1080×1920, 24 images par seconde).

- `cendre-episode-1.mp4` : la vidéo prête à publier
- `BIBLE.md` : l'histoire, les personnages et les règles de la série
- `plans.py` : la mise en scène des 28 plans (Blender, moteur Cycles)
- `chevalier.py`, `humains.py`, `colosse.py`, `decors.py` : l'armure, Noé et son équipe, le monstre, la salle et la rue
- `gestes.py` et `mvt/` : les mouvements
- `audio.py` et `son/` : la musique, les bruitages, les voix et le minutage
- `calcul.py`, `interpole.py`, `montage.py`, `effets.py` : calcul des images, images intermédiaires, effets et assemblage

Compter environ 4 h de calcul sur un ordinateur à 4 cœurs.

Corps et vêtements : [MakeHuman](http://www.makehumancommunity.org/) et sa communauté (CC0). Polices : Caudex et Alegreya Sans (licence OFL). Instruments : VSCO 2 Community Edition de Versilian Studios (CC0) et FluidR3 (licence MIT). Voix : Qwen3-TTS, de l'équipe Qwen (licence Apache 2.0) ; ce sont des voix inventées.

Mouvement : « The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. »
