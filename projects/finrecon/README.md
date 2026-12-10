# FinRecon — Intercompany Reconciliation System

A portfolio prototype combining accounting controls, Python, SQL and a browser interface. All sample data is synthetic.

## Run locally (Python 3.10+, no external packages)

From the repository root:

```bash
python projects/finrecon/server.py
```

Open http://127.0.0.1:8000/projects/finrecon.html and choose **Python + SQLite API**. The public GitHub Pages version uses a separate JavaScript implementation of the same business rules because Pages is static hosting.

CLI:

```bash
cd projects/finrecon
python reconcile.py sample_ar.csv sample_ap.csv --tolerance 0.01 --output results.csv
python -m unittest -v
```

## Architecture

Browser form -> POST /api/reconcile -> Python validation -> parameterized SQLite inserts -> SQL aggregation view -> classification -> JSON response -> browser table / CSV export.

The database is in memory per run; it is not a persistent ledger. No authentication, production deployment, user management, audit log or ERP integration is included.

## Data contract and rules

CSV header: reference,currency,amount. Reference is a document key (letters, digits, periods, underscores, slash and hyphen), currency is a three-letter code, amount is signed decimal with up to two decimal places. AR and AP must use the same comparison sign convention; normalize opposite ledger signs before import. No exchange rate conversion. Maximum 5,000 rows per side and 1 billion currency units per row. Matching uses normalized reference + currency. Amounts are stored as integer cents. Output difference is AR minus AP. Tolerance applies in currency units.

Status priority: missing side; review multiple entries; amount mismatch; matched. Multiple lines are review flags, not proof of a duplicate; legitimate split postings may need manual confirmation. Currency totals are never combined. A zero net difference is not proof that all transactions are matched.

## Files

- reconcile.py: Python validation, CLI and SQL-backed matching.
- schema.sql: relational table, index, aggregation view.
- server.py: local HTTP JSON API.
- test_reconcile.py: unit tests covering matching, missing entries, duplicate review, precision, currency isolation and input validation.
- sample_ar.csv / sample_ap.csv: synthetic fixtures.
- ../finrecon.html: interface and client-side demo.

## Future roadmap

Persistent reconciliation runs, entity/counterparty dimensions, transaction-level matching, many-to-many allocation, exception workflow, authentication and deployment to a Python-capable host. This is an educational MVP, not a production accounting control.
