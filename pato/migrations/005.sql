BEGIN;
CREATE TABLE IF NOT EXISTS reverted_attempts (
    player TEXT NOT NULL,
    attempt TEXT NOT NULL,
    PRIMARY KEY (player, attempt)
);
CREATE INDEX IF NOT EXISTS events_attempt ON events (player, json_extract(data, '$.attempt_id'));
PRAGMA user_version=5;
COMMIT;
