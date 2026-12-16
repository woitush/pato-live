using System;
using System.Collections.Generic;
using UnityEngine;

internal static class FlightDynamics
{
    [Serializable]
    internal sealed class Track
    {
        public string body;
        public string end;
        public double start_ut;
        public double end_ut;
        public Point[] points;
    }

    [Serializable]
    internal sealed class Point
    {
        public double x;
        public double y;
        public double z;

        public Point(Vector3d position)
        {
            x = Math.Round(position.x);
            y = Math.Round(position.y);
            z = Math.Round(position.z);
        }
    }

    [Serializable]
    internal sealed class Route
    {
        public string outcome = "unknown";
        public Track[] tracks;
        public Point[] history;
        public bool has_flyby;
        public double flyby_ut;
        public double flyby_alt_m;
        public Point flyby_point;
        public Point mun_point;
        public bool has_entry;
        public double entry_ut;
        // NaN is written as null: there is no return leg to measure yet.
        public double return_pe_m = double.NaN;
    }

    [Serializable]
    internal sealed class Approach
    {
        public double ut;
        public double horizon_ut;
        public double separation_m;
        public double speed_m_s;
        public Point closest_first;
        public Point closest_second;
        public Point[] first;
        public Point[] second;
    }

    [Serializable]
    internal sealed class PairTracks
    {
        public Point[] first;
        public Point[] second;
    }

    [Serializable]
    internal sealed class Braking
    {
        public double height_m;
        public double descent_m_s;
        public double upward_thrust_kn;
        public double mass_t;
        public double gravity_m_s2;
        public string mode;
    }

    [Serializable]
    internal sealed class Maneuver
    {
        public double ut;
        public double delta_v_m_s;
        public string outcome;
        public double return_pe_m = double.NaN;
        public double closest_ut = double.NaN;
        public double separation_m = double.NaN;
        public double relative_speed_m_s = double.NaN;
    }

    internal static Braking BrakingSnapshot(Vessel vessel)
    {
        double height = vessel.radarAltitude;
        double descent = -vessel.verticalSpeed;
        if (vessel.packed || vessel.LandedOrSplashed || TimeWarp.CurrentRate > 4
            || !Finite(height) || height <= 0 || !Finite(descent) || descent < 1)
            return null;
        // Outside an atmosphere KSP can provide an available full-throttle figure.
        // In air or with response-limited engines use the thrust actually being produced.
        var engines = vessel.FindPartModulesImplementing<ModuleEngines>();
        bool vacuum = vessel.staticPressurekPa <= 0;
        foreach (ModuleEngines engine in engines)
            if (Ready(engine) && (engine.useEngineResponseTime || engine.useThrustCurve || engine.throttleLocked))
                vacuum = false;
        Vector3d up = vessel.up.normalized;
        double upward = 0;
        foreach (ModuleEngines engine in engines)
        {
            if (!Ready(engine) || engine.thrustTransforms == null || engine.thrustTransforms.Count == 0) continue;
            double thrust = vacuum ? engine.MaxThrustOutputVac(true) : engine.GetCurrentThrust();
            if (!Finite(thrust) || thrust <= 0) continue;
            double vertical = 0, weightSum = 0;
            bool weighted = engine.thrustTransformMultipliers != null
                && engine.thrustTransformMultipliers.Count == engine.thrustTransforms.Count;
            for (int i = 0; i < engine.thrustTransforms.Count; i++)
            {
                Transform nozzle = engine.thrustTransforms[i];
                if (nozzle == null) continue;
                double weight = weighted ? Math.Max(0, engine.thrustTransformMultipliers[i]) : 1;
                Vector3d direction = -nozzle.forward;
                vertical += weight * Vector3d.Dot(direction, up);
                weightSum += weight;
            }
            if (weightSum > 0) upward += thrust * vertical / weightSum;
        }
        double mass = vessel.GetTotalMass();
        double radius = vessel.mainBody.Radius + vessel.altitude;
        double gravity = vessel.mainBody.gravParameter / (radius * radius);
        if (!Finite(upward) || !Finite(mass) || mass <= 0 || !Finite(gravity) || gravity <= 0) return null;
        return new Braking {
            height_m = height, descent_m_s = descent, upward_thrust_kn = upward,
            mass_t = mass, gravity_m_s2 = gravity, mode = vacuum ? "vacuum_full" : "current",
        };
    }

    private static bool Ready(ModuleEngines engine)
    {
        return engine.isEnabled && engine.EngineIgnited && !engine.flameout;
    }

