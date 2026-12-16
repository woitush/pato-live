using System;
using System.IO;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

// Who is flying what, in which game: the facts Telemachus does not give.
// Every half second in flight it writes the active vessel's id and a
// fingerprint of the save to PluginData/Identity.json. The collector
// attaches them to a reading only when name and body match that reading.
// The save's name never leaves the PC: only a hash of it. Under Luna
// Multiplayer every pilot gets a fresh local game with a random seed on each
// connection, so the agency's Luna server counts as one campaign for all.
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
    private PropertyInfo lunaClient, lunaConnection, lunaStatus, lunaEndpoint;

    private void Start()
    {
        path = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/Identity.json");
        if (HighLogic.SaveFolder != "LunaMultiplayer") return;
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

    private string Campaign(Game game)
    {
        if (HighLogic.SaveFolder != "LunaMultiplayer")
            return Fingerprint(HighLogic.SaveFolder + "|" + game.Seed);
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
            campaign_id = Campaign(game),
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
