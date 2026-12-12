using UnityEngine;

/// <summary>Gentle scale pulse for a call-to-action (the JOUER button). Uses unscaled time.</summary>
public class UIPulse : MonoBehaviour
{
    [SerializeField] private float amplitude = 0.035f;
    [SerializeField] private float speed = 2.4f;

    private void Update()
    {
        float s = 1f + Mathf.Sin(Time.unscaledTime * speed) * amplitude;
        transform.localScale = new Vector3(s, s, 1f);
    }
}
