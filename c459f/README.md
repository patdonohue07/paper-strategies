# C459F: forward paper test of the C459 late-day dry rule on Kalshi daily rain markets

- **What it tests:** research_lab C459 studied Kalshi's KXRAIN markets (one per city per day, 39 cities). They settle YES if the
  city's NWS daily climate report shows more than 0 inches; a trace counts as 0.
  - C459's preregistered trace rule failed.
  - Its preregistered secondary passed strongly in the backtest (Jul 15–Nov 29, 2026): at 9 PM local standard time, with the
    station dry so far, buy NO at 1 − YES bid. That made +2.46¢ per contract after fees, t 3.51, over 490 trades on 127 days.
  - It was weaker in Oct–Nov (about +1¢), and the backtest could not see order-book depth. This job runs the frozen rule on live
    data.
- **Log only:** no orders, no account, no keys.
  - Prices come from Kalshi's public order books.
  - Station data are the routine hourly METARs from the Iowa Environmental Mesonet (the C459 source). One request per run for the
    due stations; robots allow /cgi-bin/request/.
- **Prereg and scorer:** research_lab `claude/c459f-preregistration.md` and `code/c459f_score.py`, both hashed before launch with
  this logger and the workflow.
  - `code/c459f_check.py` showed the logger reproduces C459 exactly on the backtest data: market parsing, 10,974 station states,
    and the same 1,047 / 802 / 490 trades at 3 PM / 6 PM / 9 PM.

## Protocol
- **Checkpoints:** for each city and climate day, P0 + 15, 18 and 21 h, where P0 is midnight local standard time. The 21 h
  checkpoint is the primary rule; 15 h and 18 h are secondaries.
- **Schedule:** `ci/scheduler.py` starts `.github/workflows/c459f-rain.yml` hourly at :11 ET.
  - The first run within 90 minutes after a checkpoint processes it.
  - A checkpoint no run reached in time goes to `missed.jsonl`.
- **At each checkpoint:**
  - Read the station's METARs since P0 and compute C459's state. MEAS: hourly precipitation sums to 0.01 in or more. TRACE: any
    hour logged a trace. DRY: neither.
  - Read the city's live order book.
- **Paper trade:** if the state is DRY and 0 < YES bid < 1, buy NO at 1 − bid.
  - 10 contracts, Kalshi's quadratic taker fee with multiplier 1 (frozen), held to settlement.
  - Also logs the contracts resting at that bid and the next levels (capacity).
- **No trade, logged with a reason:** no market that day, no METAR in the window, latest METAR older than 2 h, no order book.
- **After a climate day ends:** Kalshi's result for every logged city, the METAR end-of-day state, and the paper P&L.
- **Test window:** climate days from 2026-12-02 through 2027-01-31. Dec 1 is a shakedown day, scored separately.
  - PASS: at least 100 trades on at least 30 days, mean > 0 and t ≥ 1.65 clustered by date.
  - Too few: rerun once through 2027-03-31.
  - New checkpoints stop 2027-03-31.

## State (branch `state-c459f`)
- `checkpoints/YYYY-MM.jsonl`: one record per city and checkpoint (state, METAR counts and age, order book, trade, skip reason, lag).
- `missed.jsonl`, `settlements.jsonl`, `state.json` (launch time), `status.json`, `logs/YYYY-MM.log`.

## Scoring
`git fetch origin state-c459f`, extract it to a folder, then run `python3 -I code/c459f_score.py DIR LABEL` in research_lab.
