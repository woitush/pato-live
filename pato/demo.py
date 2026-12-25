"""Deterministic fictional flights of two invented players. No real inputs.

fixture() is the plain cycle the regression tests replay: it carries only the
fields of the first collector. scene() is what the demo shows.
"""

from datetime import datetime, timezone
from math import acos, degrees, sin
from uuid import NAMESPACE_URL, uuid5
from .model import Sample
from .store import PLAYERS

# The demo's players are as fictional as their flights.
NAMES = {"p1": "Mewa", "p2": "Bocian"}


def fixture(player, tick, epoch):
    offset = 0 if player == "p1" else 21
    phase = (tick + offset) % 80
    if phase < 8:
        state, alt = "PRELAUNCH", 72
    elif phase < 25:
        state, alt = "FLYING", 72 + 500 * (phase - 7) ** 1.8
    elif phase < 54:
        state, alt = "ORBITING", 108000 + 7200 * sin((phase - 25) / 10)
    elif phase < 72:
        state, alt = "FLYING", 108000 * ((72 - phase) / 18) ** 1.5
    else:
        state, alt = ("LANDED", 80) if player == "p1" else ("SPLASHED", 0)
    return Sample(
        schema_version=1,
        session_id=uuid5(NAMESPACE_URL, f"fixture/{epoch}/{player}"),
        sequence=tick + 1,
        observed_at_utc=datetime.fromtimestamp(epoch + tick, timezone.utc),
        quality="flight",
        game_ut=918200 + tick + offset,
        warp=1,
        met_s=tick,
        vessel_name="Kaczor I" if player == "p1" else "Perkoz 02",
        vessel_id="demo-" + player,
        vessel_type="Ship",
        body="Kerbin",
        situation=state,
        alt_m=alt,
        speed_m_s=alt / 49,
        ap_m=118000 if state == "ORBITING" else alt + 400,
        pe_m=97000 if state == "ORBITING" else -12000,
        lat_deg=12 * sin(phase / 12),
        lon_deg=(phase * 3 + offset + 180) % 360 - 180,
        fuel_u=190 - phase,
        energy_u=345,
    )


# ---------------------------------------------------------------------------
# The Live scene: Mewa climbs to Kerbin orbit while Bocian lands on the Mun.
# One tick is one real second and three seconds of game time, so a whole
# ascent and a whole descent fit into a loop short enough to watch.
LOOP = 140
GAME_S = 3
# The demo server starts this far in, with one finished loop in the chronicle.
WARMUP = LOOP + 14


def ramp(x, x0, x1, y0, y1):
    if x <= x0:
        return y0
    if x >= x1:
        return y1
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def kaczor_alt(p):
    if p < 6:
        return 78.0
    if p <= 50:
        return 78 + 54922 * ((p - 6) / 44) ** 1.5
    if p <= 96:
        return 55000 + 28600 * (1 - (1 - (p - 50) / 46) ** 3)
    return 83600 - 9 * (p - 96)


def kaczor_side(p):
    """Horizontal speed over the ground."""
    if p <= 50:
        return 1450 * (max(0, p - 6) / 44) ** 1.6
    if p <= 66:
        return ramp(p, 50, 66, 1450, 1430)
    return ramp(p, 66, 92, 1430, 2095)


