CREATE TABLE business(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, ar TEXT NOT NULL,
 currency TEXT NOT NULL DEFAULT 'SAR' CHECK(currency IN ('SAR','USD','AED','EUR')),
 demo INTEGER NOT NULL DEFAULT 1 CHECK(demo=1)
);
CREATE TABLE ledger(
 id INTEGER PRIMARY KEY AUTOINCREMENT, business INTEGER NOT NULL REFERENCES business(id),
 day TEXT NOT NULL, paid TEXT CHECK(paid IS NULL OR paid>=day),
 kind TEXT NOT NULL, category TEXT NOT NULL, title TEXT NOT NULL, arabic TEXT NOT NULL DEFAULT '',
 cents INTEGER NOT NULL CHECK(cents>0), fixed INTEGER NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '',
 UNIQUE(business,day,kind,category,title,cents)
);
CREATE INDEX by_period ON ledger(business,day);
CREATE TABLE targets(
 business INTEGER NOT NULL REFERENCES business(id),period TEXT NOT NULL,
 metric TEXT NOT NULL, cents INTEGER NOT NULL CHECK(cents>0),
 PRIMARY KEY(business,period,metric)
);
CREATE TABLE scenarios(
 business INTEGER NOT NULL REFERENCES business(id), name TEXT NOT NULL, assumptions TEXT NOT NULL,
 PRIMARY KEY(business,name)
);
CREATE VIEW fact_transactions AS
 SELECT id,business,day,paid,kind,category,cents,
 CASE WHEN kind='sale' THEN cents ELSE 0 END revenue,
 CASE WHEN kind IN ('cost','expense') THEN cents ELSE 0 END expenses,
 CASE WHEN kind='cost' THEN cents ELSE 0 END cogs,
 CASE WHEN paid IS NULL THEN 0 WHEN kind IN ('sale','capital','loan') THEN cents ELSE -cents END cash
 FROM ledger;
CREATE VIEW monthly AS SELECT business,substr(day,1,7) period,sum(revenue) revenue,
 sum(expenses) expenses,sum(revenue-expenses) profit FROM fact_transactions GROUP BY business,period;
PRAGMA user_version=1;
