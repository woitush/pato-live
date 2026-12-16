BEGIN;
ALTER TABLE missions ADD COLUMN owner TEXT;
ALTER TABLE missions ADD COLUMN campaign TEXT;
ALTER TABLE missions ADD COLUMN strict INTEGER NOT NULL DEFAULT 0;
ALTER TABLE missions ADD COLUMN abandoned REAL;
ALTER TABLE missions ADD COLUMN request_id TEXT;
CREATE UNIQUE INDEX missions_request ON missions(owner,request_id) WHERE request_id IS NOT NULL;
PRAGMA user_version=9;
COMMIT;
