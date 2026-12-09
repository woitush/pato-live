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
    private float nextPoll;
    private bool capturing;

    private void Start()
    {
        queue = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/Queue");
        nextPoll = Time.realtimeSinceStartup + 3f;
    }

    private void Update()
    {
        if (capturing || Time.realtimeSinceStartup < nextPoll)
            return;
        nextPoll = Time.realtimeSinceStartup + 0.25f;
        if (!Directory.Exists(queue))
            return;
        try
        {
            foreach (string file in Directory.GetFiles(queue, "*.request"))
            {
                Guid id;
                if (!Guid.TryParseExact(Path.GetFileNameWithoutExtension(file), "N", out id))
                    continue;
                CaptureRequest request = null;
                if (DateTime.UtcNow - File.GetLastWriteTimeUtc(file) < TimeSpan.FromSeconds(6)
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

    private static bool Matches(CaptureRequest request)
    {
        Vessel active = FlightGlobals.ActiveVessel;
        return request != null && FlightGlobals.ready && active != null
            && active.vesselName == request.vessel && active.mainBody.bodyName == request.body
            && Math.Abs(Planetarium.GetUniversalTime() - request.ut) <= 24;
    }

    private IEnumerator Capture(CaptureRequest request, string path)
    {
        yield return new WaitForEndOfFrame();
        Texture2D frame = null;
        Texture2D resized = null;
        RenderTexture target = null;
        RenderTexture previous = RenderTexture.active;
        try
        {
            if (!Matches(request))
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
            capturing = false;
        }
    }
}
