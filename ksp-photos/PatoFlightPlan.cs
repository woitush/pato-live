using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.Flight, false)]
public sealed class PatoFlightPlan : MonoBehaviour
{
    [Serializable]
    private sealed class Craft
    {
        public string id;
        public string name;
        public string body;
        public string situation;
        public double altitude_m;
        public bool active;
    }

    [Serializable]
    private sealed class Change
    {
        public string kind;
        public string first;
        public string second;
        public string id;
        public double ut;
    }

    [Serializable]
    private sealed class Snapshot
    {
        public int version = 1;
        public string observed_utc;
        public double ut;
        public Craft active;
        public Craft lander;
        public Craft orbiter;
        public Change[] events;
        public FlightDynamics.Approach approach;
        public FlightDynamics.PairTracks pair_tracks;
        public FlightDynamics.Route route;
        public FlightDynamics.Braking braking;
        public FlightDynamics.Maneuver maneuver;
        public PatoOrbitalContracts.Target[] contracts;
    }

    private sealed class Coupling
    {
        public Part first;
        public Part second;
        public Guid a;
        public Guid b;
        public string firstName;
        public string secondName;
    }

    private Guid lander;
    private Guid orbiter;
    private Guid journey;
    private bool visitedMun;
    private readonly List<FlightDynamics.Point> history = new List<FlightDynamics.Point>(61);
    private double historyUt;
    private readonly List<Change> events = new List<Change>(8);
    private Coupling coupling;
    private double lastUt;
    private string path;
    private float next;
    private bool warned;
    private bool warnedAssist;
    // The vessel last flown. A kerbal outside it is still part of its flight.
    private Guid crew;
    // What must outlive this scene. A quickload, a visit to the space centre or
    // a switch to a distant vessel starts a new instance of this add-on.
    private Guid keptLander;
    private Guid keptOrbiter;
    private double pairedUt;
    private double dockedUt;
    private double visitedUt;
    private string statePath;
    private string savedState;
    private bool restored;

    private void Start()
    {
        path = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/FlightPlan.json");
        statePath = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/FlightPlanState.txt");
        GameEvents.onVesselsUndocking.Add(Undocked);
        GameEvents.onPartDeCoupleNewVesselComplete.Add(Decoupled);
        GameEvents.onPartCouple.Add(CouplingStarted);
        GameEvents.onPartCoupleComplete.Add(CouplingCompleted);
    }