def kaczor(p):
    """Mewa: pad, ascent, coast to apoapsis, insertion burn, orbit."""
    alt = kaczor_alt(p)
    vs = (kaczor_alt(p + 0.5) - kaczor_alt(p - 0.5)) / GAME_S
    side = kaczor_side(p)
    burn = min(1, max(0, (p - 66) / 26))
    if p < 6:
        pe = -598400
    elif p <= 50:
        pe = -598400 + 178400 * ((p - 6) / 44) ** 2
    elif p <= 66:
        pe = -420000
    else:
        pe = -420000 + 498400 * burn**1.3
    if p < 6:
        state = "PRELAUNCH"
    elif pe > 70000:
        state = "ORBITING"
    else:
        state = "FLYING" if alt < 70000 else "SUB_ORBITAL"
    if p < 30:
        stage, capacity = 3, 3780
        fuel = ramp(p, 6, 30, 3780, 1015)
        mass = ramp(p, 6, 30, 118, 46)
    elif p < 58:
        stage, capacity = 2, 900
        fuel = ramp(p, 30, 50, 900, 240)
        mass = ramp(p, 30, 50, 31, 12.4)
    else:
        stage, capacity = 1, 180
        fuel = 180 - 126 * burn
        mass = 6.9 - 2.8 * burn
    return dict(
        vessel_name="Kaczor I",
        body="Kerbin",
        external_temp_k=ramp(alt, 100, 55000, 289, 220) if alt < 70000 else None,
        hot_part_temp_k=ramp(p, 6, 50, 290, 760),
        hot_part_ratio=ramp(p, 6, 50, .15, .41),
        mach=(vs * vs + side * side) ** .5 / 330 if alt < 70000 else None,
        g_load=1 if p < 6 else 2.8 if p < 50 else .1,
        dynamic_pressure_kpa=37 * max(0, 1 - abs(p - 24) / 18),
        situation=state,
        met_s=GAME_S * max(0, p - 6),
        alt_m=alt,
        agl_m=max(8.5, alt - 69.5) if p < 10 else alt,
        vspeed_m_s=vs,
        speed_m_s=(vs * vs + side * side) ** 0.5,
        orbit_speed_m_s=(vs * vs + (side + 175) ** 2) ** 0.5,
        ap_m=alt
        if p < 6
        else max(alt + 500, 84000 * (min(p - 6, 44) / 44) ** 1.4) + 300 * burn,
        pe_m=pe,
        time_to_ap_s=None
        if p < 6
        else GAME_S * (96 - p)
        if p < 96
        else 1890 - GAME_S * (p - 96),
        time_to_pe_s=None if p < 66 else 945 + GAME_S * (96 - p),
        throttle=1.0 if 3 <= p < 50 or 66 <= p <= 92 else 0.0,
        stage=stage,
        mass_t=mass,
        fuel_u=fuel,
        fuel_max_u=capacity,
        ox_u=fuel * 11 / 9,
        ox_max_u=capacity * 11 / 9,
        energy_u=310 - 0.05 * p,
        energy_max_u=400,
        lat_deg=-0.1 + 0.002 * p,
        lon_deg=-74.56 + sum(0.574 * kaczor_side(k) / 2095 for k in range(7, p + 1)),
    )


# Vertical speed of Bocian's lander, as (tick, m/s) corners of a straight-line profile.
PERKOZ_FALL = ((0, -4.7), (10, -4.7), (52, -83.0), (88, -6.0), (95, -2.1))


def perkoz_fall(p):
    for (p0, v0), (p1, v1) in zip(PERKOZ_FALL, PERKOZ_FALL[1:]):
        if p <= p1:
            return ramp(p, p0, p1, v0, v1)
    return 0.0


def perkoz_height(p):
    """Height above the Mun's surface: the fall profile added up over time."""
    height = 10555.0
    for (p0, v0), (p1, v1) in zip(PERKOZ_FALL, PERKOZ_FALL[1:]):
        end = min(p, p1)
        if end > p0:
            height += GAME_S * (v0 + ramp(end, p0, p1, v0, v1)) / 2 * (end - p0)
    return height


def perkoz_side(p):
    if p <= 17:
        return ramp(p, 10, 17, 536, 420)
    return ramp(p, 52, 84, 420, 3) if p <= 84 else ramp(p, 84, 95, 3, 0)


def perkoz(p):
    """Bocian: low Mun orbit, deorbit burn, fall, braking burn, touchdown."""
    landed = p >= 95
    height = 2.2 if landed else perkoz_height(p)
    vs = 0.0 if landed else perkoz_fall(p)
    side = perkoz_side(p)
    pe = ramp(p, 10, 17, 11200, -38000)
    if p > 52:
        pe = ramp(p, 52, 88, -38000, -196000)
    alt = height + 1840
    if p < 50:
        stage, capacity = 2, 540
        fuel = ramp(p, 10, 17, 232, 202)
        mass = ramp(p, 10, 17, 9.8, 9.5)
    else:
        stage, capacity = 1, 180
        fuel = ramp(p, 52, 88, 180, 61) if p <= 88 else ramp(p, 88, 95, 61, 52)
        mass = ramp(p, 52, 88, 6.1, 4.4)
    return dict(
        vessel_name="Perkoz 02",
        body="Mun",
        situation="LANDED" if landed else "ORBITING" if pe > 0 else "SUB_ORBITAL",
        met_s=18720 + GAME_S * p,
        alt_m=alt,
        agl_m=height,
        vspeed_m_s=vs,
        speed_m_s=(vs * vs + side * side) ** 0.5,
        orbit_speed_m_s=(vs * vs + (side + 9) ** 2) ** 0.5,
        ap_m=max(alt, ramp(p, 10, 17, 14900, 12300)),
        pe_m=pe,
        time_to_ap_s=1640 - GAME_S * p if pe > 0 else None,
        time_to_pe_s=620 - GAME_S * p if pe > 0 else None,
        throttle=1.0
        if 10 <= p < 17
        else 0.85
        if 52 <= p < 88
        else 0.34
        if 88 <= p < 95
        else 0.0,
        stage=stage,
        mass_t=mass,
        fuel_u=fuel,
        fuel_max_u=capacity,
        ox_u=fuel * 11 / 9,
        ox_max_u=capacity * 11 / 9,
        energy_u=142 - 0.01 * p,
        energy_max_u=150,
        lat_deg=4.1 - 0.004 * p,
        lon_deg=38.2 + sum(0.435 * perkoz_side(k) / 536 for k in range(1, p + 1)),
    )


