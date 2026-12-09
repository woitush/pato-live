BEGIN;
CREATE TABLE sessions (player TEXT, sid TEXT, first REAL NOT NULL, last REAL NOT NULL,
 seq INTEGER NOT NULL, PRIMARY KEY(player,sid));
CREATE INDEX sessions_last ON sessions(player,last DESC);
CREATE TABLE observations (player TEXT, sid TEXT, seq INTEGER, ts REAL, data TEXT NOT NULL,
 PRIMARY KEY(player,sid,seq));
CREATE INDEX observations_time ON observations(ts);
CREATE TABLE events (id TEXT PRIMARY KEY, player TEXT, sid TEXT, ts REAL, data TEXT NOT NULL, replay TEXT NOT NULL);
CREATE INDEX events_time ON events(ts DESC);
CREATE TABLE vessels (player TEXT, ident TEXT, ts REAL, data TEXT NOT NULL, PRIMARY KEY(player,ident));
PRAGMA user_version=1;
COMMIT;
