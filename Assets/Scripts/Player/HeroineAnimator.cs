using UnityEngine;

/// <summary>
/// Thin wrapper around the heroine's Animator (AC_Heroine). Gameplay code calls these methods;
/// it does not move the character (clips are in place, root motion is disabled).
/// </summary>
[RequireComponent(typeof(Animator))]
public class HeroineAnimator : MonoBehaviour
{
    public const string RunningParam = "Running";
    public const string JumpParam = "Jump";
    public const string SlideParam = "Slide";
    public const string LeftParam = "Left";
    public const string RightParam = "Right";

    private static readonly int RunningId = Animator.StringToHash(RunningParam);
    private static readonly int JumpId = Animator.StringToHash(JumpParam);
    private static readonly int SlideId = Animator.StringToHash(SlideParam);
    private static readonly int LeftId = Animator.StringToHash(LeftParam);
    private static readonly int RightId = Animator.StringToHash(RightParam);

    [Tooltip("Start in the Run state instead of Idle (the home screen keeps Idle).")]
    [SerializeField] private bool runOnStart = false;

    private Animator animator;

    public Animator Animator
    {
        get
        {
            if (animator == null) animator = GetComponent<Animator>();
            return animator;
        }
    }

    private void Start()
    {
        if (runOnStart) SetRunning(true);
    }

    public void SetRunning(bool running) { Animator.SetBool(RunningId, running); }

    public void Jump() { Animator.SetTrigger(JumpId); }

    public void Slide() { Animator.SetTrigger(SlideId); }

    /// <summary>direction &lt; 0: left lane, direction &gt; 0: right lane.</summary>
    public void ChangeLane(int direction)
    {
        if (direction < 0) Animator.SetTrigger(LeftId);
        else if (direction > 0) Animator.SetTrigger(RightId);
    }
}
