"""Persistent SQLite repository and explicit run-level review workflow."""
import json
import re
import sqlite3
import uuid
from datetime import datetime,timezone
from pathlib import Path
from engine import cents,reconcile

HERE=Path(__file__).resolve().parent
TRANSITIONS={"Open":"Investigating","Investigating":"Pending approval","Pending approval":"Approved","Approved":"Closed"}
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def connect(path):
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript((HERE/"schema.sql").read_text(encoding="utf-8"))
    return db
def create_run(db,p):
    ar=p.get("ar_company");ap=p.get("ap_company");period=p.get("period")
    if ar==ap or ar not in ("ALPHA","BETA","GAMMA") or ap not in ("ALPHA","BETA","GAMMA"):
        raise ValueError("Choose two distinct entities.")
    if not isinstance(period,str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])",period):
        raise ValueError("Period must be YYYY-MM.")
    tol=p.get("tolerance","0.01")
    groups=reconcile(p.get("ar"),p.get("ap"),tol)
    if not groups: raise ValueError("At least one posting is required.")
    run_id=uuid.uuid4().hex; timestamp=now()
    with db:
        db.execute("INSERT OR IGNORE INTO periods(code) VALUES(?)",(period,))
        pid=db.execute("SELECT id FROM periods WHERE code=?",(period,)).fetchone()[0]
        companies={row["code"]:row["id"] for row in db.execute("SELECT * FROM companies")}
        accounts={row["side"]:row["id"] for row in db.execute("SELECT * FROM accounts")}
        db.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?)",(run_id,pid,companies[ar],companies[ap],cents(tol),"Open",timestamp))
        for g in groups:
            gid=db.execute("INSERT INTO match_groups(run_id,group_no,currency,status,ar_cents,ap_cents,flags) VALUES(?,?,?,?,?,?,?)",(run_id,g["group_no"],g["currency"],g["status"],g["ar_cents"],g["ap_cents"],json.dumps(g["flags"]))).lastrowid
            for e in g["members"]:
                eid=db.execute("INSERT INTO entries(run_id,line_id,company_id,account_id,side,reference,currency,cents) VALUES(?,?,?,?,?,?,?,?)",(run_id,e["id"],companies[ar if e["side"]=="AR" else ap],accounts[e["side"]],e["side"],e["reference"],e["currency"],e["cents"])).lastrowid
                db.execute("INSERT INTO group_members VALUES(?,?)",(gid,eid))
        db.execute("INSERT INTO events(run_id,previous_state,new_state,actor,note,created_at) VALUES(?,?,?,?,?,?)",(run_id,None,"Open","System","Run created",timestamp))
    return get_run(db,run_id)
RUN_SELECT="""SELECT r.id,r.state,r.tolerance_cents,r.created_at,p.code AS period,a.code AS ar_company,b.code AS ap_company
FROM runs r JOIN periods p ON p.id=r.period_id JOIN companies a ON a.id=r.ar_company_id JOIN companies b ON b.id=r.ap_company_id"""
def list_runs(db):
    return [dict(row) for row in db.execute(RUN_SELECT+" ORDER BY r.created_at DESC,r.id DESC LIMIT 100")]
def get_run(db,run_id):
    row=db.execute(RUN_SELECT+" WHERE r.id=?",(run_id,)).fetchone()
    if row is None: raise ValueError("Run not found.")
    result=dict(row); result["groups"]=[]
    for g in db.execute("SELECT * FROM match_groups WHERE run_id=? ORDER BY group_no",(run_id,)):
        group={k:g[k] for k in ("group_no","currency","status","ar_cents","ap_cents")}
        group["flags"]=json.loads(g["flags"])
        group["members"]=[dict(x) for x in db.execute("SELECT e.line_id AS id,e.side,e.reference,e.currency,e.cents FROM entries e JOIN group_members m ON m.entry_id=e.id WHERE m.group_id=? ORDER BY e.line_id",(g["id"],))]
        result["groups"].append(group)
    result["events"]=[dict(x) for x in db.execute("SELECT previous_state,new_state,actor,note,created_at FROM events WHERE run_id=? ORDER BY id",(run_id,))]
    return result
def advance(db,run_id,p):
    actor=p.get("actor","");note=p.get("note","")
    if not isinstance(actor,str) or not isinstance(note,str): raise ValueError("Actor and note must be text.")
    actor=actor.strip();note=note.strip()
    if any(ord(c)<32 and c not in "\t\n\r" for c in actor+note): raise ValueError("Invalid control character.")
    expected=p.get("expected_state")
    if not actor or len(actor)>80 or not note or len(note)>1000:
        raise ValueError("Actor and review note are required (80/1000 characters).")
    with db:
        db.execute("BEGIN IMMEDIATE")
        run=get_run(db,run_id); state=run["state"];target=TRANSITIONS.get(state)
        if expected!=state or not target: raise ValueError("State changed or run is already closed. Reload.")
        db.execute("UPDATE runs SET state=? WHERE id=?",(target,run_id))
        db.execute("INSERT INTO events(run_id,previous_state,new_state,actor,note,created_at) VALUES(?,?,?,?,?,?)",(run_id,state,target,actor,note,now()))
    return get_run(db,run_id)
