#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

/// <summary>
/// Builds the heroine's Unity assets from the imported FBX:
/// material (URP Lit or Standard), Animator Controller and prefab.
/// Menu: Mini Subway > Préparer l'héroïne. Also called by the home scene generator.
/// </summary>
public static class HeroineSetup
{
    public const string Root = "Assets/Characters/Heroine";
    public const string ModelPath = Root + "/Models/Heroine.fbx";
    public const string TexturePath = Root + "/Textures/T_Heroine_BaseColor.png";
    public const string MaterialPath = Root + "/Materials/M_Heroine.mat";
    public const string ControllerPath = Root + "/Animations/AC_Heroine.controller";
    public const string PrefabPath = Root + "/Prefabs/Heroine.prefab";

    public static readonly string[] ClipNames = { "Idle", "Run", "Jump", "Slide", "Left", "Right" };

    [MenuItem("Mini Subway/Préparer l'héroïne")]
    public static void SetupFromMenu()
    {
        GameObject prefab = EnsureHeroineAssets();
        if (prefab != null)
        {
            Selection.activeObject = prefab;
            EditorGUIUtility.PingObject(prefab);
        }
    }

    /// <summary>Creates or refreshes material, controller and prefab. Returns the prefab, or null on failure.</summary>
    public static GameObject EnsureHeroineAssets()
    {
        if (AssetImporter.GetAtPath(ModelPath) == null)
        {
            Debug.LogWarning("Mini Subway : modèle introuvable (" + ModelPath + "). Le mannequin provisoire sera utilisé.");
            return null;
        }

        Material material = EnsureMaterial();
        RemapModelMaterial(material); // may reimport the FBX: load the model afterwards
        GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
        if (model == null) return null;

        Dictionary<string, AnimationClip> clips = LoadClips();
        foreach (string name in ClipNames)
        {
            if (!clips.ContainsKey(name))
                Debug.LogWarning("Mini Subway : animation '" + name + "' absente de " + ModelPath);
        }

        AnimatorController controller = EnsureController(clips);
        GameObject prefab = EnsurePrefab(model, controller);
        AssetDatabase.SaveAssets();
        Debug.Log("Mini Subway : héroïne prête (" + PrefabPath + ").");
        return prefab;
    }

