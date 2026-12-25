# C-Series: preregistered quant research with forward paper logs

![C-Series research ledger](research/img/ledger.svg)

An automated research program that tries to find trading edges and, mostly, proves they aren't there. Every idea is
registered with a frozen plan before the data is touched, scored against random-strategy nulls, checked once on a holdout
it has never seen, and only then logged forward on live data. This repository runs those forward logs on GitHub Actions
around the clock and publishes the full test ledger.

**Paper and research only.** No real money: the Alpaca scripts refuse anything but the paper endpoint, and the Kalshi,
Polymarket, Hyperliquid and Binance jobs read public data and place no orders.

| | |
|---|---|
| **Tests registered** | 466 since Sept 2026 (`research/ledger.csv`): 265 failed, 33 passed, 16 inconclusive |
| **Forward logs** | 30+ scheduled GitHub Actions jobs, each writing to its own `state-*` branch; a self-relaying scheduler (`ci/scheduler.py`) starts every job on time |
| **Markets** | US equities and options, futures, rates, crypto perps, and Kalshi / Polymarket prediction markets |
| **Data** | Alpaca (1-minute bars since 2016, option quotes), SEC EDGAR / XBRL, ALFRED vintages, Yahoo, Kalshi, Polymarket, Hyperliquid, Binance, Iowa Environmental Mesonet |
| **Tools** | Python, NumPy, QuantLib, local open-weight LLMs (Ollama: Qwen3, Llama 3.1), GitHub Actions |

## How a test runs

1. **Preregister.** Hypothesis, data, test window, statistic and pass bar are written down and frozen before any result is seen.
2. **Discover, then confirm.** Rules are chosen on a discovery window only; the holdout is opened once.
3. **Beat luck, not zero.** The best strategy found is compared with the best of N random strategies searched the same way
   (a best-of-N null), and families of tests are corrected for multiple testing (Benjamini-Hochberg).
4. **Check the data, too.** Passes on revisable data are re-run on archived vintages; timestamps, fills and fees are
   audited, because most "edges" here turned out to be data artifacts.
5. **Forward test.** Survivors are frozen and logged on live data with a preregistered kill date and decision date.

## Selected results

Failures are the point: each one is a mistake that never reached a real account.

| Test | Question | Result |
|---|---|---|
| C125 | Do any of 105,765 option-strategy variants (2012-19) survive placebo runs, a validation window and a one-time holdout? | A 10-delta SPX put write above the 200-day mean survived (holdout +27 bp a trade, t 14.6, modeled prices); now forward-tested on live quotes |
| C479 | Do Kalshi's S&P close ladders forecast volatility? | Yes: better than the VIX (QLIKE 0.137 vs 0.292, Diebold-Mariano t 7.5, n 1,246). Trading on it lost money (C481), so it is used as information only |
| C488 | Can local open-weight LLMs label financial news? | Qwen3-14B 91.0% and Llama 3.1-8B 89.7% on 600 held-out sentences, run once (majority baseline 57.5%); now labels a leak-free forward news dataset |
| C457 | Does a count model price Kalshi's post-count brackets better than the market? | Passed in backtest (+4.8¢ a contract, t 3.28); the live forward test is below zero (-1.7¢ on 90 settled), the usual fate of a backtest pass |
| C452 | Can a 1-second bot beat Kalshi's 15-minute BTC contracts on latency? | No: -3.3¢ a contract, t -4.06 over 515 trades; Kalshi reprices in under a second |
| C471 | Do public weather forecasts (NBM) beat Kalshi's daily temperature markets? | No: -2.7¢ a contract across 113,000 markets; the market's Brier score is better |
| C477 | Does a random forest on 274 macro-release events predict SPY? | No: walk-forward -4.5 bp (t -4.3), worse than shuffled labels |
| C244 | A preregistered pass at +9.5¢ | Retimed with realistic latency it was -1.0¢: a timestamp artifact, recorded as a failure |

The full list, including every failure, is in [`research/ledger.csv`](research/ledger.csv).

## Repository layout

