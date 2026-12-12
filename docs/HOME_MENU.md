# Écran d'accueil Unity — Mini Subway

![Aperçu approximatif](images/home_menu_preview.jpg)

*Aperçu approximatif : réplique Blender du décor et sprites réels superposés, ce n'est pas une capture Unity. Le rendu Unity doit être vérifié dans l'éditeur.*

## Contenu livré

Le menu est généré au lancement par `Assets/Scripts/UI/MiniSubwayHomeMenu.cs`. Il utilise Unity UI (uGUI) et des primitives 3D. Il fonctionne hors ligne, sans package tiers ni service en ligne. La mise en page suit l'illustration de référence `Art/Characters/Heroine/Reference/concept_home_screen.png`.

### Interface (portrait, référence 1080×1920)

- Carte joueur en haut à gauche : portrait de l'héroïne, « Joueur », « Niveau N », barre de progression.
- Compteur de pièces, bouton « + » et engrenage en haut à droite.
- Logo « MINI SUBWAY » avec silhouette de ville et train (dessin original).
- Trois boutons à gauche : **Apprendre les commandes** (bleu), **Défi Réflexes 20 secondes** (violet), **Mes résultats** (or).
- Grand bouton orange **JOUER**, avec une légère pulsation.
- Bandeau d'astuce : « Évite les obstacles, collecte les pièces et dépasse ton record ! ».

Les sprites sont générés par `Tools/ui/build_home_ui.py` (Pillow) dans `Assets/Resources/MiniSubwayUI/`. Les textes ne sont pas incrustés dans les images : ce sont des `Text` uGUI en police Lilita One (OFL, `Assets/Resources/MiniSubwayUI/Fonts/`), modifiables. Seul le logo est une image ; il utilise Luckiest Guy (Apache 2.0, uniquement au moment de la génération, dans `Tools/ui/fonts/`).

Lilita One ne contient pas les flèches ← → ↑ ↓. Les textes qui en ont besoin passent automatiquement sur la police intégrée d'Unity :

- `LegacyRuntime.ttf` à partir de Unity 2022.2 ;
- `Arial.ttf` sur les versions antérieures.

Les éléments sont ancrés aux coins de l'écran :

- Le canvas s'aligne sur la largeur (1080) pour les téléphones de format 16:9 ou plus allongé.
- Il s'aligne sur la hauteur pour les écrans plus larges (tablettes).
- Les textes se réduisent au lieu d'être coupés (*best fit*).

Si un sprite ou la police manque, le menu se replie sur des aplats de couleur ou sur la police intégrée.

### Décor 3D

- Gare ensoleillée :
  - quai à gauche avec auvent, colonnes et horloge (qui suit l'heure de l'appareil) ;
  - quatre voies à traverses en bois ;
  - train bleu et orange à l'arrêt à droite ;
  - immeubles, arbres et fond de ciel (sprite).
- L'héroïne (prefab `Heroine`) court sur place. Les traverses, les colonnes et les pièces défilent vers la caméra en boucle sur 6 m (`ScrollLoop`), et les pièces tournent sur elles-mêmes (`CoinSpin`).
- Les primitives sont fusionnées en un mesh par matériau au démarrage, pour limiter les draw calls.
- Le mannequin en primitives n'est utilisé que si le prefab est absent ; le décor reste alors fixe.

Réglages dans l'Inspector de `MiniSubwayHomeMenu` :

| Champ | Valeur par défaut | Rôle |
|---|---|---|
| `heroPrefab` | — | Assigné par le générateur de scène |
| `heroScale` | 1,6 | Échelle de l'héroïne |
| `heroYaw` | 168 | 180 = face caméra |
| `heroRunsInMenu` | vrai | Faux = Idle et décor fixe |
| `scrollSpeed` | 4,5 m/s | Vitesse de défilement du décor |

## Fonctions

- **Jouer** : ouvre la scène Game si elle existe dans les scènes compilées. Sinon, affiche un écran informatif.
- **Apprendre les commandes** : présente gauche, droite, saut et glissade.
- **Défi Réflexes** : exercice de 20 secondes. Une commande apparaît ; le joueur doit toucher le bouton correspondant. Le résultat est enregistré : record, dernier score, réaction la plus rapide et nombre de défis.
- **Mes résultats** : affiche ces statistiques.
- **+ (pièces)** : explique que les pièces se gagnent en courant. Il n'y a ni boutique ni achat.
- **Engrenage** : réglages ; pour l'instant, activer ou couper le son.

Les données sont stockées hors ligne dans `PlayerPrefs` via `Assets/Scripts/Data/MiniSubwayProgress.cs`. Les pièces, le niveau et la progression restent à 0 ou 1 tant que la scène Game ne les attribue pas : aucune valeur n'est inventée.

## Installation dans Unity

1. Ouvrir le dépôt avec Unity Hub après avoir créé ou associé le projet Unity.
2. Attendre la compilation des scripts. `MiniSubwayUIImportSettings` importe les PNG de `Resources/MiniSubwayUI` comme sprites (sans redimensionnement en puissance de 2, sans mipmaps, ASTC 6×6 sur Android).
3. Dans la barre de menus Unity, sélectionner **Mini Subway > Créer la scène d'accueil**. Cette commande prépare aussi le matériau, l'Animator Controller et le prefab de l'héroïne.
4. Unity génère `Assets/Scenes/MainMenu.unity` et l'ajoute aux scènes de build.
5. Ouvrir la scène et lancer Play, en vue Game portrait (par exemple 1080×1920 ou 1080×2400).
6. Pour Android, vérifier l'orientation Portrait dans Player Settings et installer Android Build Support.

Régénérer les sprites après modification du script :

```bash
python3 Tools/ui/build_home_ui.py
```

## Limites connues

- Le rendu Unity n'a pas encore été vérifié dans l'éditeur : seules la compilation C# (assemblies de référence Unity 2021.3) et la réplique Blender du cadrage ont été contrôlées.
- Le décor reste fait de primitives (cubes, sphères) : moins détaillé que l'illustration.
- Les pièces du décor sont des sprites (billboards), pas des modèles 3D.
- Le défilement est un effet de menu ; le parcours réel sera géré par la scène Game.
- Si le projet utilise URP, vérifier que `Universal Render Pipeline/Lit` est inclus dans le build : les matériaux du menu sont créés par code via `Shader.Find`.

## Étape suivante

Vérifier le menu et l'héroïne dans l'éditeur Unity (avatar Humanoid, orientation, éclairage, rendu des sprites), puis développer la scène Game en pilotant `HeroineAnimator` et `MiniSubwayProgress.Coins`.
