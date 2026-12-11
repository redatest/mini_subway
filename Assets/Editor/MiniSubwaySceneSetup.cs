#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using System.IO;

public static class MiniSubwaySceneSetup
{
    [MenuItem("Mini Subway/Créer la scène d'accueil")]
    public static void CreateHomeScene()
    {
        const string folder = "Assets/Scenes";
        const string path = folder + "/MainMenu.unity";
        if (!Directory.Exists(folder)) Directory.CreateDirectory(folder);

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        GameObject root = new GameObject("Mini Subway Home Menu");
        MiniSubwayHomeMenu menu = root.AddComponent<MiniSubwayHomeMenu>();

        // Héroïne 3D : prefab rigged si le modèle est présent, sinon le menu garde le mannequin provisoire.
        GameObject heroPrefab = HeroineSetup.EnsureHeroineAssets();
        if (heroPrefab != null)
        {
            SerializedObject serializedMenu = new SerializedObject(menu);
            serializedMenu.FindProperty("heroPrefab").objectReferenceValue = heroPrefab;
            serializedMenu.ApplyModifiedPropertiesWithoutUndo();
        }
        EditorSceneManager.SaveScene(scene, path);

        EditorBuildSettingsScene[] current = EditorBuildSettings.scenes;
        bool exists = false;
        foreach (EditorBuildSettingsScene entry in current)
            if (entry.path == path) exists = true;

        if (!exists)
        {
            var updated = new EditorBuildSettingsScene[current.Length + 1];
            for (int i = 0; i < current.Length; i++) updated[i] = current[i];
            updated[current.Length] = new EditorBuildSettingsScene(path, true);
            EditorBuildSettings.scenes = updated;
        }

        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        EditorSceneManager.OpenScene(path);
        Debug.Log("Mini Subway : scène d'accueil créée dans " + path);
    }
}
#endif