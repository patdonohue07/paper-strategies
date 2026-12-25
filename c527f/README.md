# C527F: forward paper log of three books of prop-firm accounts

**Paper only.** No orders, no logins, nothing is bought. Public Yahoo and Binance data.

**Question:** do these books, run by the same account rules as the simulator but on new days, land inside the range the simulator gives?

**Lists:** study C527, frozen on 24 December 2026. P is the main book. P is part of P2, and P2 is part of P3.

<!-- tables:start -->
### Dates

First day 2026-12-26 (UTC), last day 2027-12-20. Checks: day 14 is 2027-01-08, day 21 is 2027-01-15, then every 30 days from 2027-01-24.

### Books

| Book | Accounts | Fees on day one | Fees at most | Simulated, measured edge: ahead, median, mean | Simulated, no edge: ahead, median, mean |
|---|---|---|---|---|---|
| P | 6 | $3,644 | $4,977 | 72%, $7,692, $12,997 | 50%, $20, $3,144 |
| P2 | 11 | $6,444 | $9,958 | 75%, $15,291, $24,533 | 56%, $2,085, $7,209 |
| F | 34 | $21,477 | $69,190 | 80%, $69,546, $92,386 | 64%, $21,762, $36,285 |

### Accounts

| No. | Account | Strategy | Size | Asks for a payout at | Tries | List price | Sale price | Books | Haircut on payouts, measured edge / no edge |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Hyro One 200K | X | 1.33 | +1.5% | 1 | $1,299 | $1,169.10 | P | 0.61 / 0.38 |
| 2 | AquaFunded 100K | 06_oil_trend | 2 | +1.5% | 2 | $472 | $306.80 | P | 0.75 / 0.75 |
| 3 | AquaFunded 100K | 06_gas_trend | 2 | +3% | 2 | $472 | $306.80 | P | 0.80 / 0.80 |
| 4 | Aqua Elite 100K | XI | 1 | +3% | 1 | $393 | $255.45 | P | 0.86 / 0.80 |
| 5 | CFT 50K | 06_silver_trend | 3 | +3% | 2 | $389 | $311.20 | P | 0.86 / 0.86 |
| 6 | FTMO US 100K | I | 3 | +3% | 1 | $619 | $619.00 | P | 0.87 / 0.59 |
| 7 | CFT 100K | 06_gold_trend | 3 | +3% | 2 | $660 | $528.00 | P2 | 0.88 / 0.88 |
| 8 | CFT 100K | X | 2.5 | +3% | 2 | $660 | $528.00 | P2 | 0.85 / 0.88 |
| 9 | Hyro One 200K | X | 1.33 | +1.5% | 1 | $1,299 | $1,169.10 | P2 | 0.61 / 0.38 |
| 10 | AquaFunded 100K | 06_oil_trend | 2 | +1.5% | 2 | $472 | $306.80 | P2 | 0.75 / 0.75 |
| 11 | AquaFunded 100K | 06_gas_trend | 2 | +3% | 2 | $472 | $306.80 | P2 | 0.80 / 0.80 |
| 12 | AquaFunded 100K | 06_copper_trend | 2 | +3% | 2 | $472 | $306.80 | P2 | 0.70 / 0.70 |
| 13 | Aqua Elite 100K | XI | 1 | +3% | 1 | $393 | $255.45 | P2 | 0.86 / 0.80 |
| 14 | CFT 50K | 06_silver_trend | 3 | +3% | 2 | $389 | $311.20 | P2 | 0.86 / 0.86 |
| 15 | CFT 50K | 06_gas_trend | 3 | +3% | 2 | $389 | $311.20 | P2 | 0.88 / 0.88 |
| 16 | FTMO US 100K | I | 3 | +3% | 1 | $619 | $619.00 | P2 | 0.87 / 0.59 |
| 17 | FTMO US 100K | I | 3 | +3% | 1 | $619 | $619.00 | P2 | 0.87 / 0.59 |
| 18 | CFT 100K | 06_gas_trend | 3 | +3% | 4 | $660 | $528.00 | F | 0.88 / 0.88 |
| 19 | CFT 100K | XI | 2.5 | +3% | 4 | $660 | $528.00 | F | 0.85 / 0.88 |
| 20 | CFT 50K | 06_silver_trend | 3 | +3% | 4 | $389 | $311.20 | F | 0.86 / 0.86 |
| 21 | CFT 50K | 06_silver_trend | 3 | +3% | 4 | $389 | $311.20 | F | 0.86 / 0.86 |
| 22 | CFT 100K | 06_silver_trend | 3 | +3% | 4 | $660 | $528.00 | F | 0.85 / 0.85 |
| 23 | CFT 100K | 06_gas_trend | 3 | +3% | 4 | $660 | $528.00 | F | 0.88 / 0.88 |
| 24 | CFT 100K | 06_oil_trend | 3 | +3% | 4 | $660 | $528.00 | F | 0.88 / 0.88 |
| 25 | Propr 50K | 06_gold_trend | 3 | +1.5% | 4 | $495 | $346.50 | F | 0.88 / 0.88 |
| 26 | Propr 50K | 06_copper_trend | 3 | +3% | 4 | $495 | $346.50 | F | 0.82 / 0.82 |
| 27 | Propr 50K | 06_gas_trend | 2.5 | +3% | 4 | $495 | $346.50 | F | 0.88 / 0.88 |
| 28 | Propr 50K | 06_oil_trend | 2.5 | +1.5% | 4 | $495 | $346.50 | F | 0.84 / 0.84 |
| 29 | Propr 50K | X | 2.5 | +1.5% | 4 | $495 | $346.50 | F | 0.83 / 0.88 |
| 30 | Propr 50K | 06_silver_trend | 3 | +1.5% | 4 | $495 | $346.50 | F | 0.83 / 0.83 |
| 31 | Hyro One 200K | X | 1.33 | +1.5% | 1 | $1,299 | $1,169.10 | F | 0.61 / 0.38 |
| 32 | Velotrade 100K | X | 3 | +3% | 4 | $769 | $461.40 | F | 0.88 / 0.78 |
| 33 | Velotrade 100K | XI | 2.22 | +3% | 4 | $769 | $461.40 | F | 0.88 / 0.78 |
| 34 | Velotrade 100K | X | 3 | +3% | 4 | $769 | $461.40 | F | 0.88 / 0.78 |
| 35 | Velotrade 100K | X | 3 | +3% | 4 | $769 | $461.40 | F | 0.88 / 0.78 |
| 36 | FunderPro 200K | I>06_commod_trend_fair*1 | 3 | +3% | 2 | $1,565 | $1,564.55 | F | 0.80 / 0.73 |
| 37 | Aqua Elite 100K | X~06_commod_trend_fair*1 | 1 | +3% | 2 | $393 | $255.45 | F | 0.72 / 0.67 |
| 38 | AquaFunded 100K | 06_gas_trend | 2 | +3% | 4 | $472 | $306.80 | F | 0.80 / 0.80 |
| 39 | AquaFunded 100K | 06_gas_trend | 2 | +3% | 4 | $472 | $306.80 | F | 0.80 / 0.80 |
| 40 | Aqua Elite 100K | XI~06_silver_trend*1 | 1 | +3% | 2 | $393 | $255.45 | F | 0.75 / 0.69 |
| 41 | Aqua Elite 100K | X~06_gold_trend*1 | 1 | +3% | 2 | $393 | $255.45 | F | 0.82 / 0.77 |
| 42 | Aqua Elite 100K | XI~06_gold_trend*1 | 1 | +3% | 2 | $393 | $255.45 | F | 0.83 / 0.77 |
| 43 | Aqua Elite 100K | X~06_silver_trend*1 | 1 | +3% | 2 | $393 | $255.45 | F | 0.75 / 0.69 |
| 44 | Aqua Elite 100K | XI~06_commod_trend_fair*1 | 1 | +3% | 2 | $393 | $255.45 | F | 0.72 / 0.67 |
| 45 | FTMO US 200K | I>06_silver_trend*1 | 3 | +3% | 2 | $1,249 | $1,249.00 | F | 0.85 / 0.58 |
| 46 | FTMO US 100K | I~06_gold_trend*0.5 | 3 | +1.5% | 2 | $619 | $619.00 | F | 0.87 / 0.59 |
| 47 | FTMO US 100K | I~06_oil_trend*1 | 2.5 | +3% | 2 | $619 | $619.00 | F | 0.85 / 0.58 |
| 48 | Hypernova Med 50K | 06_gas_trend | 3 | +1.5% | 4 | $675 | $675.00 | F | 0.88 / 0.88 |
| 49 | Hypernova Med 50K | 06_gas_trend | 3 | +1.5% | 4 | $675 | $675.00 | F | 0.88 / 0.88 |
| 50 | Hypernova Med 50K | 06_oil_trend | 3 | +1.5% | 4 | $675 | $675.00 | F | 0.85 / 0.85 |
| 51 | Hypernova Med 50K | XI | 3 | +3% | 4 | $675 | $675.00 | F | 0.83 / 0.88 |

### Most money a firm allows one person

An account that passes while the firm's funded money is used up waits for a free place.

| Firm | Funded | In evaluations | Both together |
|---|---|---|---|
| AquaFunded | $400,000 | $800,000 | no limit |
| Crypto Fund Trader | $300,000 | $600,000 | no limit |
| FTMO US | $400,000 | $400,000 | $400,000 |
| FunderPro | $200,000 | $200,000 | $200,000 |
| Hypernova | $200,000 | $200,000 | $200,000 |
| HyroTrader | $200,000 | $400,000 | no limit |
| Propr | $300,000 | $200,000 | no limit |
| Velotrade | $200,000 | $400,000 | no limit |

### Plan rules used

| Account | Targets | Loss limit | Firm's daily limit, counted from | The program closes the day at | First payout, next ones | Share paid out | Other rules |
|---|---|---|---|---|---|---|---|
| Hyro One 200K | +10% | 8% | 4%, equity | -2.4% | after 0 days, then every 1 | 80% | 3 trading days per step; payout at most $10,000, the rest is lost; fee back with payout 1; position at most 2x crypto |
| AquaFunded 100K | +8%, then +5% | 8% | 5%, the higher of both | -3%; funded also at 1.8% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of +0.5% per step and payout; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 2x crypto, 10x index, 10x metal, 10x energy, 50x fx |
| Aqua Elite 100K | +8%, then +5% | 12% | 4%, the higher of both | -2.4%; funded also at 0.9% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of +0.5% per step and payout; firm closes funded trades at 1% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 2x crypto, 10x index, 10x metal, 10x energy, 50x fx |
| CFT 50K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 80% | 5 trading days per step; daily profit counts up to 20% |
| FTMO US 100K | +10%, then +5% | 10% | 5%, balance | -3% | after 14 days, then every 14 | 80% | 4 trading days per step; fee back with payout 1; position at most 1x crypto, 15x index, 9x metal, 9x energy, 30x fx |
| CFT 100K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 80% | 5 trading days per step; daily profit counts up to 10% |
| Propr 50K | +10% | 6% | 3%, balance | -1.8% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 5x energy, 25x fx |
| Velotrade 100K | +10%, then +5% | 10% | 5%, the higher of both | -3% | after 14 days, then every 7 | 80% | 5 trading days per step; 5 days of +0.8% per step and before the first payout; payout at most $15,380 for the first 2, the rest is lost; position at most 5x crypto, 5x index, 5x metal, 2x energy, 5x fx |
| FunderPro 200K | +10%, then +5% | 10% | 5%, balance | -3% | after 14 days, then every 14 | 90% | 4 trading days per step; position at most 0.2x crypto, 2x index, 2x metal, 2x energy, 6x fx |
| FTMO US 200K | +10%, then +5% | 10% | 5%, balance | -3% | after 14 days, then every 14 | 80% | 4 trading days per step; fee back with payout 1; position at most 1x crypto, 15x index, 9x metal, 9x energy, 30x fx |
| Hypernova Med 50K | +10% | 7% | 4%, balance | -2.4% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 5x energy, 10x fx |

