using System;
using System.Collections.Generic;
using System.IO;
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

    private void Start()
    {
        path = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/PatoFlightPhotos/PluginData/FlightPlan.json");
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

    private static Craft Read(Vessel vessel, Vessel active)
    {
        if (!MissionCraft(vessel) || vessel.mainBody == null) return null;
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
            history.Clear();
        }
        bool flying = active.situation == Vessel.Situations.ORBITING || active.situation == Vessel.Situations.ESCAPING
            || active.situation == Vessel.Situations.SUB_ORBITAL;
        if (!flying) return null;
        visitedMun |= active.mainBody.bodyName == "Mun";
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

    private void Update()
    {
        if (Time.realtimeSinceStartup < next || !FlightGlobals.ready) return;
        Vessel active = FlightGlobals.ActiveVessel;
        if (!MissionCraft(active) || active.mainBody == null) return;
        double ut = Planetarium.GetUniversalTime();
        if (ut < lastUt - 1)
        {
            events.Clear();
            lander = Guid.Empty;
            orbiter = Guid.Empty;
            journey = Guid.Empty;
            visitedMun = false;
            history.Clear();
            coupling = null;
        }
        lastUt = ut;
        ResolveCoupling();
        next = Time.realtimeSinceStartup + 4f;
        try
        {
            Vessel first = Find(lander), second = Find(orbiter);
            if (first != null && second != null && first.situation == Vessel.Situations.ORBITING && OnSurface(second))
            {
                Vessel swap = first;
                first = second;
                second = swap;
                lander = first.id;
                orbiter = second.id;
            }
            bool relevant = active.id == lander || active.id == orbiter;
            var snapshot = new Snapshot {
                observed_utc = DateTime.UtcNow.ToString("o"),
                ut = ut, active = Read(active, active), events = events.ToArray(),
                lander = relevant ? Read(first, active) : null,
                orbiter = relevant ? Read(second, active) : null,
                route = ReadRoute(active, ut),
                approach = relevant && first != null && second != null
                    && first.situation == Vessel.Situations.ORBITING && second.situation == Vessel.Situations.ORBITING
                    ? FlightDynamics.Rendezvous(first.orbit, second.orbit, ut) : null,
            };
            if (relevant && first != null && second != null && snapshot.approach == null)
                snapshot.pair_tracks = FlightDynamics.CompanionTracks(first, second, ut);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string temporary = path + ".tmp";
            File.WriteAllText(temporary, FlightPlanJson.Encode(snapshot));
            if (File.Exists(path)) File.Replace(temporary, path, null);
            else File.Move(temporary, path);
        }
        catch (Exception error)
        {
            if (!warned) Debug.LogWarning("[PATO Flight Plan] " + error.GetType().Name);
            warned = true;
        }
    }
}