RADIUS = {"Kerbin": 600000, "Mun": 200000}


def elements(v):
    """Orbit elements that agree with the scene's own apoapsis, periapsis and height.

    The demo flies in the equator's plane. The periapsis is placed so that the
    vessel sits at its own longitude, so the orbit view and the surface map agree.
    """
    if v["situation"] in ("PRELAUNCH", "LANDED", "SPLASHED"):
        return {}
    radius = RADIUS[v["body"]]
    ra, rp = radius + v["ap_m"], radius + v["pe_m"]
    if rp <= 0 or ra < rp:
        return {}
    a, e = (ra + rp) / 2, (ra - rp) / (ra + rp)
    r = min(max(radius + v["alt_m"], rp), ra)
    nu = 0.0 if e < 1e-9 else degrees(acos(max(-1, min(1, (a * (1 - e * e) / r - 1) / e))))
    if v.get("vspeed_m_s", 0) < 0:
        nu = 360 - nu
    return dict(orbit_body=v["body"], sma_m=a, ecc=e, inc_deg=0.0, lan_deg=0.0,
                argpe_deg=(v["lon_deg"] - nu) % 360, true_anomaly_deg=nu)


def scene(player, tick, epoch):
    values = (kaczor if player == "p1" else perkoz)(tick % LOOP)
    values["lon_deg"] = (values["lon_deg"] + 180) % 360 - 180
    values.update(elements(values))
    return Sample(
        schema_version=1,
        session_id=uuid5(NAMESPACE_URL, f"scene/{epoch}/{player}"),
        sequence=tick + 1,
        observed_at_utc=datetime.fromtimestamp(epoch + tick, timezone.utc),
        quality="flight",
        game_ut=918200 + GAME_S * tick + (0 if player == "p1" else 21),
        warp=1,
        vessel_id="demo-" + player,
        vessel_type="Ship",
        craft={"family": "Perkoz", "version": "02", "parent": "01",
               "plan": "Próba lądowania na Munie / Mun landing trial"} if player == "p2" else None,
        **values,
    )


def prologue(store, epoch):
    """Bocian's previous flight ends in the ocean just before the scene opens."""
    for i in range(13):
        wet = i > 9
        alt = 0 if wet else 4 + 19.5 * (9 - i)
        store.ingest(
            "p2",
            Sample(
                schema_version=1,
                session_id=uuid5(NAMESPACE_URL, f"scene/{epoch}/p2/before"),
                sequence=i + 1,
                observed_at_utc=datetime.fromtimestamp(epoch - 14 + i, timezone.utc),
                quality="flight",
                game_ut=918221 - GAME_S * (14 - i),
                warp=1,
                met_s=2310 + GAME_S * i,
                vessel_name="Cyranka 3",
                vessel_id="demo-p2-before",
                vessel_type="Ship",
                game_mode="CAREER",
                campaign_id="0000000000000001",
                craft={"family": "Perkoz", "version": "01",
                       "plan": "Próba wodowania / Splashdown trial"},
                body="Kerbin",
                situation="SPLASHED" if wet else "FLYING",
                alt_m=alt,
                agl_m=alt,
                speed_m_s=0 if wet else 6.6,
                vspeed_m_s=0 if wet else -6.5,
                ap_m=alt,
                pe_m=-598000,
                lat_deg=-1.4,
                lon_deg=-52.6 + 0.01 * i,
                stage=0,
                throttle=0,
                mass_t=1.9,
                energy_u=48,
                energy_max_u=50,
            ),
            epoch - 14 + i,
        )


def frame(store, tick, epoch):
    if tick == 0:
        prologue(store, epoch)
    for player in PLAYERS:
        reading = scene(player, tick, epoch).model_copy(
            update={"game_mode": "CAREER", "campaign_id": "0000000000000001"},
        )
        store.ingest(player, reading, epoch + tick)