    private static void EnsureFolder(string assetFolder)
    {
        if (AssetDatabase.IsValidFolder(assetFolder)) return;
        string parent = Path.GetDirectoryName(assetFolder).Replace('\\', '/');
        EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, Path.GetFileName(assetFolder));
    }

    private static Material EnsureMaterial()
    {
        EnsureFolder(Root + "/Materials");
        Material material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        Shader shader = Shader.Find("Universal Render Pipeline/Lit");
        if (shader == null) shader = Shader.Find("Standard");
        if (material == null)
        {
            material = new Material(shader) { name = "M_Heroine" };
            AssetDatabase.CreateAsset(material, MaterialPath);
        }
        else if (material.shader != shader)
        {
            material.shader = shader;
        }

        Texture2D baseColor = AssetDatabase.LoadAssetAtPath<Texture2D>(TexturePath);
        if (baseColor != null) material.mainTexture = baseColor;
        material.color = Color.white;
        if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", 0.25f);
        if (material.HasProperty("_Glossiness")) material.SetFloat("_Glossiness", 0.25f);
        if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", 0f);
        EditorUtility.SetDirty(material);
        return material;
    }

    private static void RemapModelMaterial(Material material)
    {
        ModelImporter importer = AssetImporter.GetAtPath(ModelPath) as ModelImporter;
        if (importer == null) return;
        var id = new AssetImporter.SourceAssetIdentifier(typeof(Material), "M_Heroine");
        Dictionary<AssetImporter.SourceAssetIdentifier, Object> map = importer.GetExternalObjectMap();
        Object current;
        if (map.TryGetValue(id, out current) && current == material) return;
        importer.AddRemap(id, material);
        importer.SaveAndReimport();
    }

    private static Dictionary<string, AnimationClip> LoadClips()
    {
        var clips = new Dictionary<string, AnimationClip>();
        foreach (Object asset in AssetDatabase.LoadAllAssetsAtPath(ModelPath))
        {
            AnimationClip clip = asset as AnimationClip;
            if (clip == null || clip.name.StartsWith("__preview__")) continue;
            string name = clip.name;
            int bar = name.LastIndexOf('|');
            if (bar >= 0) name = name.Substring(bar + 1);
            clips[name] = clip;
        }
        return clips;
    }

    private static AnimatorController EnsureController(Dictionary<string, AnimationClip> clips)
    {
        EnsureFolder(Root + "/Animations");
        // Rebuilt every time so it always matches the clips in the FBX.
        if (AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath) != null)
            AssetDatabase.DeleteAsset(ControllerPath);

        AnimatorController controller = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
        controller.AddParameter(HeroineAnimator.RunningParam, AnimatorControllerParameterType.Bool);
        controller.AddParameter(HeroineAnimator.JumpParam, AnimatorControllerParameterType.Trigger);
        controller.AddParameter(HeroineAnimator.SlideParam, AnimatorControllerParameterType.Trigger);
        controller.AddParameter(HeroineAnimator.LeftParam, AnimatorControllerParameterType.Trigger);
        controller.AddParameter(HeroineAnimator.RightParam, AnimatorControllerParameterType.Trigger);

        AnimatorStateMachine sm = controller.layers[0].stateMachine;
        AnimatorState idle = AddState(sm, "Idle", clips, new Vector3(300, 0, 0));
        AnimatorState run = AddState(sm, "Run", clips, new Vector3(300, 120, 0));
        sm.defaultState = idle;

        AnimatorStateTransition toRun = idle.AddTransition(run);
        toRun.hasExitTime = false;
        toRun.duration = 0.15f;
        toRun.AddCondition(AnimatorConditionMode.If, 0f, HeroineAnimator.RunningParam);

        AnimatorStateTransition toIdle = run.AddTransition(idle);
        toIdle.hasExitTime = false;
        toIdle.duration = 0.2f;
        toIdle.AddCondition(AnimatorConditionMode.IfNot, 0f, HeroineAnimator.RunningParam);

        string[] actions = { "Jump", "Slide", "Left", "Right" };
        float[] exitTimes = { 0.92f, 0.9f, 0.85f, 0.85f };
        for (int i = 0; i < actions.Length; i++)
        {
            AnimatorState state = AddState(sm, actions[i], clips, new Vector3(600, -60 + i * 80, 0));
            AnimatorStateTransition enter = sm.AddAnyStateTransition(state);
            enter.hasExitTime = false;
            enter.duration = 0.08f;
            enter.canTransitionToSelf = false;
            enter.AddCondition(AnimatorConditionMode.If, 0f, actions[i]);

            AnimatorStateTransition backToRun = state.AddTransition(run);
            backToRun.hasExitTime = true;
            backToRun.exitTime = exitTimes[i];
            backToRun.duration = 0.12f;
            backToRun.AddCondition(AnimatorConditionMode.If, 0f, HeroineAnimator.RunningParam);

            AnimatorStateTransition backToIdle = state.AddTransition(idle);
            backToIdle.hasExitTime = true;
            backToIdle.exitTime = exitTimes[i];
            backToIdle.duration = 0.2f;
            backToIdle.AddCondition(AnimatorConditionMode.IfNot, 0f, HeroineAnimator.RunningParam);
        }
        EditorUtility.SetDirty(controller);
        return controller;
    }

    private static AnimatorState AddState(AnimatorStateMachine sm, string name,
        Dictionary<string, AnimationClip> clips, Vector3 position)
    {
        AnimatorState state = sm.AddState(name, position);
        AnimationClip clip;
        if (clips.TryGetValue(name, out clip)) state.motion = clip;
        state.writeDefaultValues = true;
        return state;
    }

    private static GameObject EnsurePrefab(GameObject model, AnimatorController controller)
    {
        EnsureFolder(Root + "/Prefabs");
        GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(model);
        try
        {
            instance.name = "Heroine";
            Animator animator = instance.GetComponent<Animator>();
            if (animator == null) animator = instance.AddComponent<Animator>();
            animator.runtimeAnimatorController = controller;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            if (instance.GetComponent<HeroineAnimator>() == null) instance.AddComponent<HeroineAnimator>();

            foreach (SkinnedMeshRenderer smr in instance.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                smr.quality = SkinQuality.Bone4;
                smr.updateWhenOffscreen = false;
                smr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            }
            return PrefabUtility.SaveAsPrefabAsset(instance, PrefabPath);
        }
        finally
        {
            Object.DestroyImmediate(instance);
        }
    }
}
#endif
