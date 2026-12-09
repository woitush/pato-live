# The press: how the papers are written

Two newsrooms cover the confirmed events of the chronicle. The chronicle records everything; the papers choose what is worth a story.

- **PATO Official** is the agency's own voice. Everything is a success, the plan was written afterwards, a setback gets a new name. Passive voice, departments, indicators, quiet pride.
- **The Kerbin Times** is an independent paper that does not believe the agency. Documents, sources, awkward questions, "the agency did not respond by the time we went to print". When something really works, it says so, reluctantly but honestly.

The humour comes from the contrast between a serious institution and what actually happened in the game. Not every event is a disaster, and real achievements get a proper story.

## What is fact and what is fiction

- **Fact** is only what the chronicle recorded: the event, vessel name, player, body, measured numbers, and counts of earlier events. Every number printed in a column comes from a placeholder. A fragment may not contain digits of its own.
- **Fiction** is the institutions, their spokespeople and what they say. They never stand for a player, and no fragment quotes a player.
- The factual dispatch (pilot, place, time, altitude, touchdown speed) is printed apart from the columns by the page itself.
- A "first" is always the first **on PATO LIVE's record** (in the chronicle), never the first ever. Fragments about firsts must say so.
- A launch count is a count of launches in the chronicle. A reverted flight can be recorded twice, so texts say "the chronicle records a fourth launch", never "the rocket flew four times" or "four missions".
- A name is not a vessel. The paper treats two events as the same vessel only when the collector sends the same `vessel_id`, or, without one, when they share the name in one session after the vessel's latest launch from Kerbin. Otherwise an earlier story under the same name is recalled as the name's story (`name_callback`, `{name_issue}`), never as the vessel's.
- A touchdown speed is the vertical speed of the reading before contact, up to a few seconds old. Only speeds of 8 m/s or more are called hard, and only 2 m/s or less soft. Texts say "measured", not "exactly".
- Words the chronicle cannot confirm (crash, explosion, destroyed, wreck…) are refused by the checker. Nothing in the chronicle confirms any of them.

## How an edition is put together

When an event is recorded, the server reads the chronicle up to that moment and works out a **category**, a set of **tags**, a **news value** from 0 to 100 and, from these and what the paper printed lately, the **tier**:

| Tier | What it gets | Who prints it |
|---|---|---|
| `folded` | nothing, it only counts in the summary | nobody |
| `brief` | headline + one paragraph | one paper, taking turns |
| `news` | headline, lead, body, memory, punchline | both |
| `feature` | as news, plus a quote | both |
| `special` | as feature, plus a notice | both |
| `summary` | headline, lead, body, quote, memory, punchline, advertisement | both |

Then for each paper and each language it picks one fragment per slot. Polish and English are chosen separately: same facts, different jokes. The result is stored in the `editions` table and never written again.

A **summary** is written once both collectors have sent nothing for 10 minutes, so it follows the players leaving the game, not a lull in events. It covers at most the last 12 hours and needs at least 3 events. Its "best of the evening" (`{prev_issue}`) is the feature or special with the highest news value. The routine that folded is listed in one factual notice of the Times, "Z kroniki wieczoru" / "Also in the Chronicle", with counts only.

## Editorial policy

| News value | Tier |
|---|---|
| 85 and more | special |
| 55–84 | feature |
| 30–54 | news |
| 15–29 | brief |
| below 15 | folded |

Specials and features always run. News and briefs share a budget of two an hour for both players, at most one brief per half hour, and the same pilot's same kind of story within half an hour steps down one tier. Whatever does not fit folds into the evening's summary: it stays in the chronicle and in the summary's counts.

## Categories and tiers

| Category | When | News value |
|---|---|---|
| `launch_first` | a player's first launch on record | 70 |
| `launch` | any other launch | 20 if the name is new to the player, else 8 |
| `launch_repeat` | a name launched again in the same session | 2nd 15; 3rd 25; 5th, 10th, 15th… 35; others 0 |
| `orbit_first` | a player's first orbit of this body on record | 65; 90 if no one had orbited this body (not Kerbin) |
| `orbit` | another orbit | 30 away from Kerbin, 5 at Kerbin; 0 when the same vessel already orbited this body (the way back) |
| `landing_first` | a player's first landing on this body (not Kerbin) | 70; 90 if no one had landed there |
| `landing_return` | landing on Kerbin after this vessel's orbit | 60 the player's first return on record, else 35 |
| `landing_hard` | touchdown measured at 8 m/s or more | 40; 45 at the 3rd, 5th, 10th… |
| `landing` | any other landing | 30 away from Kerbin, 12 at Kerbin, 45 a soft record; 60 the first landing of a shared Mun mission |
| `mission_complete` | the second player's Mun landing of a shared mission | 95 |
| `splashdown_return` | splashdown on Kerbin after this vessel's orbit | as `landing_return` |
| `splashdown` | any other splashdown | 30 the player's first, else 16 |
| `summary` | end of an evening | summary |
| `fallback` | safe texts used when nothing else fits | – |

