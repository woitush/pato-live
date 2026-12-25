# Craft families and flight plans

Enter the flight objective in the VAB/SPH description box before launch.
Optional lines describe the project version:

```text
Zbliżenie do Muna i osadzenie satelity na jego orbicie
Seria: BLZK Mun
Wersja: 2
Na bazie: 1
```

The English labels are `Family:`, `Version:` and `Based on:`. Use a unique
version within each family. `Na bazie` names a previously flown version in the
same family, pilot slot and career. It makes a branch visible in **Overview →
Craft families**. Without these lines, names such as EMBRAER III and BLZK-4
form families by suffix. The next major version follows the previous one.
A dotted suffix such as 3.1 branches from 3. These links carry an inferred
label. Versions seen only in reverted attempts appear with a trial label.

The KSP add-on captures the editor's exact rollout description and matches it
to the active vessel on the pad. The collector adds the brief to the existing
telemetry reading. Chronicle events and their editions keep a copy of the
brief as it was recorded. Older data and launches for which the add-on missed
rollout can still appear in the suggested families. Plans are optional and
preserved in the author's language.

The newspaper prints the plan beside the confirmed outcome. A confirmed
orbit and a successful payload deployment require separate evidence.
Publications and the public demo use the same presentation, with
fictional projects in the demo. This feature requires an updated server,
collector, and PATO add-on. The add-on does not modify campaign saves.
