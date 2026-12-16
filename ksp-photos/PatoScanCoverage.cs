using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using UnityEngine;

// Observe a completed SCANsat pass on the locally flown vessel. Reading the
// difference around the pass excludes inherited maps and other background vessels.
//
// The masks hold only what was observed during the current Luna connection: a
// new connection (a new game seed) starts them empty, so coverage mapped on
// another server never reaches this one. They are written, one file per body,
// to ScanCoverage/<campaign hash>/, the hash Identity.json carries. The
// collector uploads only files written while it runs, from the folder the
// fresh Identity.json names.
[KSPAddon(KSPAddon.Startup.Flight, false)]
public sealed class PatoScanCoverage : MonoBehaviour
{
    private const int Width = 360, Height = 180, Cells = Width * Height, LayerBytes = Cells / 8;
    // SCANsat's short[Width, Height] as raw bytes, and as words of four cells.
    private const int CoverageBytes = Cells * sizeof(short), Words = CoverageBytes / sizeof(long);
    private const float WriteSeconds = 20;
    private static readonly int[] Layers = { 1 << 3, 3, (1 << 2) | (1 << 6) };
    private static readonly Regex BodyPattern = new Regex(@"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}$");
    // Copies of the coverage around one pass, allocated once.
    private static readonly long[] Before = new long[Words], After = new long[Words];
    // Body -> mask observed during this connection, and the bodies not yet on disk.
    private static readonly Dictionary<string, byte[]> Masks = new Dictionary<string, byte[]>();
    private static readonly HashSet<string> Dirty = new HashSet<string>();
    private static PatoScanCoverage instance;
    private static FieldInfo coverage;
    private static Func<bool> spectating;
    private static bool patchInstalled, observerFailed;
    private static string session, directory, checkedBody;
    private float nextWrite, nextScope;

    [Serializable]
    private sealed class Snapshot
    {
        public string body;
        public string mask;
    }

    private void Start()
    {
        Game game = HighLogic.CurrentGame;
        if (!PatoCampaign.IsLuna || game == null || observerFailed) return;
        RefreshScope();
        instance = this;
        if (patchInstalled) return;
        string failure;
        try { failure = InstallObserver(); }
        catch (Exception error) { failure = error.GetType().Name + ": " + error.Message; }
        if (failure == null)
        {
            patchInstalled = true;
            Debug.Log("[PATO] SCANsat pass observer ready");
            return;
        }
        // Not retried on the next flight scene: the assemblies will not change before a restart.
        observerFailed = true;
        instance = null;
        Debug.Log("[PATO] SCANsat coverage off until KSP restarts: " + failure);
    }

    private static void RefreshScope()
    {
        Game game = HighLogic.CurrentGame;
        string scope = PatoCampaign.IsLuna ? PatoCampaign.Id(game) : null;
        string current = scope == null ? null : scope + "|" + game.Seed;
        if (current == session) return;

        Flush();
        Masks.Clear();
        Dirty.Clear();
        session = current;
        directory = scope == null ? null : Path.Combine(KSPUtil.ApplicationRootPath,
            "GameData/PatoFlightPhotos/PluginData/ScanCoverage/" + scope);
    }

