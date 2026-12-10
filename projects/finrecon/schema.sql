CREATE TABLE entries (
    id INTEGER PRIMARY KEY,
    side TEXT NOT NULL CHECK(side IN ('AR','AP')),
    reference TEXT NOT NULL,
    currency TEXT NOT NULL,
    cents INTEGER NOT NULL
);
CREATE INDEX idx_entries_key ON entries(reference, currency, side);

CREATE VIEW reconciliation AS
WITH grouped AS (
    SELECT reference, currency,
           SUM(CASE WHEN side='AR' THEN cents ELSE 0 END) AS ar_cents,
           SUM(CASE WHEN side='AP' THEN cents ELSE 0 END) AS ap_cents,
           SUM(CASE WHEN side='AR' THEN 1 ELSE 0 END) AS ar_count,
           SUM(CASE WHEN side='AP' THEN 1 ELSE 0 END) AS ap_count
    FROM entries GROUP BY reference, currency
)
SELECT *, ar_cents-ap_cents AS difference_cents FROM grouped;
