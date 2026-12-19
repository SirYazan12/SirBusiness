CREATE TABLE members(
 id INTEGER PRIMARY KEY AUTOINCREMENT, alias TEXT UNIQUE NOT NULL, salt BLOB NOT NULL, verifier BLOB NOT NULL,
 created INTEGER NOT NULL, trial INTEGER, tier TEXT NOT NULL DEFAULT 'none' CHECK(tier IN ('none','business','pro')),
 admin INTEGER DEFAULT 0, suspended INTEGER DEFAULT 0,
 failed INTEGER NOT NULL DEFAULT 0, locked_until INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE sessions(
 digest BLOB PRIMARY KEY, member INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
 expires INTEGER NOT NULL
);
CREATE TABLE access(
 business INTEGER NOT NULL REFERENCES business(id) ON DELETE CASCADE CHECK(business>4),
 member INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
 role TEXT NOT NULL CHECK(role IN ('owner','viewer','editor')),
 PRIMARY KEY(business,member)
);
CREATE UNIQUE INDEX single_owner ON access(business) WHERE role='owner';
CREATE TABLE settings(id INTEGER PRIMARY KEY CHECK(id=1), trial_days INTEGER DEFAULT 7, next_id INTEGER DEFAULT 5);
INSERT INTO settings(id) VALUES(1);
CREATE TABLE admin_log(id INTEGER PRIMARY KEY, stamp INTEGER NOT NULL, actor INTEGER, event TEXT NOT NULL, subject INTEGER);
PRAGMA user_version=2;
