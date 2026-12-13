# C470F: price every new Kalshi price-linked series in its first 14 days (forward paper test)

Prereg: research_lab claude/c470f-preregistration.md (sha 8f19dd4c…, addendum 1 9439485c…). Scorer: research_lab code/c470f_score.py
(sha 99430de1…). Why: C469 found Kalshi's Dutch TTF series centred on the EUR price while settling in USD for its first week (+55c per
trade); C267 skipped it as a "reference mismatch". Public data only (Kalshi, Yahoo): no keys, no orders.

- Every 2 hours at :40 ET. The first run records the known series. Later runs track any new series in Crypto / Financials / Commodities
  / Economics for 14 days.
- Each tracked series is priced from Yahoo:
  - the underlying is mapped from the ticker, title and rules;
  - non-USD quotes are converted to USD when the rules settle in USD;
  - Student-t digitals, or driftless barriers for "at any point" contracts;
  - EWMA vol x 1.2, or implied vol x 0.7 for equity indexes;
  - 1% reference allowance.
- Every open market's live book and P(YES) go to snapshots/<YYYY-MM>.jsonl; unpriceable series are logged with p = null.
- **Addendum 2 (2026-12-13, bug fix):** 16 monthly metal and energy series ("any one-minute closing price" above / below a level) were priced as
  end-of-month digitals until this fix; they are one-touch contracts. The scorer recomputes their earlier P from the stored inputs, and scores a market
  only after its full term, because touched markets settle early.
  Decision moved from 2026-12-29 to 2027-01-02, after those series expire (approved by Pat 2026-12-13).
- PASS (theta 5c) needs: >= 60 settled trades from >= 5 series, t >= 2 by series and above a random-side null, both halves positive,
  model Brier < mid.
