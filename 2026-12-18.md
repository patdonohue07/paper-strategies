# Paper strategies health report 2026-12-18 (Fri 16:30 ET)

**ALL OK**

## 1. Jobs today

| Workflow | Runs | First | Last | Failed | Slots on time / due | Late or missed slots |
|---|---|---|---|---|---|---|
| kalshi-maker | 103 | 00:00 | 16:30 | 0 | 99/99 |  |
| hl-logger | 20 | 00:07 | 16:07 | 0 | 17/17 |  |
| doge-fv | 18 | 00:03 | 16:03 | 0 | 17/17 |  |
| perp-forward-test | 2 | 10:37 | 14:59 | 0 | 1/1 |  |
| bili-entry | 4 | 08:40 | 12:59 | 0 | 2/2 |  |
| bili-halfday | 3 | 12:15 | 15:29 | 0 | 2/2 |  |
| vix-score | 2 | 08:50 | 12:54 | 0 | 1/1 |  |
| funds | 2 | 15:15 | 15:32 | 0 | 2/2 |  |
| opt-fwd | 1 | 15:40 | 15:40 | 0 | 1/1 |  |
| ftmo-fwd | 1 | 16:20 | 16:20 | 0 | 0/0 |  |
| health | 1 | 16:30 | 16:30 | 0 | 0/0 |  |
| futures-shadow | 0 | | | | 0/0 |  |
| c238-noon | 1 | 10:55 | 10:55 | 0 | 1/1 |  |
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
| c457f-truth | 17 | 00:01 | 16:01 | 0 | 17/17 |  |
| c459f-rain | 17 | 00:11 | 16:11 | 0 | 16/16 |  |
| c468f-zillow | 1 | 09:15 | 09:15 | 0 | 1/1 |  |
| c486f-vixdip | 0 | | | | 0/0 |  |
| shop-monitor | 33 | 00:05 | 16:05 | 0 | 33/33 |  |
| c470f-newlistings | 8 | 00:40 | 14:40 | 0 | 8/8 |  |
| scheduler | 6 | 01:47 | 14:22 | 0 | 0/0 |  |

## 2. Bond fund + BILI (APACKEYID)

Status ACTIVE, equity $986,548 (prior close $985,157, day +1,391), cash $927,031, buying power $3,060,847

Orders today:

| Submitted | Symbol | Side | Qty | Filled | Avg price | Type/TIF | Status | Filled at |
|---|---|---|---|---|---|---|---|---|
| 15:15:21 | IEF | sell | 11 | 11 | 90.97 | market/day | filled | 15:15:24 |
| 15:15:22 | VCIT | sell | 3 | 3 | 78.85 | market/day | filled | 15:15:23 |

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| IEF | -2597 | $-236,067 | -23.9% | $-236,325 | $2,184 |
| SPY270219P00620000 | -1 | $-227 | -0.0% |  | $173 |
| VCIT | 3753 | $295,811 | 30.0% | $295,955 | $-3,805 |

## 2. Portable alpha (APACKEYID2)

Status ACTIVE, equity $962,642 (prior close $952,098, day +10,544), cash $675, buying power $2,696,208

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| SPY | 1323 | $961,967 | 99.9% | $962,172 | $-36,888 |

## 3. Strategy logs (today's live rows and each job's own summary)

- bond fund: 15:15:22 state auction, orders [["IEF", -11, "b5c1a885-3c32-4905-8ee4-8a51533d2e6d"], ["VCIT", -3, "2acb34eb-a064-486e-8d3a-b90955b2d47a"]]
- portable alpha: 15:15:23 state core_only, orders []
- BILI entry: 08:40:30 signal 0, gap 0.00258, order , 
- BILI exit: 15:15:23 held 0.0, order none
- Kalshi maker: C66 paper maker summary 2026-12-18 16:30 ET (interim, decides nothing) / weekend  above/below  orders   53 filled   23 mean filled P&L -12.57c t -0.81 | if all filled +21.47c / weekend  range modal  orders   30 filled   22 mean filled P&L -11.45c t -1.07 | if all filled +1.80c / weekday  above/below  orders  241 filled   83 mean filled P&L -2.63c t 0.23 | if all filled +28.54c
- perp forward test: Forward test, perp breakdown short (frozen rule, paper only). Updated 2026-12-18 15:03. Data through 2026-12-17 UTC. / Signals since 2026-10-01: 512 (memes 65, alts 447); open 359; top-trader ratio still pending 0 /  / CLOSED trades (returns before funding):
- futures shadow: Futures shadow log (C91 rule), updated 2026-12-17 20:29 / TY: 2 closed months, total $+209, mean $+104/contract-month / US: 2 closed months, total $-541, mean $-271/contract-month / 2026-10 TYZ26: closed; entry corrected 106.046875 -> 106.109375 (v1.1 date fix) entry 106.109375 exit 106.640625 pnl 495.0
- VIX scoring: C100 VIX forecast forward scoring, 2026-12-18 08:50: 27 scored days, mean QLIKE improvement +0.4266 (positive = VIX helps), VIX better on 81% of days; decision at 250 days
- Hyperliquid logger: last line `2026-12-18 16:08:29 logged 2026-12-18 21:00: 235 coins, 2000 wallets queried in 53s, 4290 positions`

## 4. Errors and warnings

- none