- `.github/workflows/`: one workflow per forward log; `ci/`: the scheduler, health report and state helpers.
- one folder per strategy or logger (`c457f/`, `c459f/`, `optfwd/`, `funds/`, ...): the frozen rule and its logger.
- `state-*` branches: each job's append-only data and status (`state-health` has a daily report).
- `research/`: the test ledger and its chart.

## Forward logs and jobs

| Workflow | Schedule (ET) | What it does |
|---|---|---|
| funds-close | weekdays 15:15, retry 15:32 | Bond calendar fund, portable-alpha fund (separate paper account) and the BILI exit, plain market orders (day) since 2026-11-06; the funds skip early-close days by rule |
| bili-entry | weekdays 08:40, retry 09:02 | C90 BILI pre-open parity rule, market order sent before the open; the 09:02 retry runs when 08:40 sent no order (refused, or data missing) |
| bili-halfday | weekdays 12:15, retry 12:32 (acts only on early-close days) | C90 BILI exit 45 minutes before a 13:00 early close, read from the Alpaca paper calendar (added 2026-12-01, bili_fund.py v2.4) |
| kalshi-maker | every 10 min | C66 weekend paper maker (paper orders, fills read from trade history) |
| hl-logger | hourly at :07 | Hyperliquid wallet-position logger |
| doge-fv | hourly at :03 (signals 11:00-16:00) | C120-FWD Kalshi DOGE vs GBM fair-value forward paper score (log only, no orders; decides at 150 settled trades) |
| opt-fwd | weekdays 15:40 | C125-FWD options survivors on real Alpaca option quotes (log only, no orders): A SPY 10-delta put-write w/ MA200 + TP50 (decides at 40), B rich-IV short strangles (decides at 100) |
| perp-forward-test | daily 10:37 | FWD-C10 Binance perp breakdown short forward test (2026-11-21 data fix: a day Binance had not yet published is retried until it is more than 3 days old; this repairs 2026-10-28, which was missing for every symbol and delayed later signals by 24 h; the rule is unchanged) |
| ftmo-fwd | weekdays 16:20 | C210-FWD rebalancing + RTY morning trend on FTMO 2-Step 100K rules: daily paper log from Yahoo bars (no orders, no account; decides at 250 sessions) |
| c251-gold | weekdays 12:59-16:01 ET | C251 Kalshi daily gold/silver/copper ladders, top of book every minute, settlement days to 2026-12-31 (public data, no keys, no orders) |
| c269f-hlcarry | hourly :02 | C269F forward paper test of funding carry on Hyperliquid builder perps (niche dexes vs xyz control, random-side control), to 2027-02-18 (public data, no keys, no orders) |
| c267-niche | Mondays 11:00 ET | C267 weekly niche-market pipeline: new (<= 90-day) small-book Kalshi series priced (lognormal / barrier, Treasury par yields) and logged; flags on live order books; settled flags scored against the best-of-N random gate (public data, no keys, no orders) |
| c275f-power | hourly :30 | C275F forward paper test of the C275 weekly power pricer: live order books of Kalshi weekly ERCOT / PJM / MISO hub-price contracts, scored offline with the frozen pricer, to 2027-01-22 (public data, no keys, no orders) |
| c281f-closure | daily 10:00 and 20:00 | C281F forward paper test of the C281 closure snap-back (enter 20:00 ET the evening before a US market reopening, exit 10:00): live order books of 159 stock perps on Hyperliquid xyz / io / para and Lighter, scored offline with a pre-hashed scorer, to 2027-03-01 (public data, no keys, no orders) |
| c296f-nav | weekdays 21:00 | C296F forward paper test of the C296 stale-NAV rule: Vanguard international stock ETFs (VXUS, VEA, VWO, VGK, VPL, VSS) 15:45-16:00 SIP bars and NBBO (Alpaca market data, no orders) plus their Admiral funds' NAVs (Yahoo), scored offline with a pre-hashed scorer, to 2027-02-24 |
| c348f-book | daily 09:40 and 21:30 | C348F forward paper log of the C347 rule-compliant multi-account prop book (US index swing rule + BTC/ETH trend ensemble on simulated FundedNext, FTMO, CFT, HyroTrader and Bitfunded accounts), Yahoo + data.binance.vision public data, review 2027-11-22 (no orders, no account; replaces the retired c334f-book) |
| c349f-book | daily 09:40 and 21:30 | C349F forward paper log: the C348F book plus the C349 stablecoin-supply BTC/ETH stream at the C358 capped sizes, on the same simulated accounts; signals frozen before each UTC day; Yahoo + data.binance.vision + DefiLlama public data, first day 2026-12-01, review 2027-12-01 (no orders, no account) |
| c390f-book | daily 09:40 and 21:30 | C390F forward paper log of the C387 v3.2 prop books: the fully automated capped book (29 accounts) plus the automated max-copies (54) and FULL (41) books, on simulated futures (Topstep, FundedNext Futures, FTMO Futures, LucidFlex, MFFU, ETF, DayTraders, BrightCore, BluSky), CFD and crypto-perp accounts; Yahoo + data.binance.vision public data, first day 2026-12-01, review 2027-12-01 (no orders, no account) |
| c391f-book | daily 09:40 and 21:30 | C391F rolling-cohort forward paper log of the C391 short-horizon prop book: a new one-attempt simulated account per entry every day (MyFundedPerps Elite $10K, MFFU Pro 50K, Velotrade CLASSIC 2-Step $5K, CFT 2-Phase $5K), each followed 60 days, to measure the chance of a first payout within 30 days; Yahoo + data.binance.vision public data, first cohort 2026-12-01, review 2027-12-01 (no orders, no account) |
| c450f-book | daily 09:40 and 21:30 | C450F forward paper log of the final C450 prop book (48 accounts at 16 firms, one attempt each, 365 days from 2026-12-01): crypto trend, US index swing with close-and-reopen at the daily reset, and futures three-down copies; engine checked against research path by path; Yahoo + data.binance.vision public data, no orders |
| c520f-budget | daily 09:40 and 21:30 | C520F forward paper log of two small prop-account books ($3,000 and $5,000, lists in `c520f/book.json`) bought with a fixed 15-day buying rule: cash, accounts, events and each account's paper positions; 360 days from 2026-12-23; account step and buying rule equal the research kit path by path; Yahoo + data.binance.vision public data, no logins, no orders |
| c527f-books | daily 09:50 and 21:50 | C527F forward paper log of three books of prop-firm accounts (about $5,000, about $10,000 and the full list; lists in `c527f/book.json`): coin trend, US index swing and one-market futures trends on simulated accounts with each firm's rules, stops checked hour by hour; 360 days from 2026-12-26; account engine equals the research simulator path by path; Yahoo + data.binance.vision public data, no logins, no orders |
| c457f-truth | hourly :01 (checkpoints every 2 h daily / 6 h weekly) | C457F forward paper test of the C457 Truth Social post-count model: Kalshi KXTRUTHSOCIAL (weekly) and KXTRUTHSOCIALD (daily) brackets priced by the frozen negative-binomial count model on www.trumpstruth.org post times against live order books, paper trades at 5¢ edge after fees with capacity logged, settlements checked against the archive count; test window 2026-12-01 to 2027-01-31, checkpoints to 2027-03-31 (public data, no keys, no orders) |
| c459f-rain | hourly :11 (checkpoints 3/6/9 PM local standard time) | C459F forward paper test of the C459 late-day dry rule on Kalshi KXRAIN daily rain markets (39 cities): at 9 PM local standard time, with the station's METARs (Iowa Environmental Mesonet) dry so far, paper-buy NO at 1 − YES bid, also logged at 3 PM and 6 PM, with resting size at the bid logged; settlements checked against the METAR end-of-day state; test window 2026-12-02 to 2027-01-31, checkpoints to 2027-03-31 (public data, no keys, no orders) |
| c468f-zillow | daily 09:15 and 17:15 ET | C468F forward paper test of the C468 Zillow pricing model (M4 walk-forward model + frozen season-group rescale) on Kalshi city home-value ladders (16 cities, 2 neighbourhoods logged unpriced): live order books with the frozen model P(YES), refit only when Zillow publishes a new month; scored offline after each monthly settlement; 2026-12-08 to 2027-07-31 (public data, no keys, no orders) |
| c470f-newlistings | every 2 hours at :40 ET | C470F forward paper test: every new Kalshi price-linked series (Crypto / Financials / Commodities / Economics) is priced for its first 14 days from Yahoo references with currency conversion (Student-t digital or driftless barrier; equity indexes from implied vol x 0.7), with live order books; scored offline; 2026-12-08 to 2027-06-30 (public data, no keys, no orders) |
| c486f-vixdip | weekdays 17:45 ET | C486F forward log of the C486 T1 lead: three-down S&P 500 dips split by an inverted VIX curve (VIX >= VIX3M), next-day return net of 1 bp; from 2026-12-18; no verdict before 20 inverted events (public Yahoo data, no keys, no orders) |
| c492f-accruals | weekdays 18:30 ET (acts after each month-end) | C492F forward log of the C492 accruals lead: S&P 500 ex-financials, long the lowest-accrual fifth, short the highest (SEC XBRL filed before each month-end), monthly, net of 10 bp turnover and 0.5%/yr borrow; from the 2026-12-31 month-end; decides at 24 months (public SEC + Yahoo data, no keys, no orders) |
| c500f-earnmove | weekdays 18:45 ET | C500F forward log of the C500 H2 lead: after AAPL/MSFT/NVDA/AMZN/GOOGL/META/TSLA earnings released outside regular hours (SEC 8-K Item 2.02), follow QQQ's first 15-minute move to the next regular close, net of 5 bp; from 2026-12-19; verdict at 40 events (public SEC + Yahoo data, no keys, no orders) |
| futures-shadow | weekdays 18:20 | C91 month-end trade in actual TY and US futures: a log only, no orders |
| vix-score | weekdays 08:50 | C100 forward scoring of the VIX-augmented SPY variance forecast (no trading) |
| health | weekdays 16:30 | Daily health report: one file per day on the `state-health` branch (`YYYY-MM-DD.md`, plus `latest.md`) |
| scheduler | always on | Starts every job above at its exact ET time (see below) |
| checks | manual only | `orders`: read-only check that Monday's market orders would be accepted; `yahoo`: raw bar timestamps |

