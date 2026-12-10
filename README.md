# Mini Subway

Jeu mobile **Endless Runner 3D** développé avec Unity et C#.

## Concept

Le joueur contrôle une héroïne qui court automatiquement dans un environnement urbain ferroviaire. Le gameplay repose sur trois voies, l'évitement d'obstacles, les sauts, les glissades et la collecte de pièces.

Le personnage principal prend comme référence visuelle l'image fournie dans la conversation : jeune femme stylisée en 3D, cheveux bruns mi-longs, veste bleu marine, pantalon cargo noir et bottes noires. Cette image est une référence artistique ; le jeu utilisera un véritable modèle 3D riggé et animé.

## Cible

- Android en priorité
- Contrôles tactiles
- Fonctionnement hors ligne
- Orientation portrait

## Stack technique

- Unity 6 (version LTS disponible au moment de la création du projet)
- C#
- URP si les performances des appareils ciblés le permettent
- Blender pour la préparation éventuelle des modèles 3D
- Mixamo ou animations équivalentes pour le prototypage

## Première version jouable (MVP)

1. Personnage placeholder avec animation de course.
2. Trois voies et déplacement gauche/droite.
3. Saut et glissade.
4. Obstacles avec détection de collision.
5. Génération procédurale de segments de voie.
6. Pièces à collecter et score.
7. Écran de démarrage, pause et fin de partie.
8. Build Android APK.

## Démarrage

Créer un projet Unity 3D (URP facultatif) dans ce dépôt, puis conserver la structure Unity standard. Les dossiers Assets/, Packages/ et ProjectSettings/ doivent être versionnés ; les dossiers temporaires et les builds locaux sont ignorés par Git.

Voir [CLAUDE.md](CLAUDE.md) pour les consignes de développement et [docs/GAME_DESIGN.md](docs/GAME_DESIGN.md) pour le périmètre du prototype.