BEGIN;
CREATE TABLE IF NOT EXISTS science_seed (
    subject TEXT PRIMARY KEY, title TEXT NOT NULL, earned REAL NOT NULL, cap REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS science_awards (
    player TEXT NOT NULL, id TEXT NOT NULL, subject TEXT NOT NULL, title TEXT NOT NULL,
    earned REAL NOT NULL, cap REAL NOT NULL, points REAL NOT NULL, vessel TEXT,
    ts TEXT NOT NULL, attempt TEXT, PRIMARY KEY (player,id)
);
CREATE TABLE IF NOT EXISTS science_catalog (
    id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL
);
PRAGMA user_version=6;
COMMIT;
