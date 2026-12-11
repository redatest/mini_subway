#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

/// <summary>
/// Import settings applied automatically to the heroine model (Assets/Characters/Heroine/Models).
/// Applied only on the first import (importSettingsMissing) so manual tweaks in the Inspector are kept.
/// </summary>
public class HeroineImportSettings : AssetPostprocessor
{
    public const string ModelFolder = "Assets/Characters/Heroine/Models/";
    public const string TextureFolder = "Assets/Characters/Heroine/Textures/";

    /// <summary>Clips that loop. All other clips play once.</summary>
    private static readonly string[] LoopingClips = { "Idle", "Run" };

    private static bool IsHeroineModel(string path)
    {
        return path.StartsWith(ModelFolder) && path.ToLowerInvariant().EndsWith(".fbx");
    }

    private void OnPreprocessModel()
    {
        if (!IsHeroineModel(assetPath)) return;
        ModelImporter importer = (ModelImporter)assetImporter;
        if (!importer.importSettingsMissing) return;

        importer.globalScale = 1f;
        importer.useFileScale = true;
        importer.bakeAxisConversion = true;
        importer.importBlendShapes = false;
        importer.importCameras = false;
        importer.importLights = false;
        importer.importNormals = ModelImporterNormals.Import;
        importer.meshCompression = ModelImporterMeshCompression.Off;
        importer.isReadable = false;

        // Humanoid rig: bone names follow Unity's HumanBodyBones naming, so the avatar maps automatically.
        importer.animationType = ModelImporterAnimationType.Human;
        importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        importer.optimizeGameObjects = false;
        importer.importAnimation = true;
        importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
    }

    private void OnPreprocessAnimation()
    {
        if (!IsHeroineModel(assetPath)) return;
        ModelImporter importer = (ModelImporter)assetImporter;
        if (!importer.importSettingsMissing) return;

        ModelImporterClipAnimation[] clips = importer.defaultClipAnimations;
        for (int i = 0; i < clips.Length; i++)
        {
            ModelImporterClipAnimation clip = clips[i];
            // Blender exports takes as "Armature|Action": keep only the action name.
            string take = clip.takeName;
            int bar = take.LastIndexOf('|');
            string name = bar >= 0 ? take.Substring(bar + 1) : take;
            bool loop = System.Array.IndexOf(LoopingClips, name) >= 0;

            clip.name = name;
            clip.loopTime = loop;
            clip.loopPose = loop;
            // In-place animations: gameplay code moves the character, the clips only animate the body.
            clip.lockRootRotation = true;
            clip.keepOriginalOrientation = true;
            clip.lockRootHeightY = true;
            clip.keepOriginalPositionY = true;
            clip.lockRootPositionXZ = true;
            clip.keepOriginalPositionXZ = true;
            clips[i] = clip;
        }
        importer.clipAnimations = clips;
    }

    private void OnPreprocessTexture()
    {
        if (!assetPath.StartsWith(TextureFolder)) return;
        TextureImporter importer = (TextureImporter)assetImporter;
        if (!importer.importSettingsMissing) return;

        importer.textureType = TextureImporterType.Default;
        importer.sRGBTexture = true;
        importer.mipmapEnabled = true;
        importer.maxTextureSize = 2048;
        importer.wrapMode = TextureWrapMode.Clamp;
        importer.anisoLevel = 2;

        // Android: ASTC 6x6 keeps the polka dots and lace readable at a reasonable memory cost.
        TextureImporterPlatformSettings android = importer.GetPlatformTextureSettings("Android");
        android.overridden = true;
        android.maxTextureSize = 1024;
        android.format = TextureImporterFormat.ASTC_6x6;
        importer.SetPlatformTextureSettings(android);
    }
}
#endif