    internal static Maneuver ManeuverSnapshot(Vessel vessel, Vessel companion, double now, bool passedMun)
    {
        var solver = vessel.patchedConicSolver;
        if (solver == null || solver.maneuverNodes == null) return null;
        ManeuverNode node = null;
        foreach (ManeuverNode candidate in solver.maneuverNodes)
            if (candidate != null && candidate.nextPatch != null && candidate.UT >= now
                && (node == null || candidate.UT < node.UT))
                node = candidate;
        if (node == null) return null;
        double deltaV = node.DeltaV.magnitude;
        if (!Finite(deltaV)) return null;

        var result = new Maneuver { ut = node.UT, delta_v_m_s = deltaV };
        Route route = Predict(node.nextPatch, node.UT, passedMun);
        if (route != null)
        {
            result.outcome = route.outcome;
            result.return_pe_m = route.return_pe_m;
        }
        Orbit target = companion != null && companion.situation == Vessel.Situations.ORBITING ? companion.orbit : null;
        // The companion's currently known patch must extend through the planned burn.
        if (target != null && End(target, now, Math.Max(1, node.UT - now + 1)) > node.UT)
        {
            Approach approach = Rendezvous(node.nextPatch, target, node.UT);
            if (approach != null)
            {
                result.closest_ut = approach.ut;
                result.separation_m = approach.separation_m;
                result.relative_speed_m_s = approach.speed_m_s;
            }
        }
        return result.outcome != null || Finite(result.closest_ut) ? result : null;
    }

    private static Point[] TrackCraft(Vessel vessel, double ut)
    {
        Orbit orbit = vessel.orbit;
        if (orbit == null) return null;
        double end = End(orbit, ut, Bound(orbit) ? orbit.period : 7200);
        Func<double, Vector3d> position = orbit.getRelativePositionAtUT;
        Func<double, double> radius = t => position(t).magnitude;
        double target = vessel.mainBody.Radius;
        if (orbit.PeA < 0 && radius(ut) >= target)
        {
            double close = Closest(radius, ut, end, 64);
            if (radius(close) <= target) end = InboundCrossing(radius, ut, close, target);
        }
        return Trace(position, ut, end, 41);
    }

    internal static PairTracks CompanionTracks(Vessel first, Vessel second, double ut)
    {
        if (first.mainBody == null || first.mainBody != second.mainBody) return null;
        if (first.LandedOrSplashed && second.LandedOrSplashed) return null;
        // Orbit positions use KSP's orbital axes. Leave ground positions out of
        // the orbital chart until a surface projection is available.
        return new PairTracks {
            first = first.LandedOrSplashed ? null : TrackCraft(first, ut),
            second = second.LandedOrSplashed ? null : TrackCraft(second, ut),
        };
    }

    private static bool Finite(double value)
    {
        return !double.IsNaN(value) && !double.IsInfinity(value);
    }

    private static bool Bound(Orbit orbit)
    {
        return orbit.eccentricity < 1 && Finite(orbit.period) && orbit.period > 0;
    }

    private static double End(Orbit orbit, double start, double span)
    {
        var transition = orbit.patchEndTransition;
        if (transition != Orbit.PatchTransitionType.FINAL && Finite(orbit.EndUT) && orbit.EndUT > start)
            return Math.Min(start + span, orbit.EndUT);
        return start + span;
    }

    // Refine a minimum bracketed by the sampled time line. The objective uses
    // positions at the same game UT, including for packed/unloaded vessels.
    private static double Refine(Func<double, double> objective, double left, double right)
    {
        for (int step = 0; step < 32 && right - left > 0.02; step++)
        {
            double a = left + (right - left) / 3;
            double b = right - (right - left) / 3;
            if (objective(a) <= objective(b)) right = b;
            else left = a;
        }
        return (left + right) / 2;
    }

    internal static double Closest(Func<double, double> objective, double start, double stop, int intervals)
    {
        double step = (stop - start) / intervals;
        double best = start, value = objective(start), left = value, center = objective(start + step);
        for (int i = 1; i < intervals; i++)
        {
            double next = i + 1 == intervals ? stop : start + (i + 1) * step;
            double right = objective(next);
            if (center <= left && center <= right && (center < left || center < right))
            {
                double candidate = Refine(objective, start + (i - 1) * step, next);
                double score = objective(candidate);
                if (score < value) { best = candidate; value = score; }
            }
            left = center;
            center = right;
        }
        return center < value ? stop : best;
    }

    private static double InboundCrossing(Func<double, double> radius, double start, double low, double boundary)
    {
        for (int i = 0; i < 36 && low - start > 0.02; i++)
        {
            double t = (start + low) / 2;
            if (radius(t) > boundary) start = t;
            else low = t;
        }
        return low;
    }

    private static Point[] Trace(Func<double, Vector3d> position, double start, double end, int count)
    {
        var points = new Point[count];
        for (int i = 0; i < count; i++)
            points[i] = new Point(position(start + (end - start) * i / (count - 1)));
        return points;
    }