### Strategies in use

| Strategy | What it is | Edge |
|---|---|---|
| 06_copper_trend | copper trend | none proven |
| 06_gas_trend | natural gas trend | none proven |
| 06_gold_trend | gold trend | none proven |
| 06_oil_trend | crude oil trend | none proven |
| 06_silver_trend | silver trend | none proven |
| I | US index swing: S&P 500 and Nasdaq 100 | measured in earlier studies |
| I>06_commod_trend_fair*1 | US index swing: S&P 500 and Nasdaq 100 + commodity basket trend while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I>06_silver_trend*1 | US index swing: S&P 500 and Nasdaq 100 + silver trend while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I~06_gold_trend*0.5 | US index swing: S&P 500 and Nasdaq 100 + half a unit of gold trend | measured for the coins or the index part, none proven for the rest |
| I~06_oil_trend*1 | US index swing: S&P 500 and Nasdaq 100 + crude oil trend | measured for the coins or the index part, none proven for the rest |
| X | coins: BTC and ETH trend | measured in earlier studies |
| XI | coins: BTC and ETH trend + US index swing: S&P 500 and Nasdaq 100 | measured in earlier studies |
| XI~06_commod_trend_fair*1 | coins: BTC and ETH trend + US index swing: S&P 500 and Nasdaq 100 + commodity basket trend | measured for the coins or the index part, none proven for the rest |
| XI~06_gold_trend*1 | coins: BTC and ETH trend + US index swing: S&P 500 and Nasdaq 100 + gold trend | measured for the coins or the index part, none proven for the rest |
| XI~06_silver_trend*1 | coins: BTC and ETH trend + US index swing: S&P 500 and Nasdaq 100 + silver trend | measured for the coins or the index part, none proven for the rest |
| X~06_commod_trend_fair*1 | coins: BTC and ETH trend + commodity basket trend | measured for the coins or the index part, none proven for the rest |
| X~06_gold_trend*1 | coins: BTC and ETH trend + gold trend | measured for the coins or the index part, none proven for the rest |
| X~06_silver_trend*1 | coins: BTC and ETH trend + silver trend | measured for the coins or the index part, none proven for the rest |