## Scheduler
GitHub's own cron is throttled on this repo (about 2 runs per 14 hours), so `scheduler` (ci/scheduler.py) keeps one run
alive for about 5h45m, starts each job with `gh workflow run` at its slot (kalshi every 10 min, hl :07, doge-fv :03, opt-fwd 15:40, ftmo-fwd 16:20, c251 12:55, perp 10:37,
bili-entry 08:40 and 09:02 dry=false, vix 08:50, bili-halfday 12:15 and 12:32 dry=false, funds-close 15:15 and 15:32 dry=false, health 16:30, futures-shadow 18:20
weekdays), then starts its successor and exits. Before each start it checks the Actions API so a slot is never started
twice; a missed slot is started late only within its grace window. A second scheduler exits at once if one is already
running; the hourly cron on scheduler.yml only matters when the chain breaks. The jobs keep their own cron lines as a
backup; they are time-gated and once-per-day guarded, so a stray cron run does nothing harmful.
Stop the chain: create `ci/SCHEDULER_OFF` on main (takes effect within 10 minutes) or disable the scheduler workflow.

Each job keeps its data on its own `state-*` branch (funds, kalshi, hl, fwd, fut, vix, health, dogefv, optfwd, ftmofwd, c237, c238, c239, c251, c253). Logs: open that branch on GitHub.
Retired from the schedule 2026-12-13, data kept on their branches: c237-listings (C237 failed), c239-hourly (window ended 2026-12-07), c253-ticks (ended 2026-12-04).
Retired 2026-12-21, data kept on state-c238: c238-noon (window ended 2026-12-15).
Secrets used: `APACKEYID`, `APCSECRET` (bond fund + BILI account), `APACKEYID2`, `APACSECRET2` (portable alpha).
Jobs do nothing until `ci/ENABLED` exists on main. Preregistrations are kept with the research lab; the ledger in `research/` lists every test.
