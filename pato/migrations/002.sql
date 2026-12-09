BEGIN;
CREATE INDEX event_session ON events(player,sid);
CREATE TABLE reactions(eid TEXT, player TEXT, emoji TEXT NOT NULL, PRIMARY KEY(eid,player));
PRAGMA user_version=2;
COMMIT;
