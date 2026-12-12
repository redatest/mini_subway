# Mini Subway

Jeu mobile **Endless Runner 3D** développé avec Unity et C#.

## Concept

Le joueur contrôle une héroïne qui court automatiquement dans un environnement urbain ferroviaire. Le gameplay repose sur trois voies, l'évitement d'obstacles, les sauts, les glissades et la collecte de pièces.

Le personnage principal prend comme référence visuelle l'image fournie par le propriétaire du projet : héroïne stylisée cartoon, cheveux bruns attachés, robe marron taupe à pois blancs, col en dentelle blanche et chaussures assorties. Le modèle 3D riggé et animé est livré dans `Assets/Characters/Heroine/` (voir [docs/CHARACTER_HEROINE.md](docs/CHARACTER_HEROINE.md)).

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

L'écran d'accueil est généré par script, dans le style de l'illustration de référence :
- gare ensoleillée en 3D (quai, auvent, horloge, train, immeubles) avec pièces qui défilent ;
- héroïne 3D riggée qui court sur place (le mannequin en primitives reste en secours si le modèle est absent) ;
- interface en français, format portrait : carte joueur, pièces, réglages, logo, bouton JOUER, astuce ;
- apprentissage des quatre commandes, défi réflexes de 20 secondes et « Mes résultats » (sauvegarde hors ligne).

![Aperçu approximatif de l'accueil](docs/images/home_menu_preview.jpg)

Consulter [docs/HOME_MENU.md](docs/HOME_MENU.md) pour les détails et la procédure de génération de la scène.

## Première version jouable (MVP)

1. Personnage 3D riggé et animé (Idle, Run, Jump, Slide, Left, Right livrés ; Hit/Fall à faire).
2. Trois voies et déplacement gauche/droite.
3. Saut et glissade.
4. Obstacles avec détection de collision.
5. Génération procédurale de segments de voie.
6. Pièces à collecter et score.
7. Écran de démarrage, pause et fin de partie.
8. Build Android APK.

## Démarrage

Créer ou associer un projet Unity 3D à ce dépôt, puis conserver la structure Unity standard. Les dossiers Assets/, Packages/ et ProjectSettings/ doivent être versionnés ; les dossiers temporaires et les builds locaux sont ignorés par Git.

Après ouverture dans Unity et compilation des scripts, utiliser le menu **Mini Subway > Créer la scène d'accueil** (il prépare aussi l'héroïne : matériau, Animator Controller, prefab). La scène générée est Assets/Scenes/MainMenu.unity.

Construire l'APK : voir [docs/BUILD_ANDROID.md](docs/BUILD_ANDROID.md).

Voir [CLAUDE.md](CLAUDE.md), [docs/GAME_DESIGN.md](docs/GAME_DESIGN.md) et [docs/HOME_MENU.md](docs/HOME_MENU.md).
