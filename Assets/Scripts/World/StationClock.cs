using UnityEngine;

/// <summary>Rotates the hour/minute hands of the station clock to the device time, once per second.</summary>
public class StationClock : MonoBehaviour
{
    public Transform hourHand;
    public Transform minuteHand;
    private float nextUpdate;

    private void Update()
    {
        if (Time.unscaledTime < nextUpdate) return;
        nextUpdate = Time.unscaledTime + 1f;
        System.DateTime now = System.DateTime.Now;
        float minutes = now.Minute + now.Second / 60f;
        float hours = (now.Hour % 12) + minutes / 60f;
        // Sprites face the camera (-Z side); a negative Z angle turns clockwise as seen from the camera.
        if (minuteHand != null) minuteHand.localRotation = Quaternion.Euler(0f, 0f, -minutes * 6f);
        if (hourHand != null) hourHand.localRotation = Quaternion.Euler(0f, 0f, -hours * 30f);
    }
}
