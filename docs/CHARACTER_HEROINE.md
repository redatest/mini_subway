# Héroïne Mini Subway — prototype 3D

Le fichier `MiniSubway_Heroine_Prototype.glb` est un premier modèle 3D stylisé généré à partir de primitives et de maillages simples. Il reprend les grandes caractéristiques visuelles de la référence : cheveux bruns attachés, robe taupe à pois clairs, col clair et chaussures brunes.

## Importer dans Unity

1. Copier le fichier GLB dans `Assets/Characters/Heroine/Models/`.
2. Unity n'importe pas le format GLB nativement dans toutes les configurations. Installer le package UnityGLTF (ou convertir le GLB en FBX avec Blender).
3. Vérifier l'échelle, l'orientation (le personnage regarde vers +Z) et les matériaux.
4. Placer le modèle dans la scène d'accueil à la place du mannequin temporaire.

## État technique

- Modèle 3D statique composé de plusieurs éléments.
- Pas encore de squelette (rigging), de skinning ni d'animations.
- Le visage et les vêtements sont une interprétation cartoon, pas une reproduction biométrique.
- Prototype à améliorer avant utilisation dans une version publiée du jeu.

## Génération

Le script Python de génération est fourni dans `Tools/generate_heroine.py`. Il nécessite `trimesh` : `pip install trimesh`.
