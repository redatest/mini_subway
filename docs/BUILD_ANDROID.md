# Construire l'APK Android

L'APK contient pour l'instant **l'écran d'accueil seulement** : héroïne, apprentissage des commandes, défi réflexes, Mes résultats et réglages. La scène de jeu (parcours) n'existe pas encore ; le bouton JOUER affiche donc un message d'attente.

Version Unity du projet : **6000.3.30f1** (Unity 6.3 LTS), dans `ProjectSettings/ProjectVersion.txt`.

## Option 1 — Automatique sur GitHub (sans installer Android Studio)

Le workflow `.github/workflows/build-android.yml` construit l'APK avec GameCI (Unity dans Docker) à chaque push sur `main` ou `claude/**` qui touche `Assets/`, `Packages/` ou `ProjectSettings/`. On peut aussi le lancer à la main : onglet **Actions** → **Build APK Android** → **Run workflow**.

### Secrets à créer une seule fois

Dans GitHub : **Settings → Secrets and variables → Actions → New repository secret**.

| Secret | Contenu |
|---|---|
| `UNITY_LICENSE` | Tout le contenu du fichier `Unity_lic.ulf` (licence Unity Personal gratuite) |
| `UNITY_EMAIL` | E-mail du compte Unity |
| `UNITY_PASSWORD` | Mot de passe du compte Unity |

Pour obtenir `Unity_lic.ulf` :

1. Installer Unity Hub sur ton PC.
2. Se connecter avec ton compte Unity.
3. Dans **Manage licenses**, ajouter une licence **Personal** (gratuite).
4. Le fichier se trouve ici :
   - Windows : `C:\ProgramData\Unity\Unity_lic.ulf`
   - macOS : `/Library/Application Support/Unity/Unity_lic.ulf`
   - Linux : `~/.local/share/unity3d/Unity/Unity_lic.ulf`
5. L'ouvrir avec un éditeur de texte et copier tout son contenu dans le secret `UNITY_LICENSE`.

Ne colle jamais ces valeurs dans une conversation ni dans un fichier du dépôt.

### Récupérer l'APK

Quand le run est vert : ouvrir le run dans l'onglet **Actions**, section **Artifacts**, puis télécharger `MiniSubway-apk` (un zip qui contient `MiniSubway.apk`). Il reste disponible 30 jours.

Le premier build est long : environ 30 à 60 minutes (téléchargement de l'image Unity et import des assets). Les suivants réutilisent le cache `Library`.

## Option 2 — Depuis l'éditeur Unity

1. Installer Unity 6000.3.30f1 avec le module **Android Build Support**, qui inclut OpenJDK et Android SDK/NDK.
2. Ouvrir le dossier du dépôt avec Unity Hub.
3. Lancer **Mini Subway → Construire l'APK Android**. Cette commande :
   - régénère la scène d'accueil ;
   - configure le joueur (portrait, IL2CPP, ARM64 + ARMv7, identifiant `com.minisubway.game`) ;
   - construit `Builds/Android/MiniSubway.apk`.

En ligne de commande :

```bash
Unity -batchmode -nographics -projectPath . -buildTarget Android -executeMethod MiniSubwayBuild.BuildAndroidCI -customBuildPath Builds/Android/MiniSubway.apk -logFile -
```

## Installer sur le téléphone

1. Copier `MiniSubway.apk` sur le téléphone.
2. L'ouvrir et autoriser l'installation depuis cette source (« sources inconnues »).

L'APK est signé avec la **clé de debug** d'Unity : il convient pour tester, pas pour le Play Store. La publication demandera un keystore de release et un AAB.

## Limites

- Le projet n'a encore jamais été ouvert dans Unity. Le premier build peut échouer sur un détail d'import, par exemple les réglages du modèle FBX ou le package uGUI. Dans ce cas, le journal du run GitHub indique l'erreur exacte à corriger.
- Seuls `ProjectSettings/ProjectVersion.txt` et `Packages/manifest.json` sont versionnés. Unity crée les autres réglages au premier lancement ; il faudra les versionner ensuite.
