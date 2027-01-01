# Paper strategies health report 2027-01-01 (Fri 16:30 ET)

**ALL OK**

## 1. Jobs today

| Workflow | Runs | First | Last | Failed | Slots on time / due | Late or missed slots |
|---|---|---|---|---|---|---|
| kalshi-maker | 102 | 00:00 | 16:30 | 0 | 99/99 |  |
| hl-logger | 19 | 00:07 | 16:07 | 0 | 17/17 |  |
| doge-fv | 17 | 00:03 | 16:03 | 0 | 17/17 |  |
| perp-forward-test | 1 | 10:37 | 10:37 | 0 | 1/1 |  |
| bili-entry | 4 | 08:40 | 15:41 | 0 | 2/2 |  |
| bili-halfday | 2 | 12:15 | 12:32 | 0 | 2/2 |  |
| vix-score | 2 | 08:50 | 15:32 | 0 | 1/1 |  |
| funds | 2 | 15:15 | 15:32 | 0 | 2/2 |  |
| opt-fwd | 1 | 15:40 | 15:40 | 0 | 1/1 |  |
| ftmo-fwd | 1 | 16:20 | 16:20 | 0 | 0/0 |  |
| health | 1 | 16:30 | 16:30 | 0 | 0/0 |  |
| futures-shadow | 0 | | | | 0/0 |  |
| c251-gold | 1 | 12:55 | 12:55 | 0 | 1/1 |  |
| c269f-hlcarry | 17 | 00:02 | 16:02 | 0 | 17/17 |  |
| c267-niche | 0 | | | | 0/0 |  |
| c275f-power | 17 | 00:30 | 16:30 | 0 | 16/16 |  |
| c281f-closure | 1 | 10:00 | 10:00 | 0 | 1/1 |  |
| c296f-nav | 0 | | | | 0/0 |  |
| c348f-book | 1 | 09:40 | 09:40 | 0 | 1/1 |  |
| c349f-book | 1 | 09:40 | 09:40 | 0 | 1/1 |  |
| c390f-book | 1 | 09:40 | 09:40 | 0 | 1/1 |  |
| c391f-book | 1 | 09:40 | 09:40 | 0 | 1/1 |  |
| c450f-book | 1 | 09:40 | 09:40 | 0 | 1/1 |  |
| c520f-budget | 1 | 09:40 | 09:40 | 0 | 1/1 |  |
| c527f-books | 1 | 09:50 | 09:50 | 0 | 1/1 |  |
| c457f-truth | 17 | 00:01 | 16:01 | 0 | 17/17 |  |
| c459f-rain | 17 | 00:11 | 16:11 | 0 | 16/16 |  |
| c468f-zillow | 1 | 09:15 | 09:15 | 0 | 1/1 |  |
| c486f-vixdip | 0 | | | | 0/0 |  |
| c492f-accruals | 0 | | | | 0/0 |  |
| c500f-earnmove | 0 | | | | 0/0 |  |
| shop-monitor | 33 | 00:05 | 16:05 | 0 | 33/33 |  |
| c470f-newlistings | 8 | 00:40 | 14:40 | 0 | 8/8 |  |
| scheduler | 5 | 01:36 | 15:08 | 0 | 0/0 |  |

## 2. Bond fund + BILI (APACKEYID)

Status ACTIVE, equity $988,549 (prior close $988,549, day +0), cash $924,670, buying power $3,072,479

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| IEF | -2592 | $-232,295 | -23.5% |  | $5,485 |
| SPY270219P00620000 | -1 | $-159 | -0.0% |  | $241 |
| VCIT | 3805 | $296,333 | 30.0% |  | $-7,345 |

## 2. Portable alpha (APACKEYID2)

Status ACTIVE, equity $947,313 (prior close $947,313, day +0), cash $369, buying power $2,652,918

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| SPY | 1309 | $946,944 | 100.0% |  | $-41,338 |

## 3. Strategy logs (today's live rows and each job's own summary)

- not a US trading day: no fund or BILI rows expected
- Kalshi maker: C66 paper maker summary 2027-01-01 16:20 ET (interim, decides nothing) / weekend  above/below  orders   62 filled   31 mean filled P&L -7.00c t -0.49 | if all filled +19.66c / weekend  range modal  orders   38 filled   29 mean filled P&L -2.76c t -0.20 | if all filled +6.24c / weekday  above/below  orders  291 filled  109 mean filled P&L -3.78c t -0.17 | if all filled +25.57c
- perp forward test: Forward test, perp breakdown short (frozen rule, paper only). Updated 2027-01-01 10:38. Data through 2026-12-31 UTC. / Signals since 2026-10-01: 532 (memes 67, alts 465); open 321; top-trader ratio still pending 0 /  / CLOSED trades (returns before funding):
- futures shadow: Futures shadow log (C91 rule), updated 2026-12-31 21:44 / TY: 3 closed months, total $-921, mean $-307/contract-month / US: 3 closed months, total $-2,952, mean $-984/contract-month / 2026-10 TYZ26: closed; entry corrected 106.046875 -> 106.109375 (v1.1 date fix) entry 106.109375 exit 106.640625 pnl 495.0
- VIX scoring: C100 VIX forecast forward scoring, 2027-01-01 08:50: 36 scored days, mean QLIKE improvement +0.4546 (positive = VIX helps), VIX better on 78% of days; decision at 250 days
- Hyperliquid logger: last line `2027-01-01 16:08:23 logged 2027-01-01 21:00: 235 coins, 2000 wallets queried in 65s, 4146 positions`

## 4. Errors and warnings

- none

