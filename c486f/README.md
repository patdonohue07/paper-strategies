# C486F: three-down S&P dips under an inverted VIX curve (forward log)

Logs every three-down day (close below each of the prior three) on ^GSPC (primary), ^NDX and ^RUT from 2026-12-18, with the
VIX / VIX3M ratio at that close, and the next session's return minus 1 bp. Inverted = ratio >= 1.0 (frozen).
Research: research_lab reports/c486 (T1). 2015-26 backtest: inverted dips +56.6 bp next day vs +14.5 bp otherwise (n 261, 53
inverted, permutation p 0.030); this failed the slate's multiple-test correction, so this log is the confirmation.
About 5 inverted dips a year, so it takes years. Log only: no orders. Public Yahoo data. Weekdays 17:45 ET, state on state-c486f.
`python3 c486f/logger.py --selftest` checks the rule, the outcome arithmetic and idempotence. Backfilled through the same code
over 2015-01..2026-10 it reproduces the research numbers exactly (261 / 53 / +56.6 / +14.5).
