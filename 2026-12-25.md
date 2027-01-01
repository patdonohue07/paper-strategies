# Paper strategies health report 2026-12-25 (Fri 16:30 ET)

**ALL OK**

## 1. Jobs today

| Workflow | Runs | First | Last | Failed | Slots on time / due | Late or missed slots |
|---|---|---|---|---|---|---|
| kalshi-maker | 103 | 00:00 | 16:30 | 0 | 99/99 |  |
| hl-logger | 19 | 00:07 | 16:07 | 0 | 17/17 |  |
| doge-fv | 18 | 00:03 | 16:03 | 0 | 17/17 |  |
| perp-forward-test | 2 | 10:37 | 15:49 | 0 | 1/1 |  |
| bili-entry | 4 | 08:40 | 14:13 | 0 | 2/2 |  |
| bili-halfday | 3 | 12:15 | 16:17 | 0 | 2/2 |  |
| vix-score | 2 | 08:50 | 14:03 | 0 | 1/1 |  |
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
| c527f-books | 1 | 11:37 | 11:37 | 0 | 0/1 | 09:50 late 107m (new job, not counted) |
| c457f-truth | 17 | 00:01 | 16:01 | 0 | 17/17 |  |
| c459f-rain | 17 | 00:11 | 16:11 | 0 | 16/16 |  |
| c468f-zillow | 1 | 09:15 | 09:15 | 0 | 1/1 |  |
| c486f-vixdip | 0 | | | | 0/0 |  |
| c492f-accruals | 0 | | | | 0/0 |  |
| c500f-earnmove | 0 | | | | 0/0 |  |
| shop-monitor | 33 | 00:05 | 16:05 | 0 | 33/33 |  |
| c470f-newlistings | 8 | 00:40 | 14:40 | 0 | 8/8 |  |
| scheduler | 6 | 01:32 | 15:41 | 0 | 0/0 |  |

## 2. Bond fund + BILI (APACKEYID)

Status ACTIVE, equity $984,750 (prior close $984,751, day -1), cash $923,774, buying power $3,055,105

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| IEF | -2586 | $-234,628 | -23.8% |  | $2,614 |
| SPY270219P00620000 | -1 | $-137 | -0.0% |  | $263 |
| VCIT | 3754 | $295,740 | 30.0% |  | $-3,946 |

## 2. Portable alpha (APACKEYID2)

Status ACTIVE, equity $979,966 (prior close $979,966, day +0), cash $-703,002, buying power $1,900,303

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| IEF | 5352 | $485,587 | 49.6% |  | $268 |
| SPY | 1323 | $979,324 | 99.9% |  | $-19,531 |
| TLT | 2737 | $218,057 | 22.3% |  | $-301 |

## 3. Strategy logs (today's live rows and each job's own summary)

- not a US trading day: no fund or BILI rows expected
- Kalshi maker: C66 paper maker summary 2026-12-25 16:20 ET (interim, decides nothing) / weekend  above/below  orders   56 filled   25 mean filled P&L -10.92c t -0.66 | if all filled +20.77c / weekend  range modal  orders   34 filled   26 mean filled P&L -3.73c t -0.11 | if all filled +6.15c / weekday  above/below  orders  272 filled   97 mean filled P&L -3.11c t -0.27 | if all filled +27.44c
- perp forward test: Forward test, perp breakdown short (frozen rule, paper only). Updated 2026-12-25 15:50. Data through 2026-12-24 UTC. / Signals since 2026-10-01: 526 (memes 65, alts 461); open 350; top-trader ratio still pending 0 /  / CLOSED trades (returns before funding):
- futures shadow: Futures shadow log (C91 rule), updated 2026-12-24 21:35 / TY: 2 closed months, total $+209, mean $+104/contract-month / US: 2 closed months, total $-541, mean $-271/contract-month / 2026-10 TYZ26: closed; entry corrected 106.046875 -> 106.109375 (v1.1 date fix) entry 106.109375 exit 106.640625 pnl 495.0
- VIX scoring: C100 VIX forecast forward scoring, 2026-12-25 08:50: 32 scored days, mean QLIKE improvement +0.4572 (positive = VIX helps), VIX better on 81% of days; decision at 250 days
- Hyperliquid logger: last line `2026-12-25 16:08:28 logged 2026-12-25 21:00: 235 coins, 2000 wallets queried in 66s, 4248 positions`

## 4. Errors and warnings

- none