### Simulated range of the gain (after the haircut, list prices), 10% / 50% / 90% of the paths

| Day | P, measured edge | P, no edge | F, measured edge | F, no edge |
|---|---|---|---|---|
| 30 | -$3,644 / -$3,644 / -$3,644 | -$3,644 / -$3,644 / -$3,644 | -$21,477 / -$21,477 / -$16,065 | -$21,477 / -$21,477 / -$16,312 |
| 60 | -$4,505 / -$4,033 / $776 | -$4,505 / -$4,033 / -$1,466 | -$32,505 / -$23,916 / -$725 | -$33,345 / -$25,388 / -$8,516 |
| 90 | -$4,977 / -$4,033 / $5,242 | -$4,977 / -$4,116 / $1,330 | -$37,707 / -$20,225 / $29,728 | -$39,111 / -$25,526 / $11,564 |
| 120 | -$4,977 / -$1,581 / $10,103 | -$4,977 / -$3,933 / $4,409 | -$41,140 / -$11,949 / $61,362 | -$43,472 / -$22,965 / $31,372 |
| 150 | -$4,977 / $466 / $14,831 | -$4,977 / -$2,558 / $7,136 | -$41,932 / -$1,350 / $89,313 | -$46,293 / -$18,147 / $48,743 |
| 180 | -$4,977 / $2,055 / $19,472 | -$4,977 / -$1,809 / $9,486 | -$41,447 / $10,173 / $116,547 | -$47,365 / -$12,807 / $63,294 |
| 210 | -$4,977 / $3,616 / $23,727 | -$4,977 / -$1,226 / $11,383 | -$39,300 / $22,348 / $141,533 | -$46,371 / -$6,117 / $76,466 |
| 240 | -$4,977 / $4,792 / $27,411 | -$4,977 / -$640 / $12,886 | -$34,459 / $34,629 / $166,615 | -$44,154 / $1,875 / $90,856 |
| 270 | -$4,977 / $5,789 / $30,612 | -$4,977 / -$342 / $14,038 | -$30,258 / $47,721 / $190,476 | -$41,454 / $9,750 / $103,126 |
| 300 | -$4,977 / $6,614 / $33,617 | -$4,977 / -$161 / $14,993 | -$26,098 / $57,842 / $210,902 | -$39,916 / $15,905 / $114,781 |
| 330 | -$4,977 / $7,210 / $35,804 | -$4,977 / -$48 / $15,580 | -$23,457 / $65,127 / $227,888 | -$38,523 / $19,773 / $122,464 |
| 360 | -$4,977 / $7,692 / $37,993 | -$4,977 / $20 / $16,132 | -$22,433 / $69,546 / $241,257 | -$37,966 / $21,762 / $128,162 |

