using UnityEngine;

/// <summary>
/// Moves a group of periodic set pieces (sleepers, columns, coins) towards the camera and wraps it,
/// so a character running in place appears to move forward. The group content must repeat every
/// <see cref="period"/> metres along Z and extend beyond the fog for the wrap to be invisible.
/// </summary>
public class ScrollLoop : MonoBehaviour
{
    public float speed = 4f;
    public float period = 6f;
    private Vector3 origin;
    private float offset;

    private void Start() { origin = transform.localPosition; }

    private void Update()
    {
        if (speed <= 0f || period <= 0f) return;
        offset = Mathf.Repeat(offset + speed * Time.deltaTime, period);
        transform.localPosition = origin - new Vector3(0f, 0f, offset);
    }
}
