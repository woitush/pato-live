using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

// One identity for the flight snapshot and its scan folder. Luna's local
// save seed changes across reconnects; the endpoint and game mode do not.
internal static class PatoCampaign
{
    private const string LunaFolder = "LunaMultiplayer";
    private static PropertyInfo lunaClient, lunaConnection, lunaStatus, lunaEndpoint;
    private static bool resolved;
    public static bool IsLuna { get { return HighLogic.SaveFolder == LunaFolder; } }

    private static void ResolveLuna()
    {
        resolved = true;
        // Discover the optional Luna client without making it a dependency for solo KSP.
        foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            var network = assembly.GetType("LmpClient.Network.NetworkMain");
            if (network == null) continue;
            lunaClient = network.GetProperty("ClientConnection", BindingFlags.Public | BindingFlags.Static);
            lunaConnection = lunaClient == null ? null : lunaClient.PropertyType.GetProperty("ServerConnection");
            if (lunaConnection != null)
            {
                lunaStatus = lunaConnection.PropertyType.GetProperty("Status");
                lunaEndpoint = lunaConnection.PropertyType.GetProperty("RemoteEndPoint");
            }
            break;
        }
    }

    public static string Id(Game game)
    {
        if (game == null) return null;
        if (!IsLuna)
            return Fingerprint(HighLogic.SaveFolder + "|" + game.Seed);
        if (!resolved) ResolveLuna();
        if (lunaEndpoint == null || lunaStatus == null) return null;
        try
        {
            var client = lunaClient.GetValue(null, null);
            var connection = client == null ? null : lunaConnection.GetValue(client, null);
            if (connection == null || !Equals(lunaStatus.GetValue(connection, null).ToString(), "Connected"))
                return null;
            var endpoint = lunaEndpoint.GetValue(connection, null) as IPEndPoint;
            if (endpoint == null || endpoint.Port == 0) return null;
            var address = endpoint.Address;
            if (address.IsIPv4MappedToIPv6) address = address.MapToIPv4();
            // The address bytes exclude the locally assigned IPv6 interface scope.
            return Fingerprint("LunaMultiplayer|" + game.Mode + "|" +
                Convert.ToBase64String(address.GetAddressBytes()) + "|" + endpoint.Port);
        }
        catch (TargetInvocationException) { return null; }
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
}

// The editor hands KSP the exact construct it is launching, including drafts.
// Bind that description only to the matching vessel on the pad.
[KSPAddon(KSPAddon.Startup.Instantly, true)]
public sealed class PatoCraftDescription : MonoBehaviour
{
    private static readonly Dictionary<Guid, string> descriptions = new Dictionary<Guid, string>();
    private static string pendingName, pendingDescription;
    private static float expires;

    private void Awake()
    {
        DontDestroyOnLoad(gameObject);
        GameEvents.OnVesselRollout.Add(OnRollout);
    }

    private void OnDestroy()
    {
        GameEvents.OnVesselRollout.Remove(OnRollout);
    }

    private static void OnRollout(ShipConstruct ship)
    {
        pendingName = ship.shipName;
        pendingDescription = ship.shipDescription;
        if (pendingDescription != null && pendingDescription.Length > 4000)
            pendingDescription = pendingDescription.Substring(0, 4000);
        expires = Time.realtimeSinceStartup + 120f;
    }

    internal static string ForVessel(Vessel vessel)
    {
        if (pendingName != null && Time.realtimeSinceStartup > expires)
            pendingName = pendingDescription = null;
        if (pendingName != null && pendingName == vessel.vesselName &&
            vessel.situation == Vessel.Situations.PRELAUNCH)
        {
            if (string.IsNullOrWhiteSpace(pendingDescription))
                descriptions.Remove(vessel.id);
            else
                descriptions[vessel.id] = pendingDescription;
            pendingName = pendingDescription = null;
        }
        string description;
        return descriptions.TryGetValue(vessel.id, out description) ? description : null;
    }
}

// Who is flying what, in which game: the facts Telemachus does not give.
// In flight it writes the active vessel's id and the campaign hash to
// PluginData/Identity.json whenever they change, and at least once a second
// so the collector (which accepts a snapshot up to three seconds old) keeps
// seeing it as fresh. The collector attaches them to a reading only when
// name and body match that reading.
[KSPAddon(KSPAddon.Startup.Flight, false)]
public sealed class PatoIdentity : MonoBehaviour
{
    private const float CheckSeconds = 0.5f, HeartbeatSeconds = 1f;

    [Serializable]
    private sealed class Snapshot
    {
        public string observed_utc;
        public string vessel_id;
        public string vessel_name;
        public string body;
        public string campaign_id;
        public string game_mode;
        public string craft_description;
    }

    private string path;
    private float next, heartbeat;
    // What the file last said, apart from its time.
    private string written;

    private void Start()
    {
        path = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/Identity.json");
    }

    private void Update()
    {
        float now = Time.realtimeSinceStartup;
        if (now < next) return;
        next = now + CheckSeconds;
        Vessel vessel = FlightGlobals.ActiveVessel;
        Game game = HighLogic.CurrentGame;
        if (vessel == null || vessel.mainBody == null || game == null) return;
        var snapshot = new Snapshot
        {
            vessel_id = vessel.id.ToString(),
            vessel_name = vessel.vesselName,
            body = vessel.mainBody.bodyName,
            campaign_id = PatoCampaign.Id(game),
            game_mode = game.Mode.ToString(),
            craft_description = PatoCraftDescription.ForVessel(vessel),
        };
        string content = snapshot.vessel_id + "\n" + snapshot.vessel_name + "\n" + snapshot.body + "\n" +
                         snapshot.campaign_id + "\n" + snapshot.game_mode + "\n" + snapshot.craft_description;
        if (content == written && now < heartbeat) return;
        snapshot.observed_utc = DateTime.UtcNow.ToString("o");
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string temporary = path + ".tmp";
            File.WriteAllText(temporary, JsonUtility.ToJson(snapshot));
            if (File.Exists(path)) File.Replace(temporary, path, null);
            else File.Move(temporary, path);
            written = content;
            heartbeat = now + HeartbeatSeconds;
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