    internal static Route Predict(Orbit initial, double now, bool passedMun = false)
    {
        if (initial == null || initial.referenceBody == null) return null;
        Route result = new Route();
        var tracks = new List<Track>(3);
        double start = now;
        bool seenMun = passedMun;
        for (Orbit patch = initial; patch != null && patch.activePatch && tracks.Count < 4; patch = patch.nextPatch)
        {
            Orbit orbit = patch;
            CelestialBody body = orbit.referenceBody;
            if (body == null) break;
            string name = body.bodyName;
            bool mun = name == "Mun" && body.referenceBody != null && body.referenceBody.bodyName == "Kerbin";
            if (!mun && name != "Kerbin") break;
            bool returning = !mun && seenMun;
            bool final = orbit.patchEndTransition == Orbit.PatchTransitionType.FINAL;
            double end = End(orbit, start, final && Bound(orbit) ? orbit.period : 172800);
            if (!Finite(end) || end <= start) break;
            Func<double, Vector3d> relative = orbit.getRelativePositionAtUT;
            Func<double, double> radius = t => relative(t).magnitude;
            Func<double, Vector3d> position = t => relative(t) + (mun ? body.orbit.getRelativePositionAtUT(t) : Vector3d.zero);
            string transition = orbit.patchEndTransition.ToString();
            if (mun || returning)
            {
                double close = Closest(radius, start, end, 64);
                double closest = radius(close);
                if (mun)
                {
                    seenMun = true;
                    if (closest <= body.Radius)
                    {
                        end = InboundCrossing(radius, start, close, body.Radius);
                        transition = "SURFACE";
                        result.outcome = "mun_impact";
                    }
                    else if (final && Bound(orbit))
                    {
                        // A closed orbit that never leaves the Mun. Its periapsis
                        // comes round every lap and is not a flyby on the way home.
                        result.outcome = "mun_orbit";
                    }
                    else if (close < end - 0.1)
                    {
                        result.has_flyby = true;
                        result.flyby_ut = close;
                        result.flyby_alt_m = closest - body.Radius;
                        result.flyby_point = new Point(position(close));
                        result.mun_point = new Point(body.orbit.getRelativePositionAtUT(close));
                    }
                }
                else
                {
                    double atmosphere = body.Radius + body.atmosphereDepth;
                    result.return_pe_m = closest - body.Radius;
                    if (body.atmosphereDepth > 0 && closest <= atmosphere)
                    {
                        end = InboundCrossing(radius, start, close, atmosphere);
                        transition = "ENTRY";
                        result.outcome = "free_return";
                        result.has_entry = true;
                        result.entry_ut = end;
                    }
                    else if (final && (Bound(orbit) || close < end - 0.1))
                        result.outcome = "miss";
                }
            }
            tracks.Add(new Track {
                body = name, start_ut = start, end_ut = end, end = transition,
                points = Trace(position, start, end, 41),
            });
            if (final || transition == "MANEUVER" || transition == "ENTRY" || transition == "SURFACE"
                || Math.Abs(end - orbit.EndUT) > 0.1)
                break;
            start = end;
        }
        if (!seenMun || tracks.Count == 0) return null;
        result.tracks = tracks.ToArray();
        return result;
    }

    internal static Point KerbinPosition(Orbit orbit, double ut)
    {
        if (orbit == null || orbit.referenceBody == null) return null;
        CelestialBody body = orbit.referenceBody;
        Vector3d position = orbit.getRelativePositionAtUT(ut);
        if (body.bodyName == "Kerbin") return new Point(position);
        if (body.bodyName == "Mun" && body.referenceBody != null && body.referenceBody.bodyName == "Kerbin")
            return new Point(position + body.orbit.getRelativePositionAtUT(ut));
        return null;
    }

    internal static Approach Rendezvous(Orbit first, Orbit second, double now)
    {
        if (first == null || second == null || first.referenceBody != second.referenceBody
            || first.referenceBody == null || !Bound(first) || !Bound(second)
            || first.PeA <= first.referenceBody.atmosphereDepth || second.PeA <= second.referenceBody.atmosphereDepth)
            return null;
        double shortest = Math.Min(first.period, second.period);
        double horizon = Math.Min(End(first, now, shortest * 3), End(second, now, shortest * 3));
        if (horizon <= now) return null;
        Func<double, double> distance = t => (first.getRelativePositionAtUT(t) - second.getRelativePositionAtUT(t)).sqrMagnitude;
        double closest = Closest(distance, now, horizon, 144);
        return new Approach {
            ut = closest, horizon_ut = horizon,
            separation_m = Math.Sqrt(distance(closest)),
            speed_m_s = (first.getOrbitalVelocityAtUT(closest) - second.getOrbitalVelocityAtUT(closest)).magnitude,
            closest_first = new Point(first.getRelativePositionAtUT(closest)),
            closest_second = new Point(second.getRelativePositionAtUT(closest)),
            first = Trace(first.getRelativePositionAtUT, now, horizon, 61),
            second = Trace(second.getRelativePositionAtUT, now, horizon, 61),
        };
    }
}
