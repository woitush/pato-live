# Pilot statistics

Open **Overview → Pilot statistics**. Both pilots use the same period: the latest
session, the last seven or thirty days, or the whole career archive.

| Data | Current coverage |
| --- | --- |
| Launch, orbit, landing, splashdown, flyby, docking and crash | Chronicle events for each pilot. Docking follows the server visibility setting. Sandbox and Science-mode events are excluded. Imports made before game mode was tracked follow the Chronicle's existing legacy rules. |
| Reverted attempts | Distinct recorded attempt IDs, reported separately. Several events from one attempt count once. |
| Softest and fastest touchdown | Measured landing or splashdown speed from kept events. A missing measurement never counts as zero. Impact speed belongs to crash analysis, not this comparison. |
| Exploration and awards | Bodies from kept flybys, orbits and touchdowns. Earned badges link to kept events in the period. |
| Science | Recorded awards and distinct science subjects. Undated legacy seed data and reverted awards are excluded. No recorded awards for a pilot show as unavailable. |
| Play time and time together | Collector sessions include idle time and are not gameplay hours. A future estimate needs timestamped consecutive flight readings and explicit gap handling. |
| All-time speed, altitude, g-force and distance | Telemetry and replays hold some measurements. A true all-time maximum needs a durable aggregate or verified archive coverage. |
| Construction and costs | Mass is already sampled. A reliable launch-mass statistic needs a verified launch snapshot. Counts of construction parts, funds spent per mission and recovery attribution require separate data. |
| Fleet and bases over time | Luna provides a current world snapshot. Historical counts and ownership require periodic snapshots, with stable IDs or explicit unassigned ownership. |

The pilot view and the evening newspaper use the same event counting helper.
The Kerbin Times adds a factual pilot tally for kept launches and crashes to new evening summaries. Existing editions keep their original text.
The statistic is computed when the comparison is opened or refreshed, using
the current database. The portable demo uses fictional snapshots from the
same calculation. Neither path adds new polling to the game.
