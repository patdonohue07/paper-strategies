# C520F: forward paper log of two small prop-account books ($3,000 and $5,000)

**Paper only.** No orders, no logins, nothing is bought. Public Yahoo and Binance data.

**Question:** do two small books of prop-firm accounts, bought with one fixed rule, behave on new days the way the simulation says?

**Lists:** the research C519 books, final since 2026-12-22. HyroTrader prices include the firm's public 10% code, for first and later purchases.

## The two books
<!-- tables:start -->
| Book | Accounts, in buying order | Price day one / later | Day-one cost |
|---|---|---|---|
| $3,000 | E8 Pro 50K dd8 [1/1] pay4<br>HyroTrader Core 100K [1.33/1.33]<br>FTMO US 2-Step Swing 50K | $107.16 / $228.00<br>$314.10 / $314.10<br>$439.00 / $439.00 | $860.26 |
| $5,000 | E8 Pro 50K dd8 [1/1] pay4<br>HyroTrader One-Step 200K<br>FTMO US 2-Step Swing 100K | $107.16 / $228.00<br>$1,169.10 / $1,169.10<br>$693.00 / $693.00 | $1,969.26 |

Simulated cash (10% / 50% / 90% of paths) on the same rules:

| Day | $3,000 book | $5,000 book |
|---|---|---|
| 30 | $1,701 / $2,140 / $2,140 | $2,338 / $3,031 / $3,031 |
| 60 | $1,473 / $1,912 / $2,944 | $1,634 / $3,031 / $6,043 |
| 90 | $1,159 / $1,912 / $6,119 | $1,406 / $2,803 / $14,054 |
| 120 | $1,017 / $1,912 / $9,181 | $941 / $2,803 / $20,110 |
| 150 | $741 / $2,138 / $11,978 | $485 / $3,031 / $26,121 |
| 180 | $617 / $2,532 / $14,867 | $248 / $4,333 / $32,788 |
| 210 | $741 / $3,487 / $17,636 | $485 / $7,126 / $38,913 |
| 240 | $828 / $4,746 / $20,068 | $713 / $10,024 / $44,073 |
| 270 | $931 / $5,844 / $22,269 | $893 / $12,828 / $49,169 |
| 300 | $1,056 / $6,887 / $24,038 | $941 / $14,936 / $52,996 |
| 330 | $1,056 / $7,563 / $25,139 | $1,154 / $16,655 / $55,913 |
| 360 | $1,127 / $8,120 / $26,455 | $1,345 / $18,226 / $58,966 |
<!-- tables:end -->

- **Names:** `dd8` = 8% target and 8% loss limit; `[1.33/1.33]` = positions a third larger than normal in the evaluation / funded stage; `pay4` = a payout is
  requested once profit since the last one reaches 4% of the account.
- **The range** uses real days from 2021-26, the years the lists were chosen on, and has no firm failures, because a paper log cannot have them. It is a little
  kinder than reality.
- **Research odds** of ending above the budget, on years the list search did not see, with firm failures, late payouts and an uncertain edge: 69% for both books.
  With no trading edge at all they are still 52-53%. The kinder runs behind the table end above the budget 73% of the time.

## Rules that are logged
- **Trades:** the C450F code, unchanged.
  - *E8 and HyroTrader:* the BTC + ETH trend positions, decided at 00:00 UTC. A normal day's swing is .1875 x the funded loss limit x the plan's multiplier.
  - *FTMO US Swing:* the US index swing rule (S&P 500, Nasdaq 100, Dow) plus BTC, scaled from C450F entry E05.
- **Buying:** every 15 days, starting on day one, walk the list in order and buy each account that is not held if cash minus price stays at or above the floor.
  - Day one: the whole budget may be spent, at day-one prices. Later: list prices.
  - Floor later: $3,000 book, zero. $5,000 book, 75% of the smaller of the budget and the payouts received.
  - No purchase after the 15-day block number 12 (day 181). An account that ends is bought again under the same rule.
