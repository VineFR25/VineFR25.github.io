"""FinLedger: single-entity USD double-entry ledger, integer cents, SQLite."""
import sqlite3
import re
from datetime import date
from pathlib import Path

HERE=Path(__file__).resolve().parent
def connect(path):
    db=sqlite3.connect(path,timeout=10);db.row_factory=sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript((HERE/"schema.sql").read_text(encoding="utf-8"))
    return db

def cents(value):
    s=str(value).strip()
    if not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,2})?",s): raise ValueError("Use nonnegative decimal amounts (max two decimals).")
    a,_,b=s.partition(".")
    n=int(a)*100+int(b.ljust(2,"0"))
    if n>100_000_000_000: raise ValueError("Amount exceeds demo limit.")
    return n

def validate_date(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value): raise ValueError("Date must be YYYY-MM-DD.")
    try: return date.fromisoformat(value).isoformat()
    except ValueError as e: raise ValueError("Invalid calendar date.") from e

def valid_period(period):
    if not isinstance(period,str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])",period) or period[:4]=="0000": raise ValueError("Period must be YYYY-MM.")
    return period

def prepare(db,p):
    day=validate_date(p.get("date"));desc=p.get("description")
    if not isinstance(desc,str) or not desc.strip() or len(desc.strip())>250: raise ValueError("Description required (max 250 characters).")
    raw=p.get("lines")
    if not isinstance(raw,list) or not 2<=len(raw)<=50: raise ValueError("Journal requires 2–50 lines.")
    accounts={x[0] for x in db.execute("SELECT code FROM accounts")}
    lines=[]
    for row in raw:
        if not isinstance(row,dict) or row.get("account") not in accounts: raise ValueError("Unknown account.")
        d,c=cents(row.get("debit","0")),cents(row.get("credit","0"))
        if (d>0)==(c>0): raise ValueError("Each line needs exactly one positive debit or credit.")
        lines.append((row["account"],d,c))
    if sum(x[1] for x in lines)!=sum(x[2] for x in lines): raise ValueError("Journal is not balanced.")
    return day,desc.strip(),lines

def insert(db,day,desc,lines,reversal_of=None):
    period=day[:7]
    db.execute("INSERT OR IGNORE INTO periods(code) VALUES(?)",(period,))
    if db.execute("SELECT closed FROM periods WHERE code=?",(period,)).fetchone()[0]: raise ValueError("Posting period is closed.")
    jid=db.execute("INSERT INTO journals(posting_date,period,description,reversal_of) VALUES(?,?,?,?)",(day,period,desc,reversal_of)).lastrowid
    db.executemany("INSERT INTO lines(journal_id,account,debit,credit) VALUES(?,?,?,?)",[(jid,*x) for x in lines])
    return jid

def post(db,p):
    with db:
        db.execute("BEGIN IMMEDIATE")
        day,desc,lines=prepare(db,p)
        return insert(db,day,desc,lines)

def reverse(db,jid,p):
    day=validate_date(p.get("date"))
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT * FROM journals WHERE id=?",(jid,)).fetchone()
        if not row or row["reversal_of"] is not None or db.execute("SELECT 1 FROM journals WHERE reversal_of=?",(jid,)).fetchone(): raise ValueError("Journal unavailable for reversal.")
        if day<row["posting_date"]: raise ValueError("Reversal date cannot precede original posting.")
        lines=[(x["account"],x["credit"],x["debit"]) for x in db.execute("SELECT * FROM lines WHERE journal_id=? ORDER BY id",(jid,))]
        return insert(db,day,"Reversal of journal "+str(jid),lines,jid)

def close(db,period):
    period=valid_period(period)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT OR IGNORE INTO periods(code) VALUES(?)",(period,))
        db.execute("UPDATE periods SET closed=1 WHERE code=?",(period,))

def state(db):
    out={"accounts":[dict(x) for x in db.execute("SELECT * FROM accounts ORDER BY code")],"periods":[dict(x) for x in db.execute("SELECT * FROM periods ORDER BY code")],"journals":[]}
    for x in db.execute("SELECT * FROM journals ORDER BY posting_date,id"):
        j=dict(x);j["lines"]=[dict(l) for l in db.execute("SELECT account,debit,credit FROM lines WHERE journal_id=? ORDER BY id",(x["id"],))];out["journals"].append(j)
    return out

def trial_balance(db,through):
    through=valid_period(through)
    return [dict(x) for x in db.execute("""SELECT a.code,a.name,a.kind,COALESCE(SUM(CASE WHEN j.period<=? THEN l.debit ELSE 0 END),0) AS debit,COALESCE(SUM(CASE WHEN j.period<=? THEN l.credit ELSE 0 END),0) AS credit
    FROM accounts a LEFT JOIN lines l ON a.code=l.account LEFT JOIN journals j ON j.id=l.journal_id GROUP BY a.code,a.name,a.kind ORDER BY a.code""",(through,through))]
