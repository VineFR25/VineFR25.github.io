PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS companies(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, side TEXT CHECK(side IN ('AR','AP')));
CREATE TABLE IF NOT EXISTS periods(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS runs(
 id TEXT PRIMARY KEY, period_id INTEGER NOT NULL REFERENCES periods(id),
 ar_company_id INTEGER NOT NULL REFERENCES companies(id), ap_company_id INTEGER NOT NULL REFERENCES companies(id),
 tolerance_cents INTEGER NOT NULL CHECK(tolerance_cents>=0), state TEXT NOT NULL CHECK(state IN ('Open','Investigating','Pending approval','Approved','Closed')),
 created_at TEXT NOT NULL, CHECK(ar_company_id<>ap_company_id)
);
CREATE TABLE IF NOT EXISTS entries(
 id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), line_id TEXT NOT NULL,
 company_id INTEGER NOT NULL REFERENCES companies(id), account_id INTEGER NOT NULL REFERENCES accounts(id),
 side TEXT NOT NULL CHECK(side IN ('AR','AP')), reference TEXT NOT NULL, currency TEXT NOT NULL,
 cents INTEGER NOT NULL, UNIQUE(run_id,line_id)
);
CREATE INDEX IF NOT EXISTS entries_match ON entries(run_id,currency,reference,side);
CREATE TABLE IF NOT EXISTS match_groups(
 id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), group_no INTEGER NOT NULL,
 currency TEXT NOT NULL, status TEXT NOT NULL, ar_cents INTEGER NOT NULL, ap_cents INTEGER NOT NULL,
 flags TEXT NOT NULL, UNIQUE(run_id,group_no)
);
CREATE TABLE IF NOT EXISTS group_members(
 group_id INTEGER NOT NULL REFERENCES match_groups(id), entry_id INTEGER NOT NULL UNIQUE REFERENCES entries(id),
 PRIMARY KEY(group_id,entry_id)
);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), previous_state TEXT,
 new_state TEXT NOT NULL, actor TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_run ON events(run_id,id);
CREATE VIEW IF NOT EXISTS exposure_by_currency AS
SELECT run_id,currency,COUNT(*) AS groups,
 SUM(CASE WHEN status='Matched' THEN 1 ELSE 0 END) AS matched,
 SUM(ar_cents-ap_cents) AS net_cents,
 SUM(ABS(ar_cents-ap_cents)) AS gross_cents
FROM match_groups GROUP BY run_id,currency;
INSERT OR IGNORE INTO companies(code,name) VALUES ('ALPHA','Alpha Services Ltd'),('BETA','Beta Marine Ltd'),('GAMMA','Gamma Operations Ltd');
INSERT OR IGNORE INTO accounts(code,name,side) VALUES ('130100','Intercompany receivables','AR'),('230100','Intercompany payables','AP');