A launch reaching 10, 25, 50, 100… launches of the agency is a jubilee: 60.

### Incidents waiting for detection

`crash`, `deorbit`, `docking`, `fuel_out` and `rescue` have categories and texts, so the paper is ready for them. No edition is written about them until the collector detects them reliably: only a `Press(experimental=True)`, used by tests and the simulator, prints them. The checker lets their texts use words like crash, which no other text may.

## Tags

| Tag | Meaning |
|---|---|
| `kerbin`, `other_body` | where it happened |
| `first_pilot` | the player's first launch on record |
| `new_name`, `repeat_session` | the name is new to this player; was launched (orbit: orbited this body) earlier in this session |
| `jubilee` | the agency's launch count is a round number |
| `first_pilot_body`, `first_agency_body` | first orbit or landing on this body for the player; for anyone |
| `hard`, `soft`, `normal`, `unmeasured` | touchdown verdict |
| `record_soft` | the softest measured landing on this body so far (with at least two before) |
| `repeat_hard` | the player had a hard landing before |
| `returned`, `first_return` | this vessel orbited before landing on Kerbin; the player's first such return on record |
| `mission_first`, `mission_complete` | first, second player's Mun landing of the current shared mission |
| `callback` | the paper wrote about this vessel before (`{prev_issue}`) |
| `name_callback` | the paper wrote about this name before, and nothing proves it is the same vessel (`{name_issue}`) |
| `first_pilot_splash` | the player's first splashdown on record |
| summary: `solo`, `duo`, `tie`, `no_landing`, `has_orbit`, `has_landing`, `busy`, `quiet`, `has_feature`, `has_digest` | shape of the evening; `tie` needs both players with the same number of launches, at least one each |

## Placeholders

