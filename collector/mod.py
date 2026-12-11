"""Fixed read-only projection of Telemachus Reborn v1.12.0. Python stdlib."""

import json
import math
import subprocess
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


http = build_opener(ProxyHandler({}), NoRedirect())
FIELDS = {
    "game_ut": "t.universalTime",
    "warp": "t.currentRate",
    "met_s": "v.missionTime",
    "vessel_name": "v.name",
    "body": "v.body",
    "situation": "v.situation",
    "alt_m": "v.altitude",
    "speed_m_s": "v.srfSpeed",
    "ap_m": "o.ApA",
    "pe_m": "o.PeA",
    "lat_deg": "v.lat",
    "lon_deg": "v.long",
    "antenna": "p.paused",
    "vessel_type": "v.vesselType",
    "vspeed_m_s": "v.verticalSpeed",
    "orbit_speed_m_s": "v.orbitalVelocity",
    "height_m": "v.heightFromTerrain",
    "terrain_m": "v.terrainHeight",
    "time_to_ap_s": "o.timeToAp",
    "time_to_pe_s": "o.timeToPe",
    "stage": "v.currentStage",
    "throttle": "f.throttle",
    "mass_t": "v.mass",
    # The orbit, read in the same request: the map draws it, nothing else polls for it.
    "orbit_body": "o.referenceBody",
    "sma_m": "o.sma",
    "ecc": "o.eccentricity",
    "inc_deg": "o.inclination",
    "lan_deg": "o.lan",
    "argpe_deg": "o.argumentOfPeriapsis",
    "true_anomaly_deg": "o.trueAnomaly",
    "soi_change_s": "o.timeToTransition1",
}
ENVIRONMENT = {
    "external_temp_k": "v.externalTemperature",
    "hot_part_temp_k": "therm.hottestPartTempKelvin",
    "hot_part_ratio": "therm.hottestPartTempRatio",
    "g_load": "v.geeForce",
    "mach": "v.mach",
    "dynamic_pressure_kpa": "v.dynamicPressurekPa",
}
FIELDS.update(ENVIRONMENT)
RESOURCES = {
    "fuel_u": "r.resource[LiquidFuel]",
    "fuel_max_u": "r.resourceMax[LiquidFuel]",
    "ox_u": "r.resource[Oxidizer]",
    "ox_max_u": "r.resourceMax[Oxidizer]",
    "energy_u": "r.resource[ElectricCharge]",
    "energy_max_u": "r.resourceMax[ElectricCharge]",
}
PROBE = {"version": "a.version", **FIELDS, **RESOURCES, "target_name": "tar.name"}
TEXT = ("vessel_name", "body", "situation", "vessel_type", "orbit_body")
# Read from the game, but sent only as the height above ground worked out below.
LOCAL = ("antenna", "height_m", "terrain_m")
NEVER_NEGATIVE = ("game_ut", "warp", "met_s", "speed_m_s", "orbit_speed_m_s", "mass_t", "ecc", "soi_change_s")
# Angles the server accepts; a reading outside is dropped, not clamped.
ANGLES = {"inc_deg": (0, 180), "lan_deg": (-360, 360), "argpe_deg": (-360, 360), "true_anomaly_deg": (-360, 360)}


def mod_address(address):
    u = urlsplit(address)
    if (
        u.scheme != "http"
        or u.hostname != "127.0.0.1"
        or u.username
        or u.password
        or u.path not in ("", "/")
        or u.query
        or u.fragment
        or not u.port
    ):
        raise ValueError("Adres moda musi mieć postać http://127.0.0.1:PORT")
    return address.rstrip("/")


def listener_check(address):
    port = urlsplit(mod_address(address)).port
    script = """
    $ErrorActionPreference='Stop'
    $listeners = @(Get-NetTCPConnection -LocalPort PORTNUM -State Listen)
    foreach ($row in $listeners) {
      if ($row.LocalAddress -notin @('127.0.0.1','::1')) {exit 2}
      if ((Get-Process -Id $row.OwningProcess).ProcessName -ne 'KSP_x64') {exit 3}
    }
    if ($listeners.Count -eq 0) {exit 4}
    """.replace("PORTNUM", str(port))
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        check=True,
        timeout=12,
        capture_output=True,
        # No console window flashing over the game when a windowed app calls this.
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def batch(address, fields):
    query = urlencode(fields)
    url = mod_address(address) + "/telemachus/datalink?" + query
    with http.open(url, timeout=1.5) as response:
        raw = response.read(32769)
    if len(raw) > 32768:
        raise ValueError("Za duża odpowiedź moda")
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError("Brak obiektu JSON")
    return {name: obj.get(name, obj.get(key)) for name, key in fields.items()}


def number(value):
    return (
        value
        if type(value) in (float, int) and math.isfinite(value) and abs(value) <= 1e15
        else None
    )


def sample_fields(raw):
    if type(raw.get("antenna")) not in (int, float) or raw["antenna"] != 0:
        return {"quality": "idle"}
    out = {"quality": "flight"}
    for key in FIELDS | RESOURCES:
        value = raw.get(key)
        if key in LOCAL:
            continue
        if key in TEXT:
            if isinstance(value, str) and 0 < len(value) <= 120:
                out[key] = value
            continue
        value = number(value)
        if value is None:
            continue
        # The mod answers -1 for a resource the vessel does not carry.
        if value < 0 and (key in RESOURCES or key in ENVIRONMENT or key in NEVER_NEGATIVE):
            continue
        if key == "stage":
            if value != int(value) or value > 1000:
                continue
            value = int(value)
        if key == "throttle" and not 0 <= value <= 1:
            continue
        if key == "lat_deg" and not -90 <= value <= 90:
            continue
        if key in ANGLES and not ANGLES[key][0] <= value <= ANGLES[key][1]:
            continue
        if key == "ecc" and value > 1e6:
            continue
        # No transition ahead reads as zero: there is no SOI change to announce.
        if key == "soi_change_s" and value == 0:
            continue
        out[key] = value
    if "lon_deg" in out:
        out["lon_deg"] = (out["lon_deg"] + 180) % 360 - 180
    height, terrain = number(raw.get("height_m")), number(raw.get("terrain_m"))
    if "alt_m" in out:
        if terrain is not None and terrain < 0:
            # Over water the ground is the sea, not the seabed.
            out["agl_m"] = max(0, out["alt_m"])
        elif height is not None and height >= 0:
            out["agl_m"] = height
        elif terrain is not None:
            out["agl_m"] = max(0, out["alt_m"] - terrain)
    return out
