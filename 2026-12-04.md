# Paper strategies health report 2026-12-04 (Fri 16:30 ET)

**ALL OK**

## 1. Jobs today

| Workflow | Runs | First | Last | Failed | Slots on time / due | Late or missed slots |
|---|---|---|---|---|---|---|
| kalshi-maker | 102 | 00:00 | 16:30 | 0 | 99/99 |  |
| hl-logger | 19 | 00:07 | 16:07 | 0 | 17/17 |  |
| doge-fv | 18 | 00:03 | 16:03 | 0 | 17/17 |  |
| perp-forward-test | 1 | 10:37 | 10:37 | 0 | 1/1 |  |
| bili-entry | 4 | 08:40 | 16:23 | 0 | 2/2 |  |
| bili-halfday | 2 | 12:15 | 12:32 | 0 | 2/2 |  |
| vix-score | 2 | 08:50 | 16:13 | 0 | 1/1 |  |
| funds | 3 | 05:15 | 15:32 | 0 | 2/2 |  |
| opt-fwd | 2 | 05:25 | 15:40 | 0 | 1/1 |  |
| ftmo-fwd | 2 | 05:41 | 16:20 | 0 | 0/0 |  |
| health | 1 | 16:30 | 16:30 | 0 | 0/0 |  |
| futures-shadow | 1 | 06:03 | 06:03 | 0 | 0/0 |  |
| c237-listings | 17 | 00:05 | 16:05 | 0 | 17/17 |  |
| c238-noon | 1 | 10:55 | 10:55 | 0 | 1/1 |  |
| c239-hourly | 16 | 00:56 | 15:56 | 0 | 16/16 |  |
| c251-gold | 1 | 12:55 | 12:55 | 0 | 1/1 |  |
| c253-ticks | 1 | 13:25 | 13:25 | 0 | 1/1 |  |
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
| c457f-truth | 17 | 00:01 | 16:01 | 0 | 17/17 |  |
| c459f-rain | 17 | 00:11 | 16:11 | 0 | 16/16 |  |
| scheduler | 4 | 01:08 | 10:50 | 0 | 0/0 |  |

## 2. Bond fund + BILI (APACKEYID)

Status ACTIVE, equity $987,851 (prior close $987,334, day +518), cash $935,336, buying power $3,303,475

Orders today:

| Submitted | Symbol | Side | Qty | Filled | Avg price | Type/TIF | Status | Filled at |
|---|---|---|---|---|---|---|---|---|
| 08:40:19 | BILI | sell | 8431 | 8431 | 11.702144 | market/day | filled | 09:33:19 |
| 15:15:23 | IEF | buy | 13 | 13 | 90.89 | market/day | filled | 15:15:25 |
| 15:15:23 | VCIT | sell | 10 | 10 | 78.94 | market/day | filled | 15:15:26 |
| 15:15:24 | BILI | buy | 8431 | 8431 | 11.59 | market/day | filled | 15:15:28 |

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| IEF | -2682 | $-243,713 | -24.7% | $-243,786 | $2,351 |
| VCIT | 3754 | $296,228 | 30.0% | $296,395 | $-3,508 |

## 2. Portable alpha (APACKEYID2)

Status ACTIVE, equity $963,362 (prior close $978,621, day -15,259), cash $686, buying power $2,698,238

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| SPY | 1323 | $962,676 | 99.9% | $962,962 | $-36,276 |

## 3. Strategy logs (today's live rows and each job's own summary)

- bond fund: 15:15:23 state auction, orders [["IEF", 13, "7d7dbd34-8cd0-4213-ba92-23c5678265e0"], ["VCIT", -10, "b9cb4027-dbd7-411a-8356-2922fa4f14ae"]]
- portable alpha: 15:15:24 state core_only, orders []
- BILI entry: 08:40:17 signal -1, gap -0.0187, order 737f4b45-b140-440c-871a-4c431d8aa5ae, short 8431
- BILI exit: 15:15:24 held -8431.0, order 8748ed97-ff2a-418b-acd0-37afaaaff6ae
- Kalshi maker: C66 paper maker summary 2026-12-04 16:20 ET (interim, decides nothing) / weekend  above/below  orders   44 filled   16 mean filled P&L -20.75c t -0.97 | if all filled +23.98c / weekend  range modal  orders   22 filled   17 mean filled P&L -10.88c t -0.78 | if all filled +1.59c / weekday  above/below  orders  184 filled   58 mean filled P&L -8.55c t -0.56 | if all filled +27.53c
- perp forward test: Forward test, perp breakdown short (frozen rule, paper only). Updated 2026-12-04 10:39. Data through 2026-12-03 UTC. / Signals since 2026-10-01: 388 (memes 51, alts 337); open 315; top-trader ratio still pending 0 /  / CLOSED trades (returns before funding):
- futures shadow: Futures shadow log (C91 rule), updated 2026-12-04 06:03 / TY: 2 closed months, total $+209, mean $+104/contract-month / US: 2 closed months, total $-541, mean $-271/contract-month / 2026-10 TYZ26: closed; entry corrected 106.046875 -> 106.109375 (v1.1 date fix) entry 106.109375 exit 106.640625 pnl 495.0
- VIX scoring: C100 VIX forecast forward scoring, 2026-12-04 08:50: 17 scored days, mean QLIKE improvement +0.7774 (positive = VIX helps), VIX better on 88% of days; decision at 250 days
- Hyperliquid logger: last line `2026-12-04 16:08:17 logged 2026-12-04 21:00: 235 coins, 2000 wallets queried in 55s, 4370 positions`

## 4. Errors and warnings

- none