| Placeholder | Example PL / EN | Present |
|---|---|---|
| `{ship}` | Kaczor 3 | vessel has a name |
| `{pilot}`, `{other_pilot}` | Riva | always |
| `{body}` | Mun | body known |
| `{body_gen}`, `{body_loc}`, `{body_ins}` (PL) | Muna, Munie, Munem | body known |
| `{the_body}` (EN) | the Mun, Duna: after a preposition ("on {the_body}") | body known |
| `{touchdown}` | 9,4 / 9.4 (m/s, without unit) | landing measured |
| `{record_prev}` | previous best touchdown on this body | `record_soft` |
| `{alt_km}` | 84 (km, without unit) | orbit |
| `{name_n}`, `{hard_n}`, `{total}` | count of launches under this name in the session; the player's hard landings; agency launches | launch / hard landing |
| `{issue}`, `{prev_issue}`, `{hard_issue}`, `{name_issue}` | this edition; the last edition about this vessel (summary: the evening's best story); the edition of the player's last hard landing; the last edition about another vessel of this name | always / `callback` / `repeat_hard` / `name_callback` |
| `{x_ord_m}`, `{x_ord_f}`, `{x_ord_n}` (PL), `{x_ord}` (EN) | czwarty, czwarta, czwarte / fourth | for any number above |
| `{s_launch}`, `{s_orbit}`, `{s_landing}`, `{s_splash}`, `{s_minutes}` | 8 startów / 8 launches | summary |
| `{lead_pilot}`, `{lead_n}` | who launched most, and how many | summary without a tie |
| `{inst:id}`, `{inst_gen:id}` | name of an institution, Polish genitive | always |

A fragment using a placeholder is only chosen when its value exists, so missing data never prints as a gap or a guess.

## Writing fragments

Files: `pato/newsroom/pl/*.toml` and `pato/newsroom/en/*.toml`. One file per category family. Fragments come in groups that share their settings:

```toml
[[group]]
slot = "headline"          # headline, lead, body, quote, memory, punch, notice, ad
voice = "times"            # official, times or any
cats = ["landing_hard"]
angle = "norm"             # headlines only: the thread the rest must follow
when = ["hard"]            # all of these tags must be present
unless = ["record_soft"]   # none of these may be present
motifs = ["bureaucracy"]   # the joke mechanism; see "Motifs" below
says = ["spoke:agency"]    # rarely needed: states are read from the words
texts = [
  "{touchdown} m/s. Agencja nazywa to lądowaniem, słownik ma inne propozycje",
  { text = "Komisja ustala, czy to było lądowanie", angle = "terminology" },
]
```

- A fragment in a family's parent category (`landing`, `launch`…) can appear in every category of that family. It must be true for all of them, or say with `when`/`unless` when it is not.
- `angles = ["norm"]` on a lead, body or punchline keeps it to headlines of that angle. Without `angles` it fits any.
- A quote has `inst = "insurer"`: the speaker is printed from the lexicon. A quote never names a player.
- A punchline may name an institution only if the column already did.
- `notice` and `ad` have a `title` as well.
- Polish texts use „” quotes. A ship name goes in quotes: statek „{ship}”.

### Narrative state

A column is one story. The library reads from each paragraph what it says about the story, using the patterns in `lexicon.toml` (`[states]`):

| State | Said by |
|---|---|
| `spoke:agency` | a quote from any agency unit, or "the spokesperson replied…" |
| `silent:agency` | "PATO had not responded by the time we went to print" |
| `spoke:insurer`, `silent:insurer`… | a quote from that institution; the institution "declined to comment" |
| `shown:plan`, `hidden:plan` | "PATO sent us the plan"; "we can't show you the plan" |

A paragraph is never chosen when the column already said the opposite: after a spokesperson's answer, no punchline says the agency stayed silent. When the patterns read a fragment wrongly, give it `says = [...]` (an empty list says nothing).

### Motifs

A motif is a joke mechanism. Motifs are read from the words too (`[motifs]` in the lexicon: statement, spokesperson, silence, retro_plan, slides, accounting, paperwork, insurance, fuel_sales, leak, credit), and `motifs = [...]` adds more. A column never uses a motif twice, and the paper prefers motifs it has not printed in its last six editions. `tools/press_sim.py` reports how often each motif appears per 100 columns: when one dominates, write for the others.

Mechanisms worth writing for: bureaucracy, corporate language, creative accounting, feuds between institutions, press conferences, absurd advertising, organisational incompetence, ironic technical comparisons, investigative reporting, recurring scandals that grow from the record, satirical corrections, and sincere congratulations for real successes.

### Language rules

- **Polish names do not decline.** Write `{pilot}` and `{ship}` only where the nominative is correct: „Za sterami: {pilot}.”, „pilot {pilot} ma na koncie…”, „statek „{ship}” wylądował”. Never „pilota {pilot}”.
- **Players have no assumed gender.** No past-tense verb may agree with `{pilot}` („{pilot} wylądował” is wrong in Polish; use the ship as the subject, the present tense or a noun phrase). English uses they or the name.
- English is written for English readers, not translated. Keep the facts, change the joke.
- Numbers come with their unit in the text: `{touchdown} m/s`, `{alt_km} km`.
- A count or callback from the record (`{hard_n}`, `{prev_issue}`, `{name_n}`, `{total}`, `{record_prev}`) is stated once per column: after one paragraph uses it, the others that need it are skipped. The headline may repeat it.
- The lead of a feature or special edition comes from the category's own leads, so a big story opens with the story. Write a few for every category that can be a feature.

### Taste

- Satire of institutions, press conferences, corporate language. The joke is in the distance between the tone and the facts.
- Not childish, not random. No recurring jokes about coffee, postcards or office workers.
- Recurring jokes grow out of the record (the insurer after a second hard landing), not chance.
- A success gets a success story. The Times concedes it, in its own way.

## Checking

```powershell
.venv\Scripts\python -m pato.press --stats
.venv\Scripts\python tools\press_sim.py --events 2500
```

The first lists every problem in the library and how many fragments each category has. The second plays thousands of synthetic events through the real store and reports what was published, repetition of fragments and motifs, contradictions within a column, timing, invented numbers, impossible altitudes and archive stability. `--experimental` also plays the incidents waiting for detection; `--library` points it at another newsroom folder.

### Cost

An edition reads the chronicle's history through expression indexes on the events table (migration 004), asks "is there any" instead of counting where it can, carries the agency's launch count from the last launch's edition, and looks for unwritten editions only since the last pass. Measured on 50,000 synthetic events: about 1 ms per event up to 30,000 events and about 3 ms after that, flat to 50,000. The slowest steps left are the commit and reading the usage table, whose size follows the library, not the history. A new history query should come with its index and a check with `EXPLAIN QUERY PLAN`.
