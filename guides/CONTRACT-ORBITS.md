# Contract orbits in the Atlas

Open **Atlas → Objects → Contract orbits**. Choose the pilot and a contract.
The dashed line is the contract target. Select **Show target orbit** to centre
the map on its body. The browser remembers which contract you pinned per pilot
while the page remains open.

The comparison shows the target apoapsis, periapsis and inclination.
**Target minus reading** gives the signed difference. A positive value means
the target is higher. The relative plane angle uses both inclination and
longitude of the ascending node when available. Compare trajectories around
the same body. KSP itself confirms when its conditions have been fulfilled.

The add-on reads active career contracts that expose a target orbit through
KSP's `SpecificOrbitParameter`. It includes up to 24 targets in the existing
flight-plan snapshot. Setup uses the same upload path, access permissions and
sampling schedule as other flight-plan readings. The Atlas fetches the latest
snapshot while its contract layer is open. An absent section means it has no
current contract data. An empty section means the current snapshot has no
active contract carrying a supported orbit.

The Atlas passes the pinned target in the renderer's `world.targets` list.
Its orbit uses the same Kepler elements as the live map. It carries a shape
and an orbital plane, with no position assigned to a spacecraft.

Update the PATO server before installing the updated add-on and collector.
The add-on reads the contracts already loaded by each pilot's game and does
not modify Luna's save. The public demo uses two fictional firms.