    private void OnDestroy()
    {
        GameEvents.onVesselsUndocking.Remove(Undocked);
        GameEvents.onPartDeCoupleNewVesselComplete.Remove(Decoupled);
        GameEvents.onPartCouple.Remove(CouplingStarted);
        GameEvents.onPartCoupleComplete.Remove(CouplingCompleted);
        try { File.Delete(path); }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    private static bool MissionCraft(Vessel vessel)
    {
        return vessel != null && !vessel.isEVA && vessel.vesselType != VesselType.Debris
            && vessel.vesselType != VesselType.Flag && vessel.vesselType != VesselType.SpaceObject;
    }

    private static bool ActivePair(Vessel a, Vessel b)
    {
        Vessel active = FlightGlobals.ActiveVessel;
        return MissionCraft(a) && MissionCraft(b) && a.id != b.id && active != null
            && (a.id == active.id || b.id == active.id);
    }

    private void Record(string kind, string a, string b)
    {
        if (events.Count == 8) events.RemoveAt(0);
        events.Add(new Change {
            kind = kind, first = a, second = b, id = Guid.NewGuid().ToString("N"),
            ut = Planetarium.GetUniversalTime(),
        });
        next = 0;
    }

    private void Undocked(Vessel a, Vessel b)
    {
        if (!ActivePair(a, b)) return;
        // KSP supplies the original vessel, then the newly detached vessel.
        // Use the detached vessel as the initial lander and update the
        // assignment once one craft descends and the other stays in orbit.
        lander = b.id;
        orbiter = a.id;
        Record("undock", a.vesselName, b.vesselName);
    }

    private void Decoupled(Vessel a, Vessel b)
    {
        if (!ActivePair(a, b)) return;
        if (a.FindPartModulesImplementing<ModuleCommand>().Count == 0
            || b.FindPartModulesImplementing<ModuleCommand>().Count == 0)
            return;
        if (a.id == lander || b.id == lander)
        {
            Vessel active = FlightGlobals.ActiveVessel;
            if (active.id != orbiter) lander = active.id;
        }
        else if (orbiter == Guid.Empty || a.id != orbiter && b.id != orbiter)
        {
            Vessel active = FlightGlobals.ActiveVessel;
            lander = active.id;
            orbiter = a.id == active.id ? b.id : a.id;
        }
        Record("separate", a.vesselName, b.vesselName);
    }

    private void CouplingStarted(GameEvents.FromToAction<Part, Part> action)
    {
        if (action.from == null || action.to == null) return;
        Vessel a = action.from.vessel, b = action.to.vessel;
        if (a == null || b == null || a.id == b.id) return;
        bool knownPair = (a.id == lander && b.id == orbiter) || (a.id == orbiter && b.id == lander);
        if (!knownPair && !ActivePair(a, b)) return;
        coupling = new Coupling {
            first = action.from, second = action.to, a = a.id, b = b.id,
            firstName = a.vesselName, secondName = b.vesselName,
        };
        next = 0;
    }

    private void CouplingCompleted(GameEvents.FromToAction<Part, Part> action)
    {
        if (coupling == null || coupling.first != action.from || coupling.second != action.to) return;
        ConfirmCoupling(coupling);
        coupling = null;
    }

    private void ResolveCoupling()
    {
        if (coupling == null) return;
        Coupling pending = coupling;
        coupling = null;
        if (pending.first == null || pending.second == null) return;
        Vessel merged = pending.first.vessel;
        if (merged == null || pending.second.vessel != merged) return;
        ConfirmCoupling(pending);
    }

    private void ConfirmCoupling(Coupling pending)
    {
        if (lander == pending.a || lander == pending.b || orbiter == pending.a || orbiter == pending.b)
        {
            lander = Guid.Empty;
            orbiter = Guid.Empty;
        }
        Record("dock", pending.firstName, pending.secondName);
    }

    private static Vessel Find(Guid id)
    {
        if (id == Guid.Empty) return null;
        foreach (Vessel vessel in FlightGlobals.Vessels)
            if (vessel != null && vessel.id == id) return vessel;
        return null;
    }

    private void Restore(double ut)
    {
        restored = true;
        try
        {
            if (!File.Exists(statePath)) return;
            string[] row = File.ReadAllText(statePath).Trim().Split('|');
            if (row.Length != 7 || row[0] != "1") return;
            CultureInfo culture = CultureInfo.InvariantCulture;
            Guid first = new Guid(row[1]), second = new Guid(row[2]), trip = new Guid(row[3]);
            double paired = double.Parse(row[4], culture), docked = double.Parse(row[5], culture),
                visited = double.Parse(row[6], culture);
            // The pair holds for the game time between its separation and its
            // docking, and only while both vessels exist: a revert to before
            // the separation has neither the time nor the second vessel.
            if (lander == Guid.Empty && orbiter == Guid.Empty && first != Guid.Empty && second != Guid.Empty
                && first != second && paired <= ut + 1 && (docked <= 0 || ut < docked)
                && MissionCraft(Find(first)) && MissionCraft(Find(second)))
            {
                lander = keptLander = first;
                orbiter = keptOrbiter = second;
                pairedUt = paired;
                dockedUt = 0;
            }
            if (journey == Guid.Empty && visited > 0 && visited <= ut + 1 && Find(trip) != null)
            {
                journey = trip;
                visitedMun = true;
                visitedUt = visited;
            }
        }
        catch (Exception error)
        {
            Debug.LogWarning("[PATO Flight Plan] state not restored: " + error.GetType().Name);
        }
    }

    private void Save(double ut)
    {
        if (lander != Guid.Empty && orbiter != Guid.Empty)
        {
            bool same = dockedUt <= 0 && ((lander == keptLander && orbiter == keptOrbiter)
                || (lander == keptOrbiter && orbiter == keptLander));
            if (!same) pairedUt = ut;
            keptLander = lander;
            keptOrbiter = orbiter;
            dockedUt = 0;
        }
        else if (keptLander != Guid.Empty && dockedUt <= 0) dockedUt = ut;
        CultureInfo culture = CultureInfo.InvariantCulture;
        string state = string.Join("|", new string[] {
            "1", keptLander.ToString("N"), keptOrbiter.ToString("N"), journey.ToString("N"),
            pairedUt.ToString("R", culture), dockedUt.ToString("R", culture),
            (visitedMun ? visitedUt : 0).ToString("R", culture),
        });
        if (state == savedState) return;
        File.WriteAllText(statePath, state);
        savedState = state;
    }

    private static Craft Read(Vessel vessel, Vessel active, bool crewOutside = false)
    {
        if (vessel == null || vessel.mainBody == null) return null;
        if (!MissionCraft(vessel) && !(crewOutside && vessel.isEVA)) return null;
        return new Craft {
            id = vessel.id.ToString("N"), name = vessel.vesselName, body = vessel.mainBody.bodyName,
            situation = vessel.situation.ToString(), altitude_m = vessel.altitude, active = vessel == active,
        };
    }

    private static bool OnSurface(Vessel vessel)
    {
        return vessel != null && (vessel.LandedOrSplashed || vessel.situation == Vessel.Situations.FLYING
            || vessel.situation == Vessel.Situations.SUB_ORBITAL);
    }

    private FlightDynamics.Route ReadRoute(Vessel active, double ut)
    {
        if (journey != active.id)
        {
            journey = active.id;
            visitedMun = false;
            visitedUt = 0;
            history.Clear();
        }
        bool flying = active.situation == Vessel.Situations.ORBITING || active.situation == Vessel.Situations.ESCAPING
            || active.situation == Vessel.Situations.SUB_ORBITAL;
        if (!flying) return null;
        if (!visitedMun && active.mainBody.bodyName == "Mun")
        {
            visitedMun = true;
            visitedUt = ut;
        }
        FlightDynamics.Route route = FlightDynamics.Predict(active.orbit, ut, visitedMun);
        if (route == null) return null;
        if (history.Count == 0 || ut - historyUt >= 60)
        {
            var point = FlightDynamics.KerbinPosition(active.orbit, ut);
            if (point != null)
            {
                if (history.Count == 61)
                {
                    // Decimate old points together, keeping the departure visible.
                    for (int i = history.Count - 2; i > 0; i -= 2) history.RemoveAt(i);
                }
                history.Add(point);
                historyUt = ut;
            }
        }
        route.history = history.ToArray();
        return route;
    }

    private T Assist<T>(Func<T> calculate) where T : class
    {
        try { return calculate(); }
        catch (Exception error)
        {
            if (!warnedAssist) Debug.LogWarning("[PATO Flight Assist] " + error.GetType().Name);
            warnedAssist = true;
            return null;
        }
    }

    private void Update()
    {
        if (Time.realtimeSinceStartup < next || !FlightGlobals.ready) return;
        Vessel active = FlightGlobals.ActiveVessel;
        if (active == null || active.mainBody == null) return;
        // A kerbal on EVA keeps the pair and its forecast on the page. The
        // route belongs to the vessel, so it waits until the kerbal is back.
        bool walking = active.isEVA;
        if (!walking && !MissionCraft(active)) return;
        double ut = Planetarium.GetUniversalTime();
        if (ut < lastUt - 1)
        {
            events.Clear();
            lander = Guid.Empty;
            orbiter = Guid.Empty;
            journey = Guid.Empty;
            visitedMun = false;
            visitedUt = 0;
            history.Clear();
            coupling = null;
            restored = false;
        }
        lastUt = ut;
        if (!restored) Restore(ut);
        ResolveCoupling();
        next = Time.realtimeSinceStartup + 4f;
        try
        {
            if (!walking) crew = active.id;
            Vessel first = Find(lander), second = Find(orbiter);
            if (first != null && second != null && first.situation == Vessel.Situations.ORBITING && OnSurface(second))
            {
                Vessel swap = first;
                first = second;
                second = swap;
                lander = first.id;
                orbiter = second.id;
            }
            bool relevant = crew != Guid.Empty && (crew == lander || crew == orbiter);
            var snapshot = new Snapshot {
                observed_utc = DateTime.UtcNow.ToString("o"),
                ut = ut, active = Read(active, active, true), events = events.ToArray(),
                lander = relevant ? Read(first, active) : null,
                orbiter = relevant ? Read(second, active) : null,
                route = walking ? null : ReadRoute(active, ut),
                approach = relevant && first != null && second != null
                    && first.situation == Vessel.Situations.ORBITING && second.situation == Vessel.Situations.ORBITING
                    ? FlightDynamics.Rendezvous(first.orbit, second.orbit, ut) : null,
            };
            if (!walking)
            {
                snapshot.contracts = Assist(PatoOrbitalContracts.Read);
                snapshot.braking = Assist(() => FlightDynamics.BrakingSnapshot(active));
                Vessel companion = relevant ? (active.id == lander ? second : first) : null;
                snapshot.maneuver = Assist(() => FlightDynamics.ManeuverSnapshot(active, companion, ut, visitedMun));
            }
            if (relevant && first != null && second != null && snapshot.approach == null)
                snapshot.pair_tracks = FlightDynamics.CompanionTracks(first, second, ut);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string temporary = path + ".tmp";
            string payload = FlightPlanJson.Encode(snapshot);
            if (snapshot.contracts != null && Encoding.UTF8.GetByteCount(payload) > 65536)
            {
                snapshot.contracts = null;
                payload = FlightPlanJson.Encode(snapshot);
            }
            File.WriteAllText(temporary, payload);
            if (File.Exists(path)) File.Replace(temporary, path, null);
            else File.Move(temporary, path);
            Save(ut);
        }
        catch (Exception error)
        {
            if (!warned) Debug.LogWarning("[PATO Flight Plan] " + error.GetType().Name);
            warned = true;
        }
    }
}
