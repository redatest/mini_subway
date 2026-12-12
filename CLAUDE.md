# Consignes Claude Code — Mini Subway

## Objectif

Développer un jeu mobile Android 3D de type endless runner, original et inspiré du genre popularisé par Subway Surfers. Ne pas copier les personnages, logos, interfaces, sons ou éléments artistiques protégés d'un jeu existant.

## Règles de travail

- Utiliser Unity et C# ; ne pas transformer le projet en application web.
- Vérifier la version Unity et les packages réellement présents avant d'utiliser une API.
- Préserver les scènes, assets et scripts existants. Ne jamais écraser un fichier sans l'avoir inspecté.
- Garder les scripts simples, modulaires et documentés.
- Ne pas ajouter de dépendance payante ou de service en ligne obligatoire.
- Prévoir un fonctionnement hors ligne.
- Cibler Android et les performances mobiles : limiter les allocations dans Update, réutiliser les objets avec pooling et éviter les effets coûteux.
- Ne jamais prétendre qu'un build ou un test a réussi sans l'avoir exécuté et vérifié.
- Après chaque étape, indiquer les fichiers modifiés et les tests effectués.

## Direction artistique du personnage

Utiliser l'image de référence fournie par le propriétaire du projet comme guide visuel : héroïne stylisée cartoon, cheveux bruns attachés, robe marron taupe à pois blancs, col en dentelle blanche, chaussures assorties.

L'image de référence n'est pas un modèle 3D. Ne pas prétendre qu'un sprite est un modèle riggé. Le modèle actuel est généré par `Tools/heroine/build_heroine.py` (Blender) : modifier ce script puis régénérer plutôt que retoucher les exports à la main. Détails et limites : docs/CHARACTER_HEROINE.md.

## Ordre de développement

1. Structure Unity et scène de test.
2. Contrôleur du runner : trois voies, saut, glissade.
3. Caméra suiveuse et commandes tactiles.
4. Génération de segments et obstacles.
5. Pièces, score et difficulté progressive.
6. UI, pause et game over.
7. Optimisation et build Android.

## Architecture C# cible

Organiser les scripts sous Assets/Scripts/ par responsabilité : Player/, Gameplay/, World/, UI/ et Data/. Éviter un script monolithique qui gère tout le jeu. Les valeurs de gameplay réglables doivent être exposées dans l'Inspector ou des ScriptableObjects lorsque cela apporte un bénéfice réel.

## Écran d'accueil

- Le menu d'accueil est implémenté dans Assets/Scripts/UI/MiniSubwayHomeMenu.cs.
- La génération de la scène se fait via le menu Unity Mini Subway > Créer la scène d'accueil, défini dans Assets/Editor/MiniSubwaySceneSetup.cs.
- Le menu est en français, portrait, dans le style de Art/Characters/Heroine/Reference/concept_home_screen.png : gare ensoleillée en primitives, carte joueur, pièces, réglages, logo, bouton Jouer, apprentissage des commandes, défi de réflexes et « Mes résultats ».
- Les sprites d'interface sont générés par `Tools/ui/build_home_ui.py` dans `Assets/Resources/MiniSubwayUI/` : modifier le script puis régénérer. Les textes restent des `Text` uGUI (police Lilita One, OFL).
- La progression hors ligne (pièces, niveau, résultats des réflexes, son) passe par `Assets/Scripts/Data/MiniSubwayProgress.cs` (PlayerPrefs). Ne pas afficher de valeurs fictives.
- Conserver le comportement hors ligne et ne pas ajouter de dépendance réseau.
- Le menu affiche le prefab `Assets/Characters/Heroine/Prefabs/Heroine.prefab` (champ `heroPrefab`, assigné par le générateur de scène). Le mannequin en primitives n'est qu'un secours si le prefab est absent.
- Ne pas annoncer que le bouton Jouer lance le parcours tant que la scène Game et ses scripts n'existent pas. Actuellement, il affiche un message de transition si la scène Game est absente.
- Toute évolution du menu doit rester utilisable sur écran tactile Android et être testée en orientation portrait.