- **Payouts:** requested as soon as the plan allows. The money can be spent from the start of the second 15-day block after the one it was earned in, 16 to 30 days
  later, as in the simulation. A refunded fee counts as a payout received. As in the simulation, open profit counts toward a payout.
- **Close at target:** an evaluation is closed at its target when 97% of the day's best hourly close reaches it.
- **Daily loss limits:** open losses at the reset take room away, open profit never adds room. This is the simulation's rule and stricter than C450F, whose raw
  number is in `streams.csv` as `E05_offset`.
- **E8 funded:** closed profit above 2% of the account in one day is removed. A whole trade's profit counts on the day the trade is closed (strict reading), from the
  trade's original entry, also when the account took the position over later. An account that already closed for the day keeps that day's result.
- `book.json` is the only place with lists, prices, plan rules, buying rule and start date.

## Registration (frozen 2026-12-22, before the first day)
- **Window:** 360 UTC days, from 2026-12-23 to 2027-12-17. Payouts due by day 360 are added on 2027-12-18.
- **Main number:** each book's cash on day 360 (budget minus fees plus payouts received).
- **Working:** both books end above their budget, and no monthly check below was failed.
- **Not working:** both books end at or below their budget, or a monthly check was failed.
- **Anything else:** no conclusion.
- **What it cannot show:** one path of two books cannot prove the odds. Both books hold nearly the same trades, so they count as about one observation, and a book
  without any edge still ends in profit about half of the time. "Working" means the result fits the simulation, not that the edge is proven.

| Check | When | What | Failed if |
|---|---|---|---|
| Operations | after 14 days (2027-01-06) | every day logged once, day-one purchases as listed, no red run left unexplained | a day is missing or logged twice |
| Trades | after 21 days (2027-01-13) | positions, stops, passes, fails and payout requests recomputed from `signals.csv` and `streams.csv` | any of them breaks a rule above |
| Monthly | every 30 days | cash against the simulated range (`summary.md`) | both books are below the 10% line at two checks in a row |

- **No retuning.** Lists, sizes, prices and rules stay as they are, whatever the result. Any change, bug fixes included, is a dated amendment here and in
  `book.json`. The job refuses to run if `book.json` or the borrowed C450F / C348F code changes without one.

## Amendments
None.

## Files (branch `state-c520f`)
| File | One row per | Content |
|---|---|---|
| `books.csv` | day and book | cash, payouts received and pending, fees paid, accounts held and funded; day 360 has two rows, the one marked `final` counts |
| `accounts.csv` | day and held account | phase, balance (no day result on the day an account ends), distance to the target (funded: to the next payout request) and to the loss limit |
| `events.csv` | event | buy, pass, fail, payout request, payout received, refund, day stop, close at target |
| `signals.csv` | day, account and market | position to hold that UTC day; index trades with entry, stop and target (both checked at the US close); the account's own stop for the day |
| `streams.csv` | day | the day streams behind all accounts (trend at a $1,000 daily swing, C450F entry E05), so every account can be recomputed |
| `summary.md` | - | both books now, and the monthly comparison |

Job: `.github/workflows/c520f-budget.yml`, daily 09:40 and 21:30 ET via `ci/scheduler.py`. A second run changes nothing, a missed day is caught up, and the job
fails with an error when a day is still incomplete three days later.

## Known simplifications
- A new account takes over the positions of that day at its 00:00 UTC price, open index trades included. The cost of opening them (about 0.08% of the coin
  position) is not charged.
- No rejected payouts, no firm failures, no price changes after the day-one sale.
- Daily resets are the 00:00 UTC and US closes, not each firm's own hour.
- Everything listed under "Known differences from research" in `c450f/README.md` for the crypto trend and FTMO US streams.

## Tests
- `python3 c520f/test_c520f.py` (runs before every log): the account step equals the research kit on 20 random paths per plan (payouts by 15-day block, end day); the
  buying rule equals the kit's `simulate`, also for a longer list that hits the floor and firm limits; daily, late, repeated and interrupted runs give the same files.
- `--live` also replays the last 60 days with live data.
- `freeze.py` is a developer tool that fills `book.json`, the test data and the tables above from the private research kit.

Research only, not advice.
