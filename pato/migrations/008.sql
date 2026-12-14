BEGIN;
CREATE TABLE IF NOT EXISTS scans (
    body TEXT NOT NULL,
    player TEXT NOT NULL CHECK(player IN ('p1','p2')),
    mask BLOB NOT NULL CHECK(length(mask)=24300),
    updated REAL NOT NULL,
    PRIMARY KEY (body, player)
);
PRAGMA user_version=8;
COMMIT;
