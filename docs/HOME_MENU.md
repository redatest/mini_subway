# Écran d'accueil Unity — Mini Subway

## Contenu livré

Le menu est généré au lancement par MiniSubwayHomeMenu.cs. Il utilise l'interface Unity UI classique et des primitives 3D ; aucun package tiers ni asset externe n'est requis pour ce premier prototype.

### Direction artistique

- Format portrait.
- Palette bleu nuit, bleu acier et orange.
- Décor ferroviaire 3D simple en arrière-plan.
- Personnage féminin provisoire construit avec des primitives 3D.
- Interface et consignes en français.

Le mannequin est un placeholder technique, pas le modèle final fidèle à l'image de référence. Il devra être remplacé par un prefab 3D riggé et animé.

## Fonctions

- **Jouer** : ouvre la scène Game si elle existe dans les scènes compilées. Sinon, affiche un écran informatif.
- **Apprendre les commandes** : présente gauche, droite, saut et glissade.
- **Entraîner mes réflexes** : exercice de 20 secondes. Une commande apparaît ; le joueur doit toucher le bouton correspondant. Le score et le temps de réaction sont affichés.

## Installation dans Unity

1. Ouvrir le dépôt avec Unity Hub après avoir créé ou associé le projet Unity.
2. Attendre la compilation des scripts.
3. Dans la barre de menus Unity, sélectionner **Mini Subway > Créer la scène d'accueil**.
4. Unity génère Assets/Scenes/MainMenu.unity et l'ajoute aux scènes de build.
5. Ouvrir la scène et lancer Play pour tester le menu.
6. Pour Android, vérifier l'orientation Portrait dans Player Settings et installer Android Build Support.

## Limites connues

- Le décor et le personnage sont générés à partir de primitives Unity : ce sont des placeholders.
- Le module de réflexes mesure la rapidité de sélection, mais ne remplace pas encore un entraînement intégré au parcours 3D.
- La scène Game n'est pas encore livrée. Le bouton Jouer affiche donc un écran informatif tant que cette scène n'existe pas.
- La police utilise la police intégrée d'Unity ; elle devra être validée sur les résolutions Android cibles.

## Étape suivante

Importer le modèle 3D final de l'héroïne, puis développer la scène Game et réutiliser les quatre commandes enseignées dans le menu.