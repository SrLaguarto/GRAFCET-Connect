CREATE TABLE IF NOT EXISTS gc_news(email TEXT PRIMARY KEY,lang TEXT NOT NULL,created INTEGER NOT NULL,confirmed INTEGER,challenge TEXT UNIQUE,cancel TEXT UNIQUE NOT NULL,policy TEXT NOT NULL,notified INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS gc_budget(k TEXT PRIMARY KEY,period INTEGER NOT NULL,n INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS gc_pending ON gc_news(created) WHERE confirmed IS NULL;
CREATE INDEX IF NOT EXISTS gc_budget_period ON gc_budget(period);
CREATE VIEW IF NOT EXISTS gc_active AS SELECT email,lang,datetime(confirmed/1000,'unixepoch') AS confirmed_utc,policy FROM gc_news WHERE confirmed IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS gc_expire AFTER INSERT ON vigilancia WHEN NEW.tarea='github' BEGIN DELETE FROM gc_news WHERE confirmed IS NULL AND created <= (unixepoch()-86400)*1000; DELETE FROM gc_budget WHERE period < unixepoch()/86400; END;
