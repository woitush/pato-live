# Ideas for PATO LIVE

## Shared agency missions

**Status: first mission implemented locally.** Repeatable mission choices and
consolidated newspaper coverage are ideas for follow-up. The screenshots show
the existing Live, Chronicle and Newspaper views with fictional flight data.

Add a **Missions** tab where two pilots can pick a shared goal before playing and follow their progress from the portal. The first mission could be **Mun Landing**, with one objective per pilot: land a vessel on the Mun.

1. The host chooses **Mun Landing**. The mission card shows both pilots and who still needs to land.
2. PATO credits each pilot when the Chronicle records their first confirmed Mun landing after the mission starts. As one pilot lands, the other can see that the mission is halfway complete.
3. After the second landing, the completed mission card links to both Chronicle replays and their newspaper coverage.

### First version

- One active shared mission and one objective per pilot. Use the existing pilot IDs and confirmed Chronicle events.
- Show **Waiting for landing**, **Landed**, or **Complete**. Show stale or missing telemetry on the Live cards and keep progress based on confirmed events.
- Count each pilot once. Older landings, landings on another body, and duplicate events should leave mission progress as it is.
- Link to existing replays and newspaper coverage when available. Start with one mission to test whether players use the panel to pick what to fly next.

### How it fits the portal

**Live** already shows both pilots side by side. Here one is raising periapsis at Kerbin while the other is descending toward the Mun.

![PATO Live with an orbital insertion and a Mun descent](live.png)

**Chronicle** records confirmed events. A completed mission could link to each pilot's event and its replay.

![Chronicle with a launch replay and a recorded Mun landing](mission-chronicle.png)

**Newspaper** gives you a record of what happened from both fictional newsrooms. The mission card could link to the relevant coverage.

![Telemetry facts and the two fictional newspapers in PATO](mission-newspaper.png)
