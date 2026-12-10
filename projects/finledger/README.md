# FinLedger 1.0 — General Ledger System

Single-entity, USD-only educational accounting system. Chart of accounts, balanced multi-line journal entries, immutable posting/reversal workflow, period close, GL, cumulative trial balance, P&L and balance sheet. Uses integer cents. P&L is cumulative from inception (no fiscal-year rollover or retained earnings closing entries). Browser mode uses localStorage; Python mode persists SQLite. Reports are management illustrations, not statutory statements. No authentication, tax, ERP integration, multi-currency or production controls. Synthetic data only.

Run from the repository root: `python projects/finledger/server.py` and open http://127.0.0.1:8001/projects/finledger.html. Select Python + SQLite. Database: ~/.finledger.sqlite3. Browser demo starts with synthetic journals; local database starts empty. To test: `cd projects/finledger && python -m unittest -v`. No third-party dependencies.

The database stores journals and lines transactionally. Closing a period blocks further entries or reversals posted to that period. Reversal creates a separate journal and never deletes the original. API exposes state and SQL trial balance by cutoff period. Browser reporting derives from journal lines; SQL endpoint provides independent verification.
