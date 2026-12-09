BEGIN;
-- One printed edition: both papers' columns about one event or one evening.
-- Written once and never rendered again, so a new library keeps old issues.
CREATE TABLE IF NOT EXISTS editions (
 issue INTEGER PRIMARY KEY,
 key TEXT UNIQUE NOT NULL,
 event_id TEXT,
 player TEXT,
 ship TEXT,
 ts REAL NOT NULL,
 tier TEXT NOT NULL,
 category TEXT NOT NULL,
 library TEXT NOT NULL,
 data TEXT NOT NULL,
 -- News value of the story, 0 to 100: what the editorial policy ranked it.
 score INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS editions_ship ON editions(player, ship, ts);
-- The editorial policy looks back an hour; the summary looks back an evening.
CREATE INDEX IF NOT EXISTS editions_time ON editions(ts, tier);
CREATE INDEX IF NOT EXISTS editions_story ON editions(player, category, ts);
CREATE INDEX IF NOT EXISTS editions_category ON editions(category, ts);
CREATE INDEX IF NOT EXISTS editions_event ON editions(event_id);
-- The press reads the chronicle's history by kind: launches of a player,
-- landings on a body. These follow the expressions in pato/press.py.
CREATE INDEX IF NOT EXISTS events_kind ON events(json_extract(data,'$.type'), player, ts);
CREATE INDEX IF NOT EXISTS events_kind_time ON events(json_extract(data,'$.type'), ts);
CREATE INDEX IF NOT EXISTS events_name ON events(json_extract(data,'$.type'), player, json_extract(data,'$.vessel_name'));
CREATE INDEX IF NOT EXISTS events_body ON events(json_extract(data,'$.type'), json_extract(data,'$.body'), player);
CREATE INDEX IF NOT EXISTS events_touchdown ON events(json_extract(data,'$.type'), json_extract(data,'$.body'), json_extract(data,'$.touchdown_m_s'));
CREATE INDEX IF NOT EXISTS events_hard ON events(json_extract(data,'$.type'), player, json_extract(data,'$.touchdown_m_s'));
-- When each fragment was last printed, so the papers do not repeat themselves.
CREATE TABLE IF NOT EXISTS press_usage (frag TEXT PRIMARY KEY, last INTEGER NOT NULL, uses INTEGER NOT NULL);
PRAGMA user_version=4;
COMMIT;
