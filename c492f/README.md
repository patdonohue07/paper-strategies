# C492F: accruals forward log

Forward paper log of the C492 S1 lead (research_lab reports/c492): each month-end, rank S&P 500 non-financial, non-real-estate
names by accruals ((TTM net income - TTM operating cash flow) / average assets, SEC XBRL facts filed before the month-end),
long the lowest fifth, short the highest, hold one month. Net of 10 bp x turnover per leg and 0.5%/yr borrow.

- Research: holdout 2021-26 +5.8%/yr long-short, t 1.29 (passed the frozen rule; evidence weak).
- Code reproduces the research picks exactly (checked on 2024-06-28 and 2026-10-30).
- Runs weekdays 18:30 ET; does work only after a month completes (first decision 2026-12-31, first return ~early Feb 2027).
- Constituents are today's list at run time (small survivorship effect, disclosed). Paper only: no keys, no orders.
- Verdict rules: research_lab claude/c492f-preregistration.md.
