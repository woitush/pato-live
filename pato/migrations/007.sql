BEGIN;
-- When the achievements started counting. Nothing before it unlocks anything.
CREATE TABLE IF NOT EXISTS progression (key TEXT PRIMARY KEY, value TEXT NOT NULL);
-- One row per unlock: who (p1, p2 or agency), when, and the event that did it.
CREATE TABLE IF NOT EXISTS achievements (
    id TEXT NOT NULL,
    owner TEXT NOT NULL,
    unlocked REAL NOT NULL,
    event_id TEXT NOT NULL,
    PRIMARY KEY (id, owner)
);
PRAGMA user_version=7;
COMMIT;
