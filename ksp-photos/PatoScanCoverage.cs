using System;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using UnityEngine;

// Observe a completed SCANsat pass on the locally flown vessel. Reading the
// difference around the pass excludes inherited maps and other background vessels.
[KSPAddon(KSPAddon.Startup.Flight, false)]
public sealed class PatoScanCoverage : MonoBehaviour
{
    private const int Width = 360, Height = 180, LayerBytes = Width * Height / 8;
    private static readonly int[] Layers = { 1 << 3, 3, (1 << 2) | (1 << 6) };
    private static readonly Regex BodyPattern = new Regex(@"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}$");
    private static readonly short[,] Before = new short[Width, Height];
    private static PatoScanCoverage instance;
    private static FieldInfo coverage;
    private static Func<bool> spectating;
    private static bool patchInstalled;
    private string body, directory;
    private byte[] mask;
    private bool dirty;
    private float nextWrite;

    [Serializable]
    private sealed class Snapshot
    {
        public string body;
        public string mask;
    }

    private void Start()
    {
        if (HighLogic.SaveFolder != "LunaMultiplayer") return;
        directory = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/ScanCoverage");
        instance = this;
        if (patchInstalled) return;
        try { patchInstalled = InstallObserver(); }
        catch (Exception error) { Debug.LogWarning("[PATO] SCANsat coverage unavailable: " + error.GetType().Name); }
    }

    private static bool InstallObserver()
    {
        const BindingFlags members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
        Type controller = null, harmony = null, luna = null;
        foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            if (controller == null) controller = assembly.GetType("SCANsat.SCANcontroller");
            if (harmony == null) harmony = assembly.GetType("HarmonyLib.Harmony");
            if (luna == null) luna = assembly.GetType("LmpClient.VesselUtilities.VesselCommon");
            if (controller != null && harmony != null && luna != null) break;
        }
        if (controller == null || harmony == null || luna == null) return false;
        PropertyInfo status = luna.GetProperty("IsSpectating", BindingFlags.Public | BindingFlags.Static);
        if (status == null) return false;
        spectating = (Func<bool>)Delegate.CreateDelegate(typeof(Func<bool>), status.GetGetMethod());
        MethodInfo pass = controller.GetMethod("doScanPass", members);
        if (pass == null) return false;
        ParameterInfo[] parameters = pass.GetParameters();
        if (parameters.Length != 6 || parameters[1].ParameterType != typeof(Vessel)) return false;
        coverage = parameters[2].ParameterType.GetField("coverage", members);
        if (coverage == null || coverage.FieldType != typeof(short[,])) return false;
        Type patchType = harmony.Assembly.GetType("HarmonyLib.HarmonyMethod");
        if (patchType == null) return false;
        const BindingFlags hooks = BindingFlags.Static | BindingFlags.NonPublic;
        var prefix = Activator.CreateInstance(patchType, typeof(PatoScanCoverage).GetMethod("BeforePass", hooks));
        var postfix = Activator.CreateInstance(patchType, typeof(PatoScanCoverage).GetMethod("AfterPass", hooks));
        var patch = harmony.GetMethod("Patch", new[] { typeof(MethodBase), patchType, patchType, patchType, patchType });
        if (patch == null) return false;
        patch.Invoke(Activator.CreateInstance(harmony, "pato.scans"), new object[] { pass, prefix, postfix, null, null });
        Debug.Log("[PATO] SCANsat pass observer ready");
        return true;
    }

    private static void BeforePass(Vessel __1, object __2, out string __state)
    {
        __state = null;
        if (instance == null || spectating() || __1 == null || __1 != FlightGlobals.ActiveVessel || __1.mainBody == null) return;
        if (__2 == null || !BodyPattern.IsMatch(__1.mainBody.bodyName)) return;
        var current = coverage.GetValue(__2) as short[,];
        if (current == null || current.GetLength(0) != Width || current.GetLength(1) != Height) return;
        Array.Copy(current, Before, current.Length);
        __state = __1.mainBody.bodyName;
    }

    private static void AfterPass(object __2, string __state)
    {
        if (instance == null || __state == null) return;
        var current = coverage.GetValue(__2) as short[,];
        if (current != null) instance.Capture(__state, current);
    }

    private void Capture(string nextBody, short[,] current)
    {
        if (body != nextBody)
        {
            if (!Flush()) return;
            body = nextBody;
            mask = new byte[Layers.Length * LayerBytes];
            try
            {
                var old = JsonUtility.FromJson<Snapshot>(File.ReadAllText(Filename()));
                var bytes = Convert.FromBase64String(old.mask);
                if (old.body == body && bytes.Length == mask.Length) mask = bytes;
            }
            catch (Exception error)
            {
                if (!(error is IOException || error is UnauthorizedAccessException || error is ArgumentException ||
                      error is FormatException || error is NullReferenceException))
                    throw;
            }
        }
        for (int x = 0; x < Width; x++)
            for (int y = 0; y < Height; y++)
            {
                int after = current[x, y], before = Before[x, y];
                if (after == before) continue;
                int index = y * Width + x;
                for (int layer = 0; layer < Layers.Length; layer++)
                {
                    if ((after & Layers[layer] & ~before) == 0) continue;
                    int at = layer * LayerBytes + index / 8;
                    byte currentByte = mask[at];
                    mask[at] |= (byte)(1 << (index % 8));
                    dirty |= currentByte != mask[at];
                }
            }
    }

    private string Filename() { return Path.Combine(directory, body + ".json"); }

    private bool Flush()
    {
        if (!dirty) return true;
        try
        {
            Directory.CreateDirectory(directory);
            string file = Filename(), temporary = file + ".tmp";
            File.WriteAllText(temporary, JsonUtility.ToJson(new Snapshot { body = body, mask = Convert.ToBase64String(mask) }));
            if (File.Exists(file)) File.Replace(temporary, file, null);
            else File.Move(temporary, file);
            dirty = false;
            return true;
        }
        catch (IOException) { return false; }
        catch (UnauthorizedAccessException) { return false; }
    }

    private void Update()
    {
        if (instance != this || !dirty || Time.realtimeSinceStartup < nextWrite) return;
        nextWrite = Time.realtimeSinceStartup + 20;
        Flush();
    }

    private void OnDestroy()
    {
        if (instance != this) return;
        Flush();
        instance = null;
    }
}
