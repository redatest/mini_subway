using System;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

/// <summary>
/// Android APK build for Mini Subway.
/// - Menu "Mini Subway/Construire l'APK Android" in the editor.
/// - Command line / CI (GameCI): -executeMethod MiniSubwayBuild.BuildAndroidCI [-customBuildPath path/to/file.apk]
/// Regenerates the home scene (heroine prefab, material, controller) before building, so the repository
/// does not need a committed scene. Signed with Unity's debug key: for side-loading tests only, not for the Play Store.
/// </summary>
public static class MiniSubwayBuild
{
    private const string DefaultApkPath = "Builds/Android/MiniSubway.apk";
    private const string ScenePath = "Assets/Scenes/MainMenu.unity";
    private const string ApplicationId = "com.minisubway.game";

    [MenuItem("Mini Subway/Construire l'APK Android")]
    public static void BuildFromMenu()
    {
        BuildReport report = Build(DefaultApkPath);
        if (report.summary.result == BuildResult.Succeeded) EditorUtility.RevealInFinder(DefaultApkPath);
    }

    /// <summary>Entry point for batch mode. Exits with 0 on success, 1 on failure.</summary>
    public static void BuildAndroidCI()
    {
        int code = 1;
        try
        {
            string path = GetArgument("-customBuildPath");
            if (string.IsNullOrEmpty(path)) path = DefaultApkPath;
            if (!path.EndsWith(".apk", StringComparison.OrdinalIgnoreCase)) path = System.IO.Path.Combine(path, "MiniSubway.apk");
            BuildReport report = Build(path);
            code = report.summary.result == BuildResult.Succeeded ? 0 : 1;
        }
        catch (Exception e)
        {
            Debug.LogException(e);
        }
        EditorApplication.Exit(code);
    }

    private static BuildReport Build(string apkPath)
    {
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Android, BuildTarget.Android);

        MiniSubwaySceneSetup.CreateHomeScene();
        ConfigurePlayer();
        EditorUserBuildSettings.buildAppBundle = false; // APK for direct installation

        string dir = System.IO.Path.GetDirectoryName(apkPath);
        if (!string.IsNullOrEmpty(dir)) System.IO.Directory.CreateDirectory(dir);

        BuildPlayerOptions options = new BuildPlayerOptions
        {
            scenes = new[] { ScenePath },
            locationPathName = apkPath,
            target = BuildTarget.Android,
            targetGroup = BuildTargetGroup.Android,
            options = BuildOptions.None
        };
        BuildReport report = BuildPipeline.BuildPlayer(options);
        BuildSummary s = report.summary;
        Debug.Log("Mini Subway build : " + s.result + " — " + apkPath + " — " + (s.totalSize / (1024 * 1024)) + " Mo, "
                  + s.totalErrors + " erreur(s), " + s.totalWarnings + " avertissement(s)");
        return report;
    }

    private static void ConfigurePlayer()
    {
        PlayerSettings.companyName = "Mini Subway";
        PlayerSettings.productName = "Mini Subway";
        PlayerSettings.bundleVersion = "0.1.0";
        PlayerSettings.Android.bundleVersionCode = 1;
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        // IL2CPP + ARM64 is required by recent 64-bit-only phones; ARMv7 kept for older devices.
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64 | AndroidArchitecture.ARMv7;
#if UNITY_2021_2_OR_NEWER
        PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Android, ApplicationId);
        PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
#else
        PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android, ApplicationId);
        PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.IL2CPP);
#endif
    }

    private static string GetArgument(string name)
    {
        string[] args = Environment.GetCommandLineArgs();
        for (int i = 0; i < args.Length - 1; i++)
            if (args[i] == name) return args[i + 1];
        return null;
    }
}
