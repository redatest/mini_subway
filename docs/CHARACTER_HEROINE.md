# Héroïne Mini Subway — modèle 3D riggé et animé

![Vues de l'héroïne](images/heroine_turnaround.jpg)

## Direction artistique

Héroïne stylisée cartoon, proportions « grosse tête » adaptées à la lecture sur mobile :

- cheveux bruns attachés en queue-de-cheval (élastique), frange balayée sur le côté, mèches encadrant le visage ;
- visage cartoon : grands yeux bruns texturés avec reflets, cils, sourcils, petit nez, sourire, joues rosées ;
- robe marron taupe à pois blancs : corsage, manches ballon, jupe évasée avec plis, fine ceinture et nœud dans le dos ;
- col Claudine en dentelle blanche, dentelle aux manches et à l'ourlet ;
- chaussures babies assorties (taupe, bride et bouton).

La photographie de référence n'est pas présente dans le dépôt : le modèle a été construit d'après la description ci-dessus et le prototype de `Tools/generate_heroine.py` (palette reprise). À comparer avec la photo et à ajuster dans `Tools/heroine/build_heroine.py` (couleurs `COL`, formes, coiffure).

## Fichiers

| Fichier | Rôle |
|---|---|
| `Tools/heroine/build_heroine.py` | Générateur Blender (modèle, texture, squelette, poids, animations, exports, aperçus). Déterministe. |
| `Art/Characters/Heroine/Heroine.blend` | Source éditable Blender 5.3 (armature `HeroineRig`, mesh `Heroine_Mesh`, 6 actions). |
| `Art/Characters/Heroine/Heroine.glb` | glTF 2.0 binaire, texture intégrée, 6 animations. Hors de `Assets/` pour ne pas être importé en double par Unity. |
| `Assets/Characters/Heroine/Models/Heroine.fbx` | Modèle importé par Unity (FBX 7.4, 6 prises d'animation). |
| `Assets/Characters/Heroine/Textures/T_Heroine_BaseColor.png` | Atlas couleur 2048×2048 (robe, dentelle, visage, cheveux, yeux, chaussures). |
| `Assets/Characters/Heroine/Materials/`, `Animations/`, `Prefabs/` | Créés par Unity via **Mini Subway > Préparer l'héroïne**. |
| `docs/images/heroine_*` | Rendus de contrôle (Cycles). |

`Tools/generate_heroine.py` (prototype statique en primitives, trimesh) est conservé à titre historique.

## Caractéristiques techniques (mesurées sur l'export)

- Hauteur 1,64 m, origine au sol entre les pieds, regard vers +Z dans Unity (-Y dans Blender).
- 1 mesh skinné, 1 matériau, 1 texture → 1 draw call. 12 147 sommets, 24 080 triangles.
- Au plus 4 influences d'os par sommet (compatible `Bone4` / mobile).
- Squelette humanoïde de 24 os, noms Unity (`Hips`, `Spine`, `Chest`, `UpperChest`, `Neck`, `Head`, `Left/RightShoulder`, `UpperArm`, `LowerArm`, `Hand`, `UpperLeg`, `LowerLeg`, `Foot`, `Toes`) + `Ponytail1/2` pour la queue-de-cheval. Pose de repos en T.
- Validation glTF (Khronos glTF-Validator) : 0 erreur, 1 avertissement `NODE_SKINNED_MESH_NON_ROOT` (sans effet, mesh enfant de l'armature).

## Animations (30 i/s, sur place)

| Clip | Images | Boucle | Remarque |
|---|---|---|---|
| Idle | 72 (2,4 s) | oui | respiration, balancement de tête et de queue-de-cheval |
| Run | 20 (0,67 s) | oui | 2 foulées, bras opposés, rebond du bassin |
| Jump | 27 | non | appel, impulsion, groupé, réception. La hauteur du saut est gérée par le code. |
| Slide | 32 | non | descente (8 images), glissade jambe tendue maintenue (images 8 à 24), relevé |
| Left / Right | 12 | non | inclinaison et pas latéral pendant la course |

Les déplacements (voie, saut, vitesse) restent à la charge du gameplay : `Apply Root Motion` est désactivé.

## Intégration Unity

1. Ouvrir le projet ; `HeroineImportSettings` (AssetPostprocessor) configure automatiquement au premier import :
   rig **Humanoid** (avatar créé depuis le modèle), clips renommés `Idle`, `Run`, …, boucles Idle/Run, root motion intégré à la pose, texture ASTC 6×6 1024 sur Android.
2. Menu **Mini Subway > Préparer l'héroïne** : crée `M_Heroine` (URP Lit si disponible, sinon Standard), remappe le matériau du FBX, génère `AC_Heroine.controller` et `Heroine.prefab` (Animator + `HeroineAnimator`).
3. Menu **Mini Subway > Créer la scène d'accueil** : appelle l'étape 2 puis assigne le prefab au menu. Sans modèle, le mannequin provisoire est conservé.

Animator Controller `AC_Heroine` :
- paramètres : `Running` (bool), `Jump`, `Slide`, `Left`, `Right` (triggers) ;
- Idle ⇄ Run selon `Running` ; Jump/Slide/Left/Right depuis Any State, retour vers Run ou Idle en fin de clip.

API de jeu (`Assets/Scripts/Player/HeroineAnimator.cs`) : `SetRunning(bool)`, `Jump()`, `Slide()`, `ChangeLane(int)`.

## Régénérer le personnage

```bash
pip install bpy==5.3.1 numpy
```

```bash
python Tools/heroine/build_heroine.py --repo .
```

ou, avec Blender 5.x installé : `blender --background --python Tools/heroine/build_heroine.py -- --repo .`
Options : `--no-render` (sans aperçus), `--samples N`.

## Limites connues

- Personnage généré procéduralement (formes analytiques, pas de sculpture) : qualité « prototype avancé », pas celle d'un modèle réalisé par un artiste 3D. Mains en moufle (pas de doigts articulés), pas d'expressions faciales (pas de blendshapes).
- Robe et jupe sont animées par le squelette (pas de simulation de tissu) : légères interpénétrations possibles en course et en glissade.
- Mapping Humanoid et rendu dans Unity **non testés dans l'éditeur Unity** (indisponible dans l'environnement de génération). À vérifier : avatar valide (Configure Avatar), sens de la queue-de-cheval (os non humanoïdes), orientation dans le menu (`heroYaw`).
- Animations Hit/Fall du Game Design Document non encore réalisées.
