# FinRecon 2.0 — Professional reconciliation workspace

Public static demonstration: ../finrecon-v2.html. Original MVP: ../finrecon.html.

## Run locally
From repository root: `python projects/finrecon-v2/server.py`. Open http://127.0.0.1:8000/projects/finrecon-v2.html and select Python + SQLite. Database defaults to ~/.finrecon-v2.sqlite3 (outside the served repository). Optional --db argument. No third-party packages. Python 3.10+.

Tests: `cd projects/finrecon-v2 && python -m unittest -v`.

## Features and limits
- Dashboard: matched groups, exceptions, flagged groups, net and gross absolute differences per currency; never sum currencies.
- Exact reference/currency aggregation plus unique 1:1 or 1:2/1:3 suggestions on unmatched singleton lines. Candidate overlaps remain unresolved. Search limited to 24 unmatched entries per currency; suggestions are not approved matches.
- Normalized persistent SQLite companies, accounts, periods, runs, entries, groups, group memberships and events. Accounts seeded for AR/AP. Public browser mode stores demo runs in localStorage, not SQL.
- Run-level review workflow Open → Investigating → Pending approval → Approved → Closed. Actor/note required and event history; no authenticated identities, segregation of duties or per-item approval. Closing documents a review, not proof all exceptions were resolved.
- Rule-based alerts: repeated side/reference/amount, opposite signs, currency conflict, ambiguous matches, amounts >=100k units. Threshold is illustrative, not machine learning.
- Export CSV and print-ready report (browser Save as PDF). Real XLSX with four sheets through local API. No automatic PDF generator.
- Synthetic data only. Local server is bound to loopback; do not expose to internet. No authentication, encryption at rest, production audit guarantees, ERP connectors, or automated journal postings.

Input: unquoted CSV reference,currency,amount; same sign convention both sides, max 500 lines each; signed integer cents and no currency conversion. Exact group status can be Matched despite nonzero difference within tolerance; gross difference includes all groups. Historical runs are separate snapshots, not additive period totals. Browser mode stores synthetic inputs and review notes locally; no external requests except local API when selected. Do not enter confidential data.