Book P ends ahead in 72% of the simulated years with the measured edge and in 50% with no edge, so a good result is only 1.4 times as likely with the edge as without it.
<!-- tables:end -->

- **Measured edge / no edge:** the simulator's two cases. In the first, coins and index keep part of the edge measured in earlier studies (three
  quarters on average, with its uncertainty). In the second, no strategy has an edge. The oil, gas, metal and currency trends have no edge in either case.
- **Haircut:** the factor by which the simulator cuts every payout, for things its daily engine cannot see (and, for strategies without proven edge, for luck in
  the years it was built on). The simulator also lets firms fail and refuse payouts.
- **The range is kind:** it uses real days of 2021-26, the years the lists were chosen on.

## Registration (frozen 24 December 2026, before the first day)
- **Window:** 360 UTC days from the first full UTC day after the merge. The start is one line in `book.json` (`start`). If the merge comes later than that day, move
  it and run `freeze.py` again: days that are already known are no forward test.
- **Main number:** gain of book P after 360 days, payouts received minus fees, at list prices.
- **Compared with the range:** the same gain with payouts cut by the haircut (`gain_after_haircut`), because the range has it too.
- **Good result:** P is above zero after the haircut on day 360 and the monthly check never failed. **Bad result:** anything else.

| Check | When | What | Failed if |
|---|---|---|---|
| Operations | day 14 | every day logged once, day-one purchases as listed, every red run explained | a day is missing or logged twice |
| Files | day 21 | `test_c527f.py --files DIR` calculates every account, event and book again from `tape.csv`; a replay from the start date gives the same tape | any difference without a data reason |
| Range | every 30 days | gain after haircut against the simulated lines (`summary.md`) | P3 is below its 10% line at two checks in a row |

- **Why P3 for the range:** the 10% line of P is close to losing every fee, so P can hardly fall below it.
- **What one path cannot show:** whether there is an edge, because a book without any edge also ends ahead in about half of the simulated years (line below the last
  table). The three books share accounts and strategies, so they count as about one observation.
- **No proven edge:** the oil, gas, silver, gold, copper and currency trends were added for spread, not because they are known to earn money.
- **No retuning.** Lists, sizes, prices and rules stay as they are. Any change, bug fixes included, is a dated amendment here and in `book.json`. The job refuses to run
  when `book.json` or the borrowed C450F / C348F code changes without one. Accounts cannot be added or removed: that needs a new log.

## Amendments
None.

## Rules that are logged
- **Strategy days** (`tape.csv`), one row per calendar date and strategy at size 1. An account holds its strategy times its size, less where the firm's leverage limit is lower.
  - *Coins (X):* BTC and ETH trend from C348F, decided at 00:00 UTC, changed at 01:00 UTC. Binance perpetual hours and funding.
  - *Index (I):* S&P 500 and Nasdaq 100 swing from C450F, changed at the US close that decides it. Cash index while New York trades, futures outside those hours.
  - *Both (XI):* the two added up.
  - *Trends (06_...):* sign of the 21, 63 and 252-day change over volatility, decided at one settlement and held to the next. Days of a contract change are cleaned as
    in the simulator: crude takes Brent's change, gas counts zero, currencies lose a month of the interest difference.
