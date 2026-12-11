# Mini Subway — Game Design Document (prototype)

## 1. Vision

Un endless runner 3D mobile en vue arrière, portrait, avec une héroïne originale. Une partie commence rapidement et se termine lorsque le personnage entre en collision avec un obstacle sans protection.

## 2. Boucle de gameplay

- Le personnage avance automatiquement.
- Le joueur change de voie entre gauche, centre et droite.
- Un balayage vers le haut déclenche un saut.
- Un balayage vers le bas déclenche une glissade.
- Les pièces augmentent le compteur de collecte.
- La vitesse et la densité des obstacles augmentent progressivement.
- La distance parcourue détermine le score.

## 3. Commandes

| Geste | Action |
|---|---|
| Balayer à gauche | Voie précédente |
| Balayer à droite | Voie suivante |
| Balayer vers le haut | Sauter |
| Balayer vers le bas | Glisser |

Les commandes clavier équivalentes seront conservées dans l'éditeur Unity pour faciliter les tests.

## 4. Personnage

Référence artistique : image fournie par le propriétaire du dépôt. Héroïne stylisée cartoon, cheveux bruns attachés, robe marron taupe à pois blancs, col en dentelle blanche, chaussures assorties. Voir docs/CHARACTER_HEROINE.md.

Le personnage final doit être un asset 3D riggé, avec au minimum les animations suivantes : Idle/attente, Run/course, Jump/saut, Slide/glissade, Hit/collision et Fall/chute.

État : modèle riggé livré avec Idle, Run, Jump, Slide, Left et Right. Hit et Fall restent à produire.

## 5. Environnement

Univers ferroviaire urbain original : trois couloirs de déplacement, rails, quais, tunnels et éléments de ville. Prévoir des modules de décor réutilisables et une génération progressive devant la caméra.

## 6. Obstacles et objets

Obstacles initiaux : obstacle bas à enjamber ; barrière haute sous laquelle glisser ; obstacle occupant une voie ; train ou wagon comme obstacle majeur.

Collectible initial : pièce placée sur les voies et en hauteur pour encourager les sauts.

## 7. Interface

Menu de démarrage, score courant et distance, compteur de pièces, pause/reprise et écran de fin de partie avec recommencer.

## 8. Contraintes techniques

- Android, orientation portrait.
- Jouable hors ligne.
- Contrôles tactiles avec commandes clavier pour les tests dans l'éditeur.
- Pooling des obstacles, pièces et segments.
- Paramètres de vitesse et difficulté configurables.
- Éviter les assets, marques, personnages, sons et interfaces copiés d'un jeu commercial.

## 9. Critères d'acceptation du MVP

- Le personnage peut changer de voie sans sortir des trois voies.
- Le saut et la glissade ont une durée et des états contrôlés.
- Les collisions provoquent une fin de partie cohérente.
- Les segments de décor et obstacles apparaissent progressivement et sont recyclés.
- Le score et les pièces sont mis à jour correctement.
- Le jeu peut être compilé en APK Android et testé sur appareil.