PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS accounts(code TEXT PRIMARY KEY,name TEXT NOT NULL,kind TEXT NOT NULL CHECK(kind IN ('Asset','Liability','Equity','Revenue','Expense')));
CREATE TABLE IF NOT EXISTS periods(code TEXT PRIMARY KEY,closed INTEGER NOT NULL DEFAULT 0 CHECK(closed IN(0,1)));
CREATE TABLE IF NOT EXISTS journals(id INTEGER PRIMARY KEY,posting_date TEXT NOT NULL,period TEXT NOT NULL REFERENCES periods(code),description TEXT NOT NULL,reversal_of INTEGER UNIQUE REFERENCES journals(id),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS lines(id INTEGER PRIMARY KEY,journal_id INTEGER NOT NULL REFERENCES journals(id),account TEXT NOT NULL REFERENCES accounts(code),debit INTEGER NOT NULL CHECK(debit>=0),credit INTEGER NOT NULL CHECK(credit>=0),CHECK((debit>0 AND credit=0) OR (credit>0 AND debit=0)));
CREATE INDEX IF NOT EXISTS lines_account ON lines(account,journal_id);
CREATE VIEW IF NOT EXISTS general_ledger AS SELECT j.id AS journal_id,j.posting_date,j.period,j.description,l.account,l.debit,l.credit FROM journals j JOIN lines l ON l.journal_id=j.id;
INSERT OR IGNORE INTO accounts VALUES ('1000','Cash','Asset'),('1100','Accounts receivable','Asset'),('1200','Equipment','Asset'),('2000','Accounts payable','Liability'),('3000','Share capital','Equity'),('4000','Service revenue','Revenue'),('5000','Operating expenses','Expense'),('5100','Depreciation expense','Expense');
