"""FinRecon: deterministic intercompany matching using Python and SQLite."""
import argparse
import csv
import io
import json
import re
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = ["reference", "currency", "amount"]
MAX_ROWS = 5000
MAX_CENTS = 100_000_000_000

def amount_to_cents(value):
    value = str(value).strip()
    if not re.fullmatch(r"[+-]?\d{1,12}(?:\.\d{1,2})?", value):
        raise ValueError("Amount must be a decimal with at most two fractional digits.")
    try:
        cents = int(Decimal(value) * 100)
    except InvalidOperation as exc:
        raise ValueError("Invalid amount.") from exc
    if abs(cents) > MAX_CENTS:
        raise ValueError("Amount exceeds demo limit.")
    return cents

def parse_csv(content, side):
    if not isinstance(content, str) or len(content) > 1_000_000:
        raise ValueError("CSV must be text of at most 1 MB.")
    reader = csv.reader(io.StringIO(content.strip()), strict=True)
    header = next(reader, [])
    if [x.strip().lower() for x in header] != HEADER:
        raise ValueError(f"{side}: expected header reference,currency,amount")
    entries = []
    for n, row in enumerate(reader, 2):
        if not row or not any(x.strip() for x in row):
            continue
        if len(row) != 3:
            raise ValueError(f"{side}, row {n}: expected three columns.")
        ref, cur, amount = (v.strip().upper() for v in row)
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9._/-]{0,63}", ref):
            raise ValueError(f"{side}, row {n}: invalid reference.")
        if not re.fullmatch(r"[A-Z]{3}", cur):
            raise ValueError(f"{side}, row {n}: invalid currency.")
        entries.append((side, ref, cur, amount_to_cents(amount)))
        if len(entries) > MAX_ROWS:
            raise ValueError(f"{side}: maximum {MAX_ROWS} entries.")
    return entries

def reconcile(ar_csv, ap_csv, tolerance="0.00"):
    limit = amount_to_cents(tolerance)
    if limit < 0:
        raise ValueError("Tolerance cannot be negative.")
    entries = parse_csv(ar_csv, "AR") + parse_csv(ap_csv, "AP")
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
        db.executemany("INSERT INTO entries(side,reference,currency,cents) VALUES (?,?,?,?)", entries)
        rows = []
        for record in db.execute("SELECT * FROM reconciliation ORDER BY currency, reference"):
            row = dict(record)
            if not row["ar_count"] or not row["ap_count"]:
                status = "Missing counterpart"
            elif row["ar_count"] > 1 or row["ap_count"] > 1:
                status = "Review duplicates"
            elif abs(row["difference_cents"]) > limit:
                status = "Amount mismatch"
            else:
                status = "Matched"
            row["status"] = status
            row["multiple_entries"] = row["ar_count"] > 1 or row["ap_count"] > 1
            rows.append(row)
    return rows

def export_csv(rows, destination):
    fields = ["reference", "currency", "ar_cents", "ap_cents", "difference_cents", "ar_count", "ap_count", "status", "multiple_entries"]
    with open(destination, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ar", type=Path)
    parser.add_argument("ap", type=Path)
    parser.add_argument("--tolerance", default="0.00")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        rows = reconcile(args.ar.read_text(encoding="utf-8-sig"), args.ap.read_text(encoding="utf-8-sig"), args.tolerance)
        if args.output:
            export_csv(rows, args.output)
        print(json.dumps(rows, indent=2))
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