- **Accounts:** the simulator's `acct3.c`, one path, with saved state. Purchase on day one, again 30 days after an account is lost while tries are left, none after day 226.
- **Stops and targets** are checked hour by hour, the worst point of an hour before its best. A stop fills at its level or at that hour's open, whichever is worse, plus
  3% of the stop distance and slippage. The account then stays flat for the day.
- **Payouts** are requested as soon as the plan allows, close the position, and arrive 10 days later. The account trades again on that day.
- **Weekends and holidays:** coins trade. In closed markets a position only costs its holding fee.

## Files (branch `state-c527f`)
| File | One row per | Content |
|---|---|---|
| `books.csv` | day and book | gain, fees, payouts received and on the way, gain with either haircut, fees at sale prices, accounts trading, funded and lost |
| `accounts.csv` | day and account | stage, day result, result of the step or cycle, open result, distance to target (funded: to the next request) and to the loss limit |
| `events.csv` | event | purchase, day stop, step passed, account lost, payout request, payout received, reopened (a carried loss was in the way), profit realised (for a good day), strike |
| `signals.csv` | day, account and market | position to hold that day in units and dollars; loss and profit since the start of the day at which everything is closed |
| `tape.csv` | day and strategy | return, financing, amounts traded and held, share of yesterday's position still open, hours as open/worst/best in basis points |
| `summary.md` | - | books now, 30-day comparison, all accounts |

Job: `.github/workflows/c527f-books.yml`, daily 09:50 and 21:50 ET via `ci/scheduler.py`. Binance publishes a day's file some hours after midnight UTC, so in practice the
morning run completes a day and writes the positions for the running one; they use only closes from before that day. A second run changes nothing, a missed day is
caught up, and the job fails with an error when a day is still incomplete three days later.

## Known differences from the simulator
- **Known days instead of assumptions:** hour-by-hour stops, a fixed 10-day payout, no failed firms, no refused payouts, no haircut. While a market is closed all day there
  are no payout requests, and AquaFunded's three parts are opened on trading days only. The simulator's daily shifts, which set a strategy's edge on simulated paths, are not used.
- **Strategy days, September to November 2026, size 1:** oil, gas, silver, gold and copper equal the lab's to 0.1 basis points a day (to mid-November, where the lab's data end), currencies
  to 2.2. Coins differ by up to 5 and the index by up to 10 basis points on single days, mostly Friday and Sunday pairs that cancel, because the lab has futures minutes and this job Yahoo hours.
- **Hours on another contract:** Yahoo's futures hours change contract on other days than its daily closes. On such days (about one in six
  for crude, gas and silver, few for the others) the day's open, high, low and close are used as one bar, noted in `tape.csv`.
- **Same days, both engines (1 October to 17 November 2026):** 15 of the 19 accounts end in the same stage. Four do not: gas (10) reached its target before the day's dip, silver (5) has a
  daily low on Yahoo below all its hours, gold (7) missed its stop by a hair, and oil (2) opened its three parts later because of a weekend.
- **Taken over from the simulator:** a new account, or one that was stopped the day before, takes over the strategy's running position at no opening cost (up to about 0.1% of the
  position). Positions change at the price that decides them (index: US close, trends: settlement).
- **Interest rates for currencies** are frozen at the last month published on 24 December 2026; the dollar rate goes on with Yahoo's 13-week bill.

## What a paper log cannot see
Approval by the firm, bans on programs or on the same trade in two accounts, news rules, refused payouts, changed prices and rules, wider spreads at night, trades a few minutes after
the price that decides them, and each firm's own reset hour (here 00:00 UTC, or the settlement for futures strategies).

## Tests
- `python3 c527f/test_c527f.py` (runs before every log): every account of the books equals the simulator to the cent on 200 random years, with and without price jumps, in
  the evaluation and funded stages; hourly stops; daily, repeated, late and interrupted runs and a closed data hole give the same files; 360 days calculated again from `tape.csv`.
- `--live` also replays from 1 October 2026 twice with public data.
- `freeze.py` is a developer tool that fills `book.json`, the test data and the tables above from the private research lab.

Research only, not advice.
