# Écran d'accueil Unity — Mini Subway

## Contenu livré

Le menu est généré au lancement par MiniSubwayHomeMenu.cs. Il utilise l'interface Unity UI classique et des primitives 3D ; aucun package tiers ni asset externe n'est requis pour ce premier prototype.

### Direction artistique

- Format portrait.
- Palette bleu nuit, bleu acier et orange.
- Décor ferroviaire 3D simple en arrière-plan.
- Héroïne 3D riggée (prefab `Heroine`) jouant l'animation Idle ; mannequin en primitives utilisé seulement si le prefab est absent.
- Interface et consignes en français.

Réglages dans l'Inspector du composant `MiniSubwayHomeMenu` : `heroPrefab`, `heroScale` (1,45 pour occuper la place de l'ancien mannequin), `heroYaw` (180 = face caméra).

## Fonctions

- **Jouer** : ouvre la scène Game si elle existe dans les scènes compilées. Sinon, affiche un écran informatif.
- **Apprendre les commandes** : présente gauche, droite, saut et glissade.
- **Entraîner mes réflexes** : exercice de 20 secondes. Une commande apparaît ; le joueur doit toucher le bouton correspondant. Le score et le temps de réaction sont affichés.

## Installation dans Unity

1. Ouvrir le dépôt avec Unity Hub après avoir créé ou associé le projet Unity.
2. Attendre la compilation des scripts.
3. Dans la barre de menus Unity, sélectionner **Mini Subway > Créer la scène d'accueil** (prépare aussi matériau, Animator Controller et prefab de l'héroïne).
4. Unity génère Assets/Scenes/MainMenu.unity et l'ajoute aux scènes de build.
5. Ouvrir la scène et lancer Play pour tester le menu.
6. Pour Android, vérifier l'orientation Portrait dans Player Settings et installer Android Build Support.

## Limites connues

- Le décor est généré à partir de primitives Unity : c'est un placeholder.
- Le module de réflexes mesure la rapidité de sélection, mais ne remplace pas encore un entraînement intégré au parcours 3D.
- La scène Game n'est pas encore livrée. Le bouton Jouer affiche donc un écran informatif tant que cette scène n'existe pas.
- La police utilise la police intégrée d'Unity ; elle devra être validée sur les résolutions Android cibles.

## Étape suivante

Vérifier l'héroïne dans l'éditeur Unity (avatar Humanoid, orientation, éclairage), puis développer la scène Game en pilotant `HeroineAnimator`.