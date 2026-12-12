using UnityEngine;

/// <summary>
/// Offline player progress stored in PlayerPrefs (no server, no account).
/// Values only change through real play: coins stay at 0 until the run scene awards them.
/// </summary>
public static class MiniSubwayProgress
{
    private const string CoinsKey = "MiniSubway.Coins";
    private const string LevelKey = "MiniSubway.Level";
    private const string LevelProgressKey = "MiniSubway.LevelProgress";
    private const string ReflexBestKey = "MiniSubway.Reflex.Best";
    private const string ReflexLastKey = "MiniSubway.Reflex.Last";
    private const string ReflexPlaysKey = "MiniSubway.Reflex.Plays";
    private const string ReflexFastestKey = "MiniSubway.Reflex.Fastest";
    private const string SoundKey = "MiniSubway.Settings.Sound";

    public static int Coins
    {
        get { return PlayerPrefs.GetInt(CoinsKey, 0); }
        set { PlayerPrefs.SetInt(CoinsKey, Mathf.Max(0, value)); PlayerPrefs.Save(); }
    }

    public static int Level { get { return Mathf.Max(1, PlayerPrefs.GetInt(LevelKey, 1)); } }

    /// <summary>Progress towards the next level, 0..1.</summary>
    public static float LevelProgress { get { return Mathf.Clamp01(PlayerPrefs.GetFloat(LevelProgressKey, 0f)); } }

    public static int ReflexBest { get { return PlayerPrefs.GetInt(ReflexBestKey, 0); } }
    public static int ReflexLast { get { return PlayerPrefs.GetInt(ReflexLastKey, 0); } }
    public static int ReflexPlays { get { return PlayerPrefs.GetInt(ReflexPlaysKey, 0); } }

    /// <summary>Fastest correct answer in seconds, or 0 if none recorded yet.</summary>
    public static float ReflexFastest { get { return PlayerPrefs.GetFloat(ReflexFastestKey, 0f); } }

    public static bool SoundOn
    {
        get { return PlayerPrefs.GetInt(SoundKey, 1) == 1; }
        set { PlayerPrefs.SetInt(SoundKey, value ? 1 : 0); PlayerPrefs.Save(); }
    }

    /// <summary>Stores the result of a finished 20-second reflex challenge. Returns true on a new record.</summary>
    public static bool RecordReflex(int score, float fastestReaction)
    {
        bool record = score > ReflexBest;
        if (record) PlayerPrefs.SetInt(ReflexBestKey, score);
        PlayerPrefs.SetInt(ReflexLastKey, score);
        PlayerPrefs.SetInt(ReflexPlaysKey, ReflexPlays + 1);
        if (fastestReaction > 0f && (ReflexFastest <= 0f || fastestReaction < ReflexFastest))
            PlayerPrefs.SetFloat(ReflexFastestKey, fastestReaction);
        PlayerPrefs.Save();
        return record;
    }
}
