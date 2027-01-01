# Paper strategies health report 2026-12-11 (Fri 16:30 ET)

**ALL OK**

## 1. Jobs today

| Workflow | Runs | First | Last | Failed | Slots on time / due | Late or missed slots |
|---|---|---|---|---|---|---|
| kalshi-maker | 101 | 00:00 | 16:30 | 0 | 99/99 |  |
| hl-logger | 18 | 00:07 | 16:07 | 0 | 17/17 |  |
| doge-fv | 18 | 00:03 | 16:03 | 0 | 17/17 |  |
| perp-forward-test | 2 | 02:47 | 10:37 | 0 | 1/1 |  |
| bili-entry | 4 | 01:08 | 09:02 | 0 | 2/2 |  |
| bili-halfday | 3 | 03:02 | 12:32 | 0 | 2/2 |  |
| vix-score | 2 | 01:12 | 08:50 | 0 | 1/1 |  |
| funds | 3 | 04:44 | 15:32 | 0 | 2/2 |  |
| opt-fwd | 2 | 04:51 | 15:40 | 0 | 1/1 |  |
| ftmo-fwd | 2 | 05:56 | 16:20 | 0 | 0/0 |  |
| health | 1 | 16:30 | 16:30 | 0 | 0/0 |  |
| futures-shadow | 1 | 06:34 | 06:34 | 0 | 0/0 |  |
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
| c468f-zillow | 1 | 09:15 | 09:15 | 0 | 1/1 |  |
| c470f-newlistings | 8 | 00:40 | 14:40 | 0 | 8/8 |  |
| scheduler | 4 | 03:57 | 15:28 | 0 | 0/0 |  |

## 2. Bond fund + BILI (APACKEYID)

Status ACTIVE, equity $985,432 (prior close $987,621, day -2,189), cash $929,512, buying power $3,301,755

Orders today:

| Submitted | Symbol | Side | Qty | Filled | Avg price | Type/TIF | Status | Filled at |
|---|---|---|---|---|---|---|---|---|
| 08:40:25 | BILI | buy | 8097 | 8097 | 12.903537 | market/day | filled | 09:32:44 |
| 15:15:20 | IEF | buy | 32 | 32 | 91.81 | market/day | filled | 15:15:21 |
| 15:15:20 | VCIT | sell | 12 | 12 | 79.31 | market/day | filled | 15:15:24 |
| 15:15:22 | BILI | sell | 8097 | 8097 | 12.81 | market/day | filled | 15:15:28 |

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| IEF | -2603 | $-238,695 | -24.2% | $-239,002 | $119 |
| VCIT | 3731 | $294,615 | 29.9% | $295,968 | $-3,280 |

## 2. Portable alpha (APACKEYID2)

Status ACTIVE, equity $935,953 (prior close $931,401, day +4,551), cash $671, buying power $2,621,472

Orders today:

none

Positions:

| Symbol | Qty | Market value | % equity | Today's target $ | Unrealized P&L |
|---|---|---|---|---|---|
| SPY | 1323 | $935,282 | 99.9% | $934,180 | $-63,635 |

## 3. Strategy logs (today's live rows and each job's own summary)

- bond fund: 15:15:20 state flat, orders [["IEF", 32, "ef8f64e9-fbf3-409f-a055-8b6391a24a03"], ["VCIT", -12, "5bc4fa97-b544-4944-8595-5ebaae8693cd"]]
- portable alpha: 15:15:21 state core_only, orders []
- BILI entry: 08:40:24 signal 1, gap 0.02361, order 33b2e0d9-e50b-448c-83a5-a33f3d097cd3, long 8097
- BILI exit: 15:15:22 held 8097.0, order b7750468-0d79-4c3d-8b03-06eb75576baf
- Kalshi maker: C66 paper maker summary 2026-12-11 16:20 ET (interim, decides nothing) / weekend  above/below  orders   51 filled   22 mean filled P&L -13.36c t -0.86 | if all filled +21.69c / weekend  range modal  orders   26 filled   21 mean filled P&L -12.38c t -1.17 | if all filled -1.54c / weekday  above/below  orders  207 filled   71 mean filled P&L -3.69c t 0.07 | if all filled +28.12c
- perp forward test: Forward test, perp breakdown short (frozen rule, paper only). Updated 2026-12-11 10:38. Data through 2026-12-10 UTC. / Signals since 2026-10-01: 483 (memes 62, alts 421); open 367; top-trader ratio still pending 0 /  / CLOSED trades (returns before funding):
- futures shadow: Futures shadow log (C91 rule), updated 2026-12-11 06:34 / TY: 2 closed months, total $+209, mean $+104/contract-month / US: 2 closed months, total $-541, mean $-271/contract-month / 2026-10 TYZ26: closed; entry corrected 106.046875 -> 106.109375 (v1.1 date fix) entry 106.109375 exit 106.640625 pnl 495.0
- VIX scoring: C100 VIX forecast forward scoring, 2026-12-11 08:50: 22 scored days, mean QLIKE improvement +0.5806 (positive = VIX helps), VIX better on 82% of days; decision at 250 days
- Hyperliquid logger: last line `2026-12-11 16:08:40 logged 2026-12-11 21:00: 235 coins, 2000 wallets queried in 69s, 4259 positions`

## 4. Errors and warnings

- none

