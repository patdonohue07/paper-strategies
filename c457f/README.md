# C457F: forward paper test of the C457 Truth Social post-count model

- **What it tests:** research_lab C457 priced Kalshi's Trump Truth Social post-count brackets with a negative-binomial count model.
  - The markets are KXTRUTHSOCIAL (weekly, Sunday–Saturday ET, brackets of 20) and KXTRUTHSOCIALD (daily, brackets of 5).
  - The backtest passed its preregistered bar: +4.8¢ per contract after fees, t 3.28, 555 trades in 92 events.
  - This job runs the same frozen model and trade rule on live data.
- **Log only:** no orders, no account, no keys.
  - Prices come from Kalshi's public order books.
  - Post times come from www.trumpstruth.org (robots allow all; 3 s between pages; same parser as C457).
- **Prereg and scorer:** research_lab `claude/c457f-preregistration.md` and `code/c457f_score.py`. Both were hashed before launch,
  with this logger and the seed file.

## Protocol
- **Checkpoints, as in C457:** each event's start plus every 6 h (weekly) or 2 h (daily), counted from when the event's markets
  open.
- **Schedule:** `ci/scheduler.py` starts `.github/workflows/c457f-truth.yml` hourly at :01 ET.
  - The first run within 90 minutes after a checkpoint processes it.
  - A checkpoint no run reached in time goes to `missed.jsonl`.
- **At each checkpoint:**
  - Refresh the post archive and count the posts so far.
  - Fit the remaining count on the same window in the trailing 13 weeks (weekly) or 91 days (daily): negative binomial when the
    counts are overdispersed, else Poisson.
  - Price every open bracket and read its live order book.
- **Paper trades:**
  - YES at the ask if model − ask − fee ≥ 5¢; NO at 1 − bid if bid − model − fee ≥ 5¢.
  - The first signal per market and side only; 10 contracts, held to settlement.
  - Kalshi's quadratic taker fee with multiplier 1, frozen.
  - Each trade also logs the top-of-book size and its **capacity**: contracts on the book at prices that still clear 5¢.
- **Settlement:** after an event ends, Kalshi's results and the archive's own count for the period.
- **Test window:** events that start on or after 2026-12-01 00:00 ET and end by 2027-01-31 00:00 ET.
  - **PASS:** mean P&L per contract above 0 with t ≥ 1.65, clustered by event.
  - **INCONCLUSIVE:** fewer than 100 trades or 30 events; the same test is then rerun once on events ending by 2027-03-31.
  - **FAIL:** otherwise.
- **End:** new checkpoints stop on 2027-03-31; settlements continue until every logged event has settled. Review: 2027-02-02.

## State (branch `state-c457f`)
| File | What it holds |
|---|---|
| `posts.jsonl` | Post ids and times, seeded from the research archive (`seed_posts.jsonl`, 3,236 posts from 2026-08-01) and extended live; `seen` is when this job first saw a post |
| `checkpoints/YYYY-MM.jsonl` | One record per processed checkpoint: count, trailing counts, fit, every bracket's model price and order book (top 10 levels a side), and the paper trades |
| `missed.jsonl` | Checkpoints no run processed in time |
| `settlements.jsonl` | Results, archive count against the winning bracket, and paper P&L per trade |
| `status.json` | Running summary |
| `logs/` | One line per action |

## Checks before launch (research_lab `code/c457f_check.py`, `reports/c457f/checks.json`)
- **Model:** this logger's fit and bracket prices against the C457 backtest on all 14,795 rows (1,705 checkpoints). Max
  difference 3×10⁻¹⁴.
- **Trade rule:** the same 555 trades at the same prices; mean +4.80¢.
- **Count distribution:** the pure-Python Poisson / negative-binomial CDF against scipy at 683 points. Max difference 3×10⁻¹².
- **Parser:** all 109 saved research pages rebuild the C457 archive exactly (10,562 posts, ids, times, ReTruth flags).
- **Periods and brackets:** the same as research on all 908 probe markets.
- **Seed:** identical to the archive from 2026-08-01.
- **Self-test:** `python3 c457f/logger.py --selftest` runs before every job.
- **Live dry runs (2026-11-30):**
  - the 20:00 ET daily checkpoint priced 8 brackets (model prices sum to 1.000) and read all 8 books;
  - an immediate rerun did nothing;
  - a scratch settlement of the 11-29 daily event found the archive's 11 posts inside Roll Call's 10–14 bracket;
  - missed checkpoints were flagged as designed.

## Differences from the backtest (disclosed, not tuned)
- **Decision time and data:**
  - Decisions happen when the run starts, usually 1–3 minutes after the checkpoint.
  - The count uses the posts the archive shows at that moment, and the price is the live book at that moment.
  - The backtest used the final archive and hourly candle closes.
- **Thin books:** capacity is logged so the 10-contract assumption can be checked. Paper P&L still assumes 10 contracts at the
  logged price.
- **Liquidity incentive:** Kalshi's liquidity incentive on the weekly series may end during the window. Paid makers are one likely
  reason the mispricing has lasted.

Research only, not advice.
