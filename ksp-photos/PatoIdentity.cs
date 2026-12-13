using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

// Who is flying what, in which game: the facts Telemachus does not give.
// Every half second in flight it writes the active vessel's id and a
// fingerprint of the save to PluginData/Identity.json. The collector
// attaches them to a reading only when name and body match that reading.
// The save's name never leaves the PC: only a hash of it.
[KSPAddon(KSPAddon.Startup.Flight, false)]
public sealed class PatoIdentity : MonoBehaviour
{
    [Serializable]
    private sealed class Snapshot
    {
        public string observed_utc;
        public string vessel_id;
        public string vessel_name;
        public string body;
        public string campaign_id;
        public string game_mode;
    }

    private string path;
    private float next;
    private string campaign;

    private void Start()
    {
        path = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/Identity.json");
        Game game = HighLogic.CurrentGame;
        if (game != null)
            campaign = Fingerprint(HighLogic.SaveFolder + "|" + game.Seed);
    }

    private static string Fingerprint(string text)
    {
        using (SHA256 sha = SHA256.Create())
        {
            byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(text ?? ""));
            var hex = new StringBuilder();
            for (int i = 0; i < 8; i++) hex.Append(hash[i].ToString("x2"));
            return hex.ToString();
        }
    }

    private void Update()
    {
        if (Time.realtimeSinceStartup < next) return;
        next = Time.realtimeSinceStartup + 0.5f;
        Vessel vessel = FlightGlobals.ActiveVessel;
        Game game = HighLogic.CurrentGame;
        if (vessel == null || vessel.mainBody == null || game == null) return;
        var snapshot = new Snapshot
        {
            observed_utc = DateTime.UtcNow.ToString("o"),
            vessel_id = vessel.id.ToString(),
            vessel_name = vessel.vesselName,
            body = vessel.mainBody.bodyName,
            campaign_id = campaign,
            game_mode = game.Mode.ToString(),
        };
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string temporary = path + ".tmp";
            File.WriteAllText(temporary, JsonUtility.ToJson(snapshot));
            if (File.Exists(path)) File.Replace(temporary, path, null);
            else File.Move(temporary, path);
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    private void OnDestroy()
    {
        try { if (path != null) File.Delete(path); }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }
}
