# Mini Subway

Jeu mobile **Endless Runner 3D** développé avec Unity et C#.

## Concept

Le joueur contrôle une héroïne qui court automatiquement dans un environnement urbain ferroviaire. Le gameplay repose sur trois voies, l'évitement d'obstacles, les sauts, les glissades et la collecte de pièces.

Le personnage principal prend comme référence visuelle l'image fournie par le propriétaire du projet : jeune femme stylisée en 3D, cheveux bruns mi-longs, veste bleu marine, pantalon cargo noir et bottes noires. Cette image est une référence artistique ; le jeu utilisera un véritable modèle 3D riggé et animé.

## Cible

- Android en priorité
- Contrôles tactiles
- Fonctionnement hors ligne
- Orientation portrait

## Stack technique

- Unity 6 (version LTS disponible au moment de la création du projet)
- C#
- Unity UI (uGUI) pour les interfaces
- URP si les performances des appareils ciblés le permettent
- Blender pour la préparation des modèles 3D

## Écran d'accueil actuel

Le premier écran d'accueil est généré par script :
- décor ferroviaire 3D provisoire ;
- héroïne mannequin temporaire ;
- interface en français, format portrait ;
- accès à l'apprentissage des quatre commandes ;
- mini-défi de réflexes chronométré.

Consulter [docs/HOME_MENU.md](docs/HOME_MENU.md) pour les détails et la procédure de génération de la scène.

## Première version jouable (MVP)

1. Personnage 3D final riggé et animé.
2. Trois voies et déplacement gauche/droite.
3. Saut et glissade.
4. Obstacles avec détection de collision.
5. Génération procédurale de segments de voie.
6. Pièces à collecter et score.
7. Écran de démarrage, pause et fin de partie.
8. Build Android APK.

## Démarrage

Créer ou associer un projet Unity 3D à ce dépôt, puis conserver la structure Unity standard. Les dossiers Assets/, Packages/ et ProjectSettings/ doivent être versionnés ; les dossiers temporaires et les builds locaux sont ignorés par Git.

Après ouverture dans Unity et compilation des scripts, utiliser le menu **Mini Subway > Créer la scène d'accueil**. La scène générée est Assets/Scenes/MainMenu.unity.

Voir [CLAUDE.md](CLAUDE.md), [docs/GAME_DESIGN.md](docs/GAME_DESIGN.md) et [docs/HOME_MENU.md](docs/HOME_MENU.md).
