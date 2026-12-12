using UnityEditor;

/// <summary>
/// Import settings for the generated home-screen sprites (Tools/ui/build_home_ui.py output) in
/// Assets/Resources/MiniSubwayUI: Sprite type (no power-of-two rescale), no mipmaps, clamp,
/// Android ASTC 6x6. Applied on first import only, so manual tweaks in the Inspector are kept.
/// </summary>
public class MiniSubwayUIImportSettings : AssetPostprocessor
{
    private const string Folder = "Assets/Resources/MiniSubwayUI/";

    private void OnPreprocessTexture()
    {
        if (!assetPath.StartsWith(Folder) || !assetImporter.importSettingsMissing) return;
        TextureImporter importer = (TextureImporter)assetImporter;
        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.mipmapEnabled = false;
        importer.alphaIsTransparency = true;
        importer.wrapMode = UnityEngine.TextureWrapMode.Clamp;
        importer.npotScale = TextureImporterNPOTScale.None;
        importer.textureCompression = TextureImporterCompression.CompressedHQ;

        TextureImporterPlatformSettings android = importer.GetPlatformTextureSettings("Android");
        android.overridden = true;
        android.maxTextureSize = 1024;
        android.format = TextureImporterFormat.ASTC_6x6;
        importer.SetPlatformTextureSettings(android);
    }
}
