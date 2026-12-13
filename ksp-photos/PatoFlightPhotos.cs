using System;
using System.Collections;
using System.IO;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.Flight, false)]
public sealed class PatoFlightPhotos : MonoBehaviour
{
    [Serializable]
    private sealed class CaptureRequest
    {
        public string vessel = "";
        public string body = "";
        public double ut = -1;
    }

    private string queue;
    private string crashFrames;
    private bool crashPending;
    private Guid lastCrashVessel;
    private float lastCrashAt;
    private float nextPoll;
    private bool capturing;
    // A request stays this long in the queue. The collector waits as long.
    private static readonly TimeSpan RequestLife = TimeSpan.FromSeconds(20);

    private void Start()
    {
        queue = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/Queue");
        crashFrames = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/Crash");
        nextPoll = Time.realtimeSinceStartup + 3f;
        GameEvents.onVesselWillDestroy.Add(OnVesselWillDestroy);
    }

    private void OnDestroy()
    {
        GameEvents.onVesselWillDestroy.Remove(OnVesselWillDestroy);
    }

    private void OnVesselWillDestroy(Vessel vessel)
    {
        Vessel active = FlightGlobals.ActiveVessel;
        if (crashPending || active == null || vessel == null || active.id != vessel.id || !HighLogic.LoadedSceneIsFlight)
            return;
        if (vessel.isEVA || vessel.vesselType == VesselType.Debris || vessel.vesselType == VesselType.Flag
            || vessel.vesselType == VesselType.SpaceObject || vessel.situation == Vessel.Situations.PRELAUNCH)
            return;
        // In the map view the screen shows orbits, not the crash: no frame then.
        if (!ShowsFlight())
            return;
        float now = Time.realtimeSinceStartup;
        if (lastCrashVessel == vessel.id && now - lastCrashAt < 5f)
            return;
        lastCrashVessel = vessel.id;
        lastCrashAt = now;
        crashPending = true;
        string stem = vessel.id.ToString("N") + "-" +
            DateTime.UtcNow.Ticks.ToString(System.Globalization.CultureInfo.InvariantCulture);
        StartCoroutine(Capture(null, Path.Combine(crashFrames, stem + ".jpg"), true));
    }

    private void Update()
    {
        if (capturing || crashPending || Time.realtimeSinceStartup < nextPoll)
            return;
        nextPoll = Time.realtimeSinceStartup + 0.25f;
        // The map view and the pause menu would fill the frame. The request
        // waits for the flight view instead; nothing on screen is changed.
        if (!ShowsFlight() || !Directory.Exists(queue))
            return;
        try
        {
            foreach (string file in Directory.GetFiles(queue, "*.request"))
            {
                Guid id;
                if (!Guid.TryParseExact(Path.GetFileNameWithoutExtension(file), "N", out id))
                    continue;
                CaptureRequest request = null;
                if (DateTime.UtcNow - File.GetLastWriteTimeUtc(file) < RequestLife
                    && new FileInfo(file).Length <= 1024)
                    request = JsonUtility.FromJson<CaptureRequest>(File.ReadAllText(file));
                File.Delete(file);
                if (!Matches(request))
                    continue;
                capturing = true;
                StartCoroutine(Capture(request, Path.Combine(queue, id.ToString("N") + ".jpg")));
                break;
            }
        }
        catch (Exception error)
        {
            Debug.LogWarning("[PATO Flight Photos] " + error.GetType().Name);
        }
    }

    // The flight scene is on screen: no map view and no pause menu over it.
    private static bool ShowsFlight()
    {
        return HighLogic.LoadedSceneIsFlight && !MapView.MapIsEnabled && !FlightDriver.Pause;
    }

    private static bool Matches(CaptureRequest request)
    {
        Vessel active = FlightGlobals.ActiveVessel;
        return request != null && FlightGlobals.ready && active != null
            && active.vesselName == request.vessel && active.mainBody.bodyName == request.body
            && Math.Abs(Planetarium.GetUniversalTime() - request.ut) <= 24;
    }

    private IEnumerator Capture(CaptureRequest request, string path, bool crash = false)
    {
        int requestedFrame = Time.frameCount;
        yield return new WaitForEndOfFrame();
        Texture2D frame = null;
        Texture2D resized = null;
        RenderTexture target = null;
        RenderTexture previous = RenderTexture.active;
        try
        {
            if (crash ? !ShowsFlight() || Time.frameCount > requestedFrame + 1
                      : crashPending || !ShowsFlight() || !Matches(request))
                yield break;
            frame = ScreenCapture.CaptureScreenshotAsTexture();
            if (frame == null)
                yield break;
            float scale = Mathf.Min(1f, 1280f / Mathf.Max(frame.width, frame.height));
            int width = Mathf.Max(1, Mathf.RoundToInt(frame.width * scale));
            int height = Mathf.Max(1, Mathf.RoundToInt(frame.height * scale));
            target = RenderTexture.GetTemporary(width, height);
            Graphics.Blit(frame, target);
            RenderTexture.active = target;
            resized = new Texture2D(width, height, TextureFormat.RGB24, false);
            resized.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
            byte[] jpeg = resized.EncodeToJPG(76);
            if (jpeg.Length > 300000)
                jpeg = resized.EncodeToJPG(48);
            if (jpeg.Length <= 300000)
            {
                if (crash) Directory.CreateDirectory(crashFrames);
                string temporary = path + ".tmp";
                try
                {
                    File.WriteAllBytes(temporary, jpeg);
                    File.Move(temporary, path);
                }
                finally
                {
                    File.Delete(temporary);
                }
            }
        }
        finally
        {
            RenderTexture.active = previous;
            if (target != null) RenderTexture.ReleaseTemporary(target);
            if (resized != null) Destroy(resized);
            if (frame != null) Destroy(frame);
            if (crash) crashPending = false;
            else capturing = false;
        }
    }
}
