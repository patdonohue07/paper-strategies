# C468F: Zillow pricing model vs Kalshi city home-value ladders (forward paper test)

Prereg: research_lab claude/c468f-preregistration.md (sha 74ee767f…). Background: research_lab reports/c468/README.md.
Public data only (Kalshi order books, Zillow research CSVs, Yahoo ^TNX): no keys, no orders.

- Runs 09:15 and 17:15 ET daily (ci/scheduler.py), from 2026-12-08 to 2027-07-31. State on state-c468f:
  - `model/<YYYY-MM>.json`: the M4 model per Zillow release (z0, dhat, s per city; realized whole-history rescale vs the previous
    release);
  - `snapshots/<YYYY-MM>.jsonl`: every open market's live book with P(YES), with and without the frozen season-group rescale, for
    next-month events;
  - `status.json`, `logs/`.
- Model refits happen only when Zillow's city file shows a new last month (checked by an HTTP range request).
- Scored offline by research_lab code/c468f_score.py: thetas 3 / 5 / 10c, Brier vs mid, random-side null. PASS needs >= 60 settled
  contracts in >= 3 releases (see the prereg).