    // Null when the observer is installed, else why it is not.
    private static string InstallObserver()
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
        if (controller == null) return "SCANsat is not installed";
        if (harmony == null) return "Harmony is not installed";
        if (luna == null) return "Luna Multiplayer client not found";
        PropertyInfo status = luna.GetProperty("IsSpectating", BindingFlags.Public | BindingFlags.Static);
        if (status == null || status.GetGetMethod() == null) return "Luna Multiplayer has no IsSpectating";
        spectating = (Func<bool>)Delegate.CreateDelegate(typeof(Func<bool>), status.GetGetMethod());
        MethodInfo pass = controller.GetMethod("doScanPass", members);
        if (pass == null) return "SCANsat has no doScanPass";
        ParameterInfo[] parameters = pass.GetParameters();
        if (parameters.Length != 6 || parameters[1].ParameterType != typeof(Vessel))
            return "SCANsat doScanPass has an unknown signature";
        coverage = parameters[2].ParameterType.GetField("coverage", members);
        if (coverage == null || coverage.FieldType != typeof(short[,])) return "SCANsat coverage has an unknown type";
        Type patchType = harmony.Assembly.GetType("HarmonyLib.HarmonyMethod");
        if (patchType == null) return "Harmony has no HarmonyMethod";
        const BindingFlags hooks = BindingFlags.Static | BindingFlags.NonPublic;
        var prefix = Activator.CreateInstance(patchType, typeof(PatoScanCoverage).GetMethod("BeforePass", hooks));
        var postfix = Activator.CreateInstance(patchType, typeof(PatoScanCoverage).GetMethod("AfterPass", hooks));
        var patch = harmony.GetMethod("Patch", new[] { typeof(MethodBase), patchType, patchType, patchType, patchType });
        if (patch == null) return "Harmony has no Patch method";
        patch.Invoke(Activator.CreateInstance(harmony, "pato.scans"), new object[] { pass, prefix, postfix, null, null });
        return null;
    }

    private static short[,] Coverage(object data)
    {
        var current = coverage.GetValue(data) as short[,];
        return current != null && current.GetLength(0) == Width && current.GetLength(1) == Height ? current : null;
    }

    private static void BeforePass(Vessel __1, object __2, out string __state)
    {
        __state = null;
        if (instance == null || directory == null || __1 == null || __2 == null || __1 != FlightGlobals.ActiveVessel || __1.mainBody == null) return;
        if (spectating()) return;
        string name = __1.mainBody.bodyName;
        if (!ReferenceEquals(name, checkedBody))
        {
            if (name == null || !BodyPattern.IsMatch(name)) return;
            checkedBody = name;
        }
        var current = Coverage(__2);
        if (current == null) return;
        Buffer.BlockCopy(current, 0, Before, 0, CoverageBytes);
        __state = name;
    }

    private static void AfterPass(object __2, string __state)
    {
        if (instance == null || __state == null) return;
        var current = Coverage(__2);
        if (current == null) return;
        Buffer.BlockCopy(current, 0, After, 0, CoverageBytes);
        Capture(__state);
    }

    // Add the layers this pass newly set to the body's mask. Words the pass
    // left alone (nearly all of them) cost one comparison.
    private static void Capture(string body)
    {
        byte[] mask = null;
        bool changed = false;
        for (int word = 0; word < Words; word++)
        {
            long before = Before[word], after = After[word];
            if (before == after) continue;
            if (mask == null && !Masks.TryGetValue(body, out mask))
                Masks[body] = mask = new byte[Layers.Length * LayerBytes];
            for (int part = 0; part < 4; part++)
            {
                int shift = part * 16;
                int now = (int)(after >> shift) & 0xFFFF, was = (int)(before >> shift) & 0xFFFF;
                if (now == was) continue;
                // short[x, y] is stored row by row: cell = x * Height + y.
                int cell = word * 4 + part, index = (cell % Height) * Width + cell / Height;
                int at = index >> 3;
                byte bit = (byte)(1 << (index & 7));
                for (int layer = 0; layer < Layers.Length; layer++, at += LayerBytes)
                {
                    if ((now & Layers[layer] & ~was) == 0 || (mask[at] & bit) != 0) continue;
                    mask[at] |= bit;
                    changed = true;
                }
            }
        }
        if (changed) Dirty.Add(body);
    }

    private static void Flush()
    {
        if (Dirty.Count == 0 || directory == null) return;
        try { Directory.CreateDirectory(directory); }
        catch (IOException) { return; }
        catch (UnauthorizedAccessException) { return; }
        foreach (string body in new List<string>(Dirty))
            if (Write(body)) Dirty.Remove(body);
    }

    private static bool Write(string body)
    {
        try
        {
            string file = Path.Combine(directory, body + ".json"), temporary = file + ".tmp";
            File.WriteAllText(temporary, JsonUtility.ToJson(new Snapshot { body = body, mask = Convert.ToBase64String(Masks[body]) }));
            if (File.Exists(file)) File.Replace(temporary, file, null);
            else File.Move(temporary, file);
            return true;
        }
        catch (IOException) { return false; }
        catch (UnauthorizedAccessException) { return false; }
    }

    private void Update()
    {
        if (instance != this) return;
        float now = Time.realtimeSinceStartup;
        if (now >= nextScope)
        {
            nextScope = now + 0.5f;
            RefreshScope();
        }
        if (Dirty.Count == 0 || now < nextWrite) return;
        nextWrite = now + WriteSeconds;
        Flush();
    }

    private void OnDestroy()
    {
        if (instance != this) return;
        Flush();
        instance = null;
    }
}
