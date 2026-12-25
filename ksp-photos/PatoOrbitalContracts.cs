using System;
using System.Collections.Generic;
using Contracts;
using FinePrint.Contracts.Parameters;

internal static class PatoOrbitalContracts
{
    internal sealed class Target
    {
        public string id;
        public string title;
        public string company;
        public string body;
        public double ap_m, pe_m, sma_m, ecc, inc_deg, lan_deg, argpe_deg;
    }

    private static string Text(string value, int limit)
    {
        string text = (value ?? "").Trim();
        return text.Length <= limit ? text : text.Substring(0, limit);
    }

    private static bool Finite(double value)
    {
        return !double.IsNaN(value) && !double.IsInfinity(value) && Math.Abs(value) <= 1e15;
    }

    private static double Angle(double value)
    {
        return (value % 360 + 360) % 360;
    }

    internal static Target[] Read()
    {
        ContractSystem system = ContractSystem.Instance;
        if (system == null || HighLogic.CurrentGame == null ||
            HighLogic.CurrentGame.Mode != Game.Modes.CAREER) return null;
        var targets = new List<Target>();
        foreach (Contract contract in system.GetCurrentActiveContracts<Contract>(item => true))
        {
            int index = 0;
            foreach (ContractParameter parameter in contract.AllParameters)
            {
                var match = parameter as SpecificOrbitParameter;
                if (match == null) continue;
                int key = index++;
                Orbit orbit = match.Orbit;
                if (orbit == null || orbit.referenceBody == null ||
                    !Finite(orbit.semiMajorAxis) || orbit.semiMajorAxis <= 0 ||
                    !Finite(orbit.eccentricity) || orbit.eccentricity < 0 || orbit.eccentricity >= 1 ||
                    !Finite(orbit.inclination) || orbit.inclination < 0 || orbit.inclination > 180 ||
                    !Finite(orbit.LAN) || !Finite(orbit.argumentOfPeriapsis) ||
                    !Finite(orbit.ApA) || !Finite(orbit.PeA) || orbit.ApA < orbit.PeA) continue;
                string title = Text(contract.Title, 160);
                string body = Text(orbit.referenceBody.bodyName, 120);
                if (title.Length == 0 || body.Length == 0) continue;
                targets.Add(new Target {
                    id = contract.ContractGuid.ToString("N") + "-" + key,
                    title = title, body = body,
                    company = Text(contract.Agent == null ? "" : contract.Agent.Title, 120),
                    ap_m = orbit.ApA, pe_m = orbit.PeA, sma_m = orbit.semiMajorAxis,
                    ecc = orbit.eccentricity, inc_deg = orbit.inclination,
                    lan_deg = Angle(orbit.LAN), argpe_deg = Angle(orbit.argumentOfPeriapsis),
                });
                if (targets.Count == 24) return targets.ToArray();
            }
        }
        return targets.ToArray();
    }
}
