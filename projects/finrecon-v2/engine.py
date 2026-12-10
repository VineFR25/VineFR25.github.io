"""FinRecon 2.0: deterministic matching, bounded suggestions and anomaly flags."""
import csv
import io
import re
from itertools import combinations
from collections import defaultdict

MAX_CENTS = 100_000_000_000
MAX_ROWS = 500
POOL_LIMIT = 24
SPLIT_LIMIT = 3

def cents(value):
    s = str(value).strip()
    if not re.fullmatch(r"[+-]?[0-9]{1,12}(?:\.[0-9]{1,2})?", s):
        raise ValueError("Use signed decimal amounts with at most two decimal places.")
    sign = -1 if s.startswith("-") else 1
    whole, _, frac = s.lstrip("+-").partition(".")
    n = sign * (int(whole)*100 + int(frac.ljust(2,"0")))
    if abs(n)>MAX_CENTS:
        raise ValueError("Amount exceeds demo limit.")
    return n

def parse(text, side):
    if not isinstance(text,str) or len(text)>1000000:
        raise ValueError("Input must be text of at most 1 MB.")
    lines=text.strip().splitlines()
    if not lines or [x.strip().lower() for x in lines[0].split(",")]!=["reference","currency","amount"]:
        raise ValueError(f"{side}: expected header reference,currency,amount.")
    rows=[]
    for line in lines[1:]:
        if not line.strip(): continue
        fields=[x.strip().upper() for x in line.split(",")]
        if len(fields)!=3 or not re.fullmatch(r"[A-Z0-9][A-Z0-9._/-]{0,63}",fields[0]) or not re.fullmatch(r"[A-Z]{3}",fields[1]):
            raise ValueError(f"{side}: invalid reference, currency or columns.")
        rows.append(dict(id=f"{side}-{len(rows)+1}",side=side,reference=fields[0],currency=fields[1],cents=cents(fields[2])))
        if len(rows)>MAX_ROWS: raise ValueError(f"{side}: maximum {MAX_ROWS} entries.")
    return rows

def reconcile(ar, ap, tolerance="0.01"):
    tol=cents(tolerance)
    if tol<0: raise ValueError("Tolerance cannot be negative.")
    entries=parse(ar,"AR")+parse(ap,"AP")
    keys=defaultdict(list)
    currencies=defaultdict(set)
    for e in entries:
        keys[(e["currency"],e["reference"])].append(e)
        currencies[e["reference"]].add(e["currency"])
    groups=[]
    pending=[]
    def add(es,status,extra=()):
        a=[e for e in es if e["side"]=="AR"]; b=[e for e in es if e["side"]=="AP"]
        av=sum(e["cents"] for e in a); bv=sum(e["cents"] for e in b)
        flags=set(extra)
        if len({(e["side"],e["reference"],e["cents"]) for e in es})!=len(es): flags.add("Possible duplicate")
        if a and b and av*bv<0: flags.add("Opposite signs")
        if any(len(currencies[e["reference"]])>1 for e in es): flags.add("Currency conflict")
        if any(abs(e["cents"])>=10_000_000 for e in es): flags.add("Large amount (>=100k units)")
        if status=="Matched" and flags.intersection({"Possible duplicate","Currency conflict","Opposite signs"}): status="Review"
        groups.append(dict(currency=es[0]["currency"],status=status,ar_cents=av,ap_cents=bv,flags=sorted(flags),members=sorted(es,key=lambda e:e["id"])))
    for k, es in sorted(keys.items()):
        a=[e for e in es if e["side"]=="AR"]; b=[e for e in es if e["side"]=="AP"]
        if a and b:
            av=sum(e["cents"] for e in a);bv=sum(e["cents"] for e in b)
            add(es,"Matched" if abs(av-bv)<=tol else "Amount mismatch", ["Multiple postings"] if len(es)>2 else [])
        elif len(es)==1: pending.extend(es)
        else: add(es,"Missing counterpart",["Multiple postings"])
    # Only unpaired singleton references; no cross-currency or zero/sign-opposite suggestions.
    # Candidate selection is deliberately conservative: any overlapping candidate is ambiguous.
    candidates={}
    for cur in sorted({e["currency"] for e in pending}):
        pool=[e for e in pending if e["currency"]==cur]
        for side in ("AR","AP"):
            left=[e for e in pool if e["side"]==side]
            right=[e for e in pool if e["side"]!=side]
            if len(pool)>POOL_LIMIT: continue
            for e in left:
                if not e["cents"] or len(currencies[e["reference"]])>1: continue
                eligible=[x for x in right if len(currencies[x["reference"]])==1 and x["cents"]*e["cents"]>0 and abs(x["cents"])<=abs(e["cents"])+tol]
                for n in range(1,min(SPLIT_LIMIT,len(eligible))+1):
                    for combo in combinations(eligible,n):
                        if abs(e["cents"]-sum(x["cents"] for x in combo))<=tol:
                            es=[e,*combo]; key=tuple(sorted(x["id"] for x in es));candidates[key]=es
    counts=defaultdict(int)
    for key in candidates:
        for i in key: counts[i]+=1
    used=set()
    for key,es in sorted(candidates.items()):
        if all(counts[i]==1 for i in key):
            add(es,"Suggested match",["Alternative reference" if len(es)==2 else "Split match (1:N)"]);used.update(key)
    for e in pending:
        if e["id"] not in used:
            flags=[]
            if counts[e["id"]]: flags.append("Ambiguous match")
            if sum(x["currency"]==e["currency"] for x in pending)>POOL_LIMIT: flags.append("Suggestion pool exceeds 24 entries")
            add([e],"Missing counterpart",flags)
    groups.sort(key=lambda g:(g["currency"],g["members"][0]["reference"],g["members"][0]["id"]))
    for i,g in enumerate(groups,1): g["group_no"]=i
    return groups

def dashboard(groups):
    out={}
    for g in groups:
        c=out.setdefault(g["currency"],dict(groups=0,matched=0,net_cents=0,gross_cents=0))
        c["groups"]+=1;c["matched"]+=g["status"]=="Matched"
        diff=g["ar_cents"]-g["ap_cents"];c["net_cents"]+=diff;c["gross_cents"]+=abs(diff)
    return out
