using UnityEngine;

/// <summary>Cheap spin for a billboard coin sprite: scales X with a cosine (no allocation).</summary>
public class CoinSpin : MonoBehaviour
{
    [SerializeField] private float turnsPerSecond = 0.6f;
    [SerializeField] private float bobHeight = 0.06f;
    private Vector3 baseScale;
    private float baseY, phase;

    private void Start()
    {
        baseScale = transform.localScale;
        baseY = transform.localPosition.y;
        phase = transform.position.z * 0.7f;
    }

    private void Update()
    {
        float t = Time.time * turnsPerSecond * Mathf.PI * 2f + phase;
        float x = Mathf.Cos(t);
        transform.localScale = new Vector3(baseScale.x * Mathf.Max(0.08f, Mathf.Abs(x)), baseScale.y, baseScale.z);
        Vector3 p = transform.localPosition;
        p.y = baseY + Mathf.Sin(t * 0.5f) * bobHeight;
        transform.localPosition = p;
    }
}
