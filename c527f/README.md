# C527F: forward paper log of three books of prop-firm accounts

**Paper only.** No orders, no logins, nothing is bought. Public Yahoo and Binance data.

**Question:** do these books, run by the same account rules as the simulator but on new days, land inside the range the simulator gives?

**Lists** from study C529 with its amendment A1 (25 December 2026, afternoon: account rules read again and corrected), only accounts a program may trade: P (at most $5,000 of fees), P2 (at most $10,000) and F, every account that adds money on average in the
simulator, up to the limits of each firm. P is the main book. Every book has accounts of its own, so the same kind of account can be in more than one book.

<!-- tables:start -->
### Dates

First day 2026-12-26 (UTC), last day 2027-12-20. Checks: day 14 is 2027-01-08, day 21 is 2027-01-15, then every 30 days from 2027-01-24.

### Books

| Book | Accounts | Fees on day one | Fees at most | Simulated, measured edge: ahead, median, mean | Simulated, no edge: ahead, median, mean |
|---|---|---|---|---|---|
| P | 2 | $1,459 | $4,584 | 63%, $5,009, $11,856 | 56%, $1,792, $7,813 |
| P2 | 2 | $1,510 | $9,576 | 77%, $14,623, $19,570 | 71%, $9,406, $13,794 |
| F | 66 | $58,174 | $406,194 | 82%, $183,428, $220,836 | 71%, $92,217, $123,884 |

### Accounts

| No. | Account | Strategy | Size | Asks for a payout at | Tries | List price | Sale price | Book | Haircut on payouts, measured edge / no edge |
|---|---|---|---|---|---|---|---|---|---|
| 1 | FundingPips 1-Step 100K | I>06_silver_trend*1//I~06_silver_trend*1@3 | 3 | +5% | 2 | $626 | $488.00 | P | 0.80 / 0.75 |
| 2 | Atlas 2-Step Pro 200K | I>06_gas_trend*1//I>06_gas_trend*1@2.22 | 2.5 | +3% | 4 | $833 | $833.00 | P | 0.86 / 0.80 |
| 3 | FundingPips 1-Step 100K | I>06_silver_trend*1//I~06_silver_trend*1@3 | 3 | +5% | 4 | $626 | $488.00 | P2 | 0.80 / 0.75 |
| 4 | Atlas 1-Step Pro 200K | I>06_gas_trend*1//I>06_gas_trend*1@2.22 | 3 | +3% | 8 | $884 | $884.00 | P2 | 0.86 / 0.80 |
| 5 | Atlas 1-Step Pro 200K | I~06_gold_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +1.5% | 8 | $884 | $884.00 | F | 0.83 / 0.77 |
| 6 | Atlas 1-Step Pro 200K | I~06_gold_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +3% | 8 | $884 | $884.00 | F | 0.83 / 0.77 |
| 7 | Atlas 1-Step Pro 200K | 06_gas_trend//I~06_silver_trend*1@2.22 | 3 | +1.5% | 8 | $884 | $884.00 | F | 0.80 / 0.75 |
| 8 | Atlas 1-Step Pro 200K | I>06_gas_trend*1//I>06_gas_trend*1@2.22 | 3 | +3% | 8 | $884 | $884.00 | F | 0.86 / 0.80 |
| 9 | Atlas 1-Step 200K | 06_gas_trend//I~06_fx_trend_fair*1@2.22 | 3 | +5% | 8 | $867 | $867.00 | F | 0.80 / 0.77 |
| 10 | Atlas 1-Step Pro 200K | I~06_gold_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +3% | 8 | $884 | $884.00 | F | 0.83 / 0.77 |
| 11 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $626 | $488.00 | F | 0.80 / 0.75 |
| 12 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $626 | $488.00 | F | 0.80 / 0.75 |
| 13 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $626 | $488.00 | F | 0.80 / 0.75 |
| 14 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $626 | $488.00 | F | 0.80 / 0.75 |
| 15 | Blue Guardian 2-Step 200K | I>06_oil_trend*1//I>06_oil_trend*1@2.22 | 3 | +1.5% | 8 | $930 | $697.50 | F | 0.83 / 0.77 |
| 16 | Blue Guardian 2-Step 200K | I>06_oil_trend*1//I>06_oil_trend*1@2.22 | 3 | +1.5% | 8 | $930 | $697.50 | F | 0.83 / 0.77 |
| 17 | Blue Guardian 2-Step 200K | I>06_gold_trend*1//I>06_gold_trend*1@2.22 | 3 | +3% | 8 | $930 | $697.50 | F | 0.86 / 0.80 |
| 18 | Blue Guardian 2-Step 200K | 06_silver_trend | 3 | +3% | 8 | $930 | $697.50 | F | 0.75 / 0.75 |
| 19 | Blue Guardian 2-Step 200K | 06_silver_trend | 3 | +3% | 8 | $930 | $697.50 | F | 0.75 / 0.75 |
| 20 | Blue Guardian 2-Step 200K | I>06_oil_trend*1//I>06_oil_trend*1@2.22 | 3 | +3% | 8 | $930 | $697.50 | F | 0.83 / 0.77 |
| 21 | AquaFunded 200K | I~06_gold_trend*1 | 2 | +3% | 8 | $947 | $615.55 | F | 0.86 / 0.80 |
| 22 | AquaFunded 200K | I~06_gold_trend*1 | 2 | +1.5% | 8 | $947 | $615.55 | F | 0.86 / 0.80 |
| 23 | AquaFunded 200K | I~06_oil_trend*1 | 2 | +3% | 8 | $947 | $615.55 | F | 0.83 / 0.77 |
| 24 | AquaFunded 200K | I>06_oil_trend*1 | 2 | +3% | 4 | $947 | $615.55 | F | 0.83 / 0.77 |
| 25 | AquaFunded 200K | I~06_silver_trend*1 | 2 | +1.5% | 8 | $947 | $615.55 | F | 0.80 / 0.75 |
| 26 | AquaFunded 200K | I~06_gold_trend*1 | 2 | +3% | 8 | $947 | $615.55 | F | 0.86 / 0.80 |
| 27 | FTMO US 200K | I~06_gold_trend*1//I~06_silver_trend*1@3 | 2.5 | +5% | 8 | $1,249 | $1,249.00 | F | 0.85 / 0.58 |
| 28 | FTMO US 200K | I~06_gold_trend*1//I~06_silver_trend*1@3 | 2.5 | +5% | 8 | $1,249 | $1,249.00 | F | 0.85 / 0.58 |
| 29 | Propr 200K | 06_gas_trend//I>06_gas_trend*1@3 | 3 | +3% | 8 | $1,998 | $1,398.60 | F | 0.83 / 0.88 |
| 30 | Propr 2-Step 100K | X//06_gas_trend@3 | 3 | +3% | 8 | $749 | $524.30 | F | 0.83 / 0.88 |
| 31 | Propr 2-Step 100K | X//06_gas_trend@3 | 3 | +3% | 8 | $749 | $524.30 | F | 0.83 / 0.88 |
| 32 | CFT Ascend 200K | 06_gold_trend//X@3 | 2.5 | +5% | 8 | $1,798 | $1,438.40 | F | 0.85 / 0.88 |
| 33 | CFT Ascend 200K | 06_silver_trend//I~06_silver_trend*1@3 | 2.5 | +5% | 8 | $1,798 | $1,438.40 | F | 0.79 / 0.82 |
| 34 | CFT Ascend 200K | XI | 3 | +5% | 8 | $1,798 | $1,438.40 | F | 0.85 / 0.88 |
| 35 | CFT Ascend 200K | 06_oil_trend//06_oil_trend@3 | 2.22 | +5% | 8 | $1,798 | $1,438.40 | F | 0.85 / 0.85 |
| 36 | CFT 100K | X~06_gold_trend*1//XI@1.33 | 2.5 | +5% | 8 | $660 | $528.00 | F | 0.85 / 0.88 |
| 37 | CFT 50K | 06_silver_trend//06_silver_trend@2.22 | 3 | +1.5% | 8 | $389 | $311.20 | F | 0.86 / 0.86 |
| 38 | CFT 50K | 06_gold_trend//06_silver_trend@2.22 | 2.5 | +1.5% | 8 | $389 | $311.20 | F | 0.86 / 0.86 |
| 39 | CFT 50K | 06_silver_trend//XI@1.33 | 2.5 | +5% | 4 | $389 | $311.20 | F | 0.85 / 0.86 |
| 40 | City Traders 100K | I>06_fx_trend_fair*1//I~06_fx_trend_fair*1@3 | 3 | +5% | 8 | $549 | $466.65 | F | 0.80 / 0.74 |
| 41 | City Traders 100K | I>06_fx_trend_fair*1//I~06_fx_trend_fair*1@3 | 3 | +5% | 8 | $549 | $466.65 | F | 0.80 / 0.74 |
| 42 | Goat 2-Step 100K | I>06_oil_trend*1//I>06_oil_trend*1@1.33 | 3 | +1.5% | 4 | $497 | $248.50 | F | 0.83 / 0.77 |
| 43 | Goat 2-Step 100K | I>06_gold_trend*1//I>06_gold_trend*1@1.33 | 3 | +3% | 8 | $497 | $248.50 | F | 0.86 / 0.80 |
| 44 | Goat 2-Step 100K | I>06_oil_trend*1//I>06_oil_trend*1@1.33 | 3 | +3% | 8 | $497 | $248.50 | F | 0.83 / 0.77 |
| 45 | Goat 2-Step 100K | I>06_oil_trend*1//I>06_oil_trend*1@1.33 | 3 | +3% | 8 | $497 | $248.50 | F | 0.83 / 0.77 |
| 46 | Goat 2-Step 100K | I~06_gold_trend*0.5//I~06_gold_trend*0.5@1.67 | 3 | +3% | 2 | $497 | $248.50 | F | 0.86 / 0.80 |
| 47 | Goat 2-Step 100K | 06_silver_trend//06_silver_trend@1.33 | 3 | +3% | 2 | $497 | $248.50 | F | 0.75 / 0.75 |
| 48 | Goat 2-Step 100K | I~06_gold_trend*1//I~06_gold_trend*1@1 | 2.22 | +3% | 2 | $497 | $248.50 | F | 0.86 / 0.80 |
| 49 | Velotrade 100K | 06_gas_trend | 3 | +3% | 8 | $769 | $461.40 | F | 0.78 / 0.78 |
| 50 | Velotrade 100K | 06_gas_trend | 3 | +3% | 8 | $769 | $461.40 | F | 0.78 / 0.78 |
| 51 | Velotrade 100K | 06_gas_trend//06_gas_trend@3 | 2.5 | +5% | 4 | $769 | $461.40 | F | 0.78 / 0.78 |
| 52 | Velotrade 100K | 06_silver_trend//06_gas_trend@3 | 2.5 | +3% | 8 | $769 | $461.40 | F | 0.75 / 0.75 |
| 53 | Velotrade 100K | 06_gas_trend//06_gas_trend@3 | 2.5 | +5% | 2 | $769 | $461.40 | F | 0.78 / 0.78 |
| 54 | SFX Instant Flex 100K | I>06_silver_trend*1 | 0.8 | +1.5% | 8 | $999 | $399.60 | F | 0.80 / 0.75 |
| 55 | SFX Instant Flex 100K | 06_gas_trend | 0.6 | +1.5% | 8 | $999 | $399.60 | F | 0.80 / 0.80 |
| 56 | SFX Instant Flex 100K | XI | 0.4 | +1.5% | 8 | $999 | $399.60 | F | 0.86 / 0.80 |
| 57 | SFX Instant Flex 100K | X~06_gold_trend*1 | 0.4 | +1.5% | 8 | $999 | $399.60 | F | 0.86 / 0.80 |
| 58 | FunderPro 200K | I>06_fx_trend_fair*1 | 3 | +3% | 8 | $1,565 | $1,564.55 | F | 0.81 / 0.74 |
| 59 | Hyro One 200K | X | 1.33 | +1.5% | 8 | $1,299 | $1,169.10 | F | 0.61 / 0.38 |
| 60 | Hypernova Standard 100K | I>06_gas_trend*1 | 2.5 | +3% | 8 | $1,350 | $1,350.00 | F | 0.83 / 0.88 |
| 61 | Hypernova Standard 100K | X//X@1.33 | 1.67 | +1.5% | 8 | $1,350 | $1,350.00 | F | 0.83 / 0.88 |
| 62 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 63 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 64 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 65 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 66 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 67 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 68 | Instant Funding Pro 100K | I~06_silver_trend*1//I>06_silver_trend*1@1.33 | 1.33 | +3% | 1 | $714 | $713.90 | F | 0.80 / 0.75 |
| 69 | Lark Career 100K | I>06_silver_trend*1//06_silver_trend@2.22 | 3 | +1.5% | 8 | $880 | $836.00 | F | 0.75 / 0.75 |
| 70 | FTM 2-Step Plus 200K | I>06_gold_trend*1//I>06_silver_trend*1@2.22 | 2.22 | +5% | 1 | $1,748 | $873.75 | F | 0.80 / 0.75 |

### Most money at one firm

A firm that sets no limit on evaluations gets the study's own: twice its limit on funded money.

| Firm | Funded | In evaluations | Both together | Profit a person may make a day |
|---|---|---|---|---|
| AquaFunded | $400,000 | no limit | no limit | no limit |
| Atlas Funded | $400,000 | no limit | no limit | no limit |
| Blue Guardian | $400,000 | no limit | no limit | no limit |
| CFT Ascend | no limit | no limit | no limit | no limit |
| City Traders Imperium | $200,000 | $200,000 | $200,000 | no limit |
| Crypto Fund Trader | $300,000 | no limit | no limit | $10,000 |
| FTMO US | $400,000 | $400,000 | $400,000 | no limit |
| Funded Trader Markets | $200,000 | $200,000 | $200,000 | no limit |
| FunderPro | $200,000 | $200,000 | $200,000 | no limit |
| FundingPips | $400,000 | $400,000 | $400,000 | no limit |
| Goat Funded Trader | $400,000 | no limit | no limit | no limit |
| Hypernova | $200,000 | $200,000 | $200,000 | $10,000 |
| HyroTrader | $200,000 | $400,000 | no limit | no limit |
| Instant Funding | $750,000 | $750,000 | $750,000 | no limit |
| Lark Funding | $200,000 | no limit | no limit | $10,000 |
| Propr | $300,000 | $200,000 | no limit | no limit |
| SFX Funded | $500,000 | no limit | no limit | no limit |
| Velotrade | $200,000 | no limit | no limit | no limit |

### Plan rules used

| Account | Targets | Loss limit | Firm's daily limit, counted from | The program closes the day at | First payout, next ones | Share paid out | Other rules |
|---|---|---|---|---|---|---|---|
| FundingPips 1-Step 100K | +12% | 12% | 3%, the higher of both | -1.8% | after 14 days, then every 14 | 80% | position at most 1x crypto, 5x index, 5x metal, 5x energy, 30x fx; $10 taken from every payout |
| Atlas 2-Step Pro 200K | +7%, then +4% | 8% | none | -3%; funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 2 trading days per step; 2 days of +0.5% per step and payout; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| Atlas 1-Step Pro 200K | +8% | 6% | none | -3%; funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of +0.5% per step and payout; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| Atlas 1-Step 200K | +10% | 7% | 4%, the higher of both | -2.4%; funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of +0.5% per step and payout; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| Blue Guardian 2-Step 200K | +8%, then +4% | 8% | 4%, the higher of both | -2.4%; funded also at 1.8% open loss | after 14 days, then every 14 | 82.5% | 3 trading days per step; 3 days of +0.5% per step and payout; payout at most $10,000, for the first 2; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| AquaFunded 200K | +8%, then +5% | 8% | 5%, the higher of both | -3%; funded also at 1.8% open loss | after 14 days, then every 14 | 87.3% | 3 trading days per step; 3 days of +0.5% per step and payout; payout at most $10,000, for the first 2; fee back with payout 4; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| FTMO US 200K | +10%, then +5% | 10% | 5%, balance | -3% | after 14 days, then every 14 | 80% | 4 trading days per step; fee back with payout 1; position at most 1x crypto, 15x index, 9x metal, 9x energy, 30x fx |
| Propr 200K | +10% | 6% | 3%, balance | -1.8% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 5x energy, 25x fx |
| Propr 2-Step 100K | +5%, then +10% | 8% | 5%, balance | -3% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 5x energy, 25x fx |
| CFT Ascend 200K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 85.5% | 5 trading days per step; position at most 5x crypto, 20x index, 30x metal, 30x energy, 30x fx; passing pays $7,980 once, then the account ends |
| CFT 100K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 76% | 5 trading days per step; position at most 5x crypto, 20x index, 30x metal, 30x energy, 30x fx |
| CFT 50K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 76% | 5 trading days per step; position at most 5x crypto, 20x index, 30x metal, 30x energy, 30x fx |
| City Traders 100K | +10%, then +5% | 10% | 5%, balance | -3% | after 10 days, then every 30 | 80% | 3 trading days per step; 3 days of +0.5% per step and payout; position at most 1x crypto, 10x index, 10x metal, 10x energy, 30x fx |
| Goat 2-Step 100K | +8%, then +6% | 10% | 4%, the higher of both | -2.4%; funded also at 0.9% open loss | after 14 days, then every 14 | 77.6% | 3 trading days per step; 3 days of +0.5% per step and payout; payout at most $6,000, for the first 2; firm closes funded trades at 1% open loss, 4 strikes end the account, the first cuts the share paid out to 40%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; no payout while the worst day since the last one is larger than the best |
| Velotrade 100K | +10%, then +5% | 10% | 5%, the higher of both | -3% | after 14 days, then every 7 | 80% | 5 trading days per step; 5 days of +0.8% per step and before the first payout; payout at most $15,380, for the first 2, the rest is lost; position at most 5x crypto, 5x index, 5x metal, 2x energy, 5x fx |
| SFX Instant Flex 100K |  | 5% | 2%, the higher of both | -1.2%; funded also at 0.9% open loss | after 14 days, then every 14 | 85% | 7 days of +0.75% per step and payout; payout at most $5,000; firm closes funded trades at 1% open loss, 2 strikes end the account, the first cuts the share paid out to 40%; position at most 2x crypto, 10x index, 10x metal, 10x energy, 30x fx; loss limit counted again after every payout |
| FunderPro 200K | +10%, then +5% | 10% | 5%, balance | -3% | after 14 days, then every 14 | 90% | 4 trading days per step; position at most 0.2x crypto, 2x index, 2x metal, 2x energy, 6x fx |
| Hyro One 200K | +10% | 8% | 4%, equity | -2.4% | after 0 days, then every 1 | 80% | 3 trading days per step; payout at most $10,000, the rest is lost; fee back with payout 1; position at most 2x crypto |
| Hypernova Standard 100K | +10% | 7% | 4%, balance | -2.4% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 1x energy, 10x fx |
| Instant Funding Pro 100K | +10% | 8% | 3%, the higher of both | -1.35% | after 14 days, then every 7 | 80% | 3 trading days per step; position at most 1x crypto, 10x index, 8x metal, 10x energy, 30x fx; best day at most 40% of a payout |
| Lark Career 100K | +10% | 7% | 5%, balance | -1.5% | after 14 days, then every 14 | 80% | position at most 1.5x crypto, 7.5x index, 2.5x metal, 3.75x energy, 15x fx; $40 taken from every payout |
| FTM 2-Step Plus 200K | +8%, then +5% | 10% | 4%, the higher of both | -2.4%; funded also at 0.9% open loss | after 14 days, then every 14 | 66.5% | 3 trading days per step; 5 days of +0.5% per step and payout; fee back with payout 3; firm closes funded trades at 1% open loss, 9 strikes end the account, the first cuts the share paid out to 35%; position at most 5x crypto, 10x index, 30x metal, 10x energy, 100x fx |

### Strategies in use

| Strategy | What it is | Edge |
|---|---|---|
| 06_gas_trend | natural gas trend | none proven |
| 06_gold_trend | gold trend | none proven |
| 06_oil_trend | crude oil trend | none proven |
| 06_silver_trend | silver trend | none proven |
| I>06_fx_trend_fair*1 | US index swing: S&P 500 and Nasdaq 100 + currency trend: euro, pound, yen, Australian dollar while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I>06_gas_trend*1 | US index swing: S&P 500 and Nasdaq 100 + natural gas trend while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I>06_gold_trend*1 | US index swing: S&P 500 and Nasdaq 100 + gold trend while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I>06_oil_trend*1 | US index swing: S&P 500 and Nasdaq 100 + crude oil trend while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I>06_silver_trend*1 | US index swing: S&P 500 and Nasdaq 100 + silver trend while the index rule is flat | measured for the coins or the index part, none proven for the rest |
| I~06_fx_trend_fair*1 | US index swing: S&P 500 and Nasdaq 100 + currency trend: euro, pound, yen, Australian dollar | measured for the coins or the index part, none proven for the rest |
| I~06_gold_trend*0.5 | US index swing: S&P 500 and Nasdaq 100 + half a unit of gold trend | measured for the coins or the index part, none proven for the rest |
| I~06_gold_trend*1 | US index swing: S&P 500 and Nasdaq 100 + gold trend | measured for the coins or the index part, none proven for the rest |
| I~06_oil_trend*1 | US index swing: S&P 500 and Nasdaq 100 + crude oil trend | measured for the coins or the index part, none proven for the rest |
| I~06_silver_trend*1 | US index swing: S&P 500 and Nasdaq 100 + silver trend | measured for the coins or the index part, none proven for the rest |
| X | coins: BTC and ETH trend | measured in earlier studies |
| XI | coins: BTC and ETH trend + US index swing: S&P 500 and Nasdaq 100 | measured in earlier studies |
| X~06_gold_trend*1 | coins: BTC and ETH trend + gold trend | measured for the coins or the index part, none proven for the rest |

### Simulated range of the gain (after the haircut, list prices), 10% / 50% / 90% of the paths

| Day | P, measured edge | P, no edge | F, measured edge | F, no edge |
|---|---|---|---|---|
| 30 | -$2,918 / -$2,085 / -$1,459 | -$2,918 / -$2,085 / -$1,459 | -$95,771 / -$75,745 / -$57,597 | -$97,109 / -$76,955 / -$59,537 |
| 60 | -$3,751 / -$2,292 / $5,601 | -$3,751 / -$2,918 / $4,068 | -$123,075 / -$82,192 / -$116 | -$127,716 / -$88,252 / -$16,856 |
| 90 | -$4,584 / -$2,918 / $13,114 | -$4,584 / -$2,918 / $9,891 | -$138,964 / -$67,574 / $66,643 | -$147,824 / -$81,823 / $35,403 |
| 120 | -$4,584 / -$2,085 / $18,971 | -$4,584 / -$2,918 / $14,625 | -$148,185 / -$45,002 / $133,375 | -$161,696 / -$69,942 / $84,780 |
| 150 | -$4,584 / $1,333 / $23,526 | -$4,584 / -$693 / $18,246 | -$150,340 / -$20,426 / $188,860 | -$168,183 / -$55,625 / $127,316 |
| 180 | -$4,584 / $2,220 / $27,398 | -$4,584 / $479 / $21,250 | -$143,592 / $9,731 / $244,400 | -$167,263 / -$39,223 / $167,217 |
| 210 | -$4,584 / $3,086 / $30,291 | -$4,584 / $981 / $23,678 | -$136,418 / $39,379 / $301,131 | -$164,045 / -$19,416 / $203,602 |
| 240 | -$4,584 / $3,938 / $33,238 | -$4,584 / $1,411 / $25,624 | -$117,572 / $78,023 / $368,239 | -$150,857 / $9,888 / $255,902 |
| 270 | -$4,584 / $4,513 / $35,328 | -$4,584 / $1,618 / $27,192 | -$92,010 / $118,759 / $438,188 | -$129,957 / $45,892 / $309,966 |
| 300 | -$4,584 / $4,838 / $36,927 | -$4,584 / $1,743 / $28,389 | -$75,945 / $149,471 / $486,881 | -$115,593 / $69,359 / $346,609 |
| 330 | -$4,584 / $4,926 / $38,455 | -$4,584 / $1,779 / $28,875 | -$63,002 / $169,136 / $522,503 | -$108,634 / $83,956 / $373,325 |
| 360 | -$4,584 / $5,009 / $39,478 | -$4,584 / $1,792 / $29,142 | -$57,351 / $183,428 / $550,060 | -$103,632 / $92,217 / $390,846 |

Book P ends ahead in 63% of the simulated years with the measured edge and in 56% with no edge, so a good result is only 1.1 times as likely with the edge as without it.
<!-- tables:end -->

- **Measured edge / no edge:** the simulator's two cases. In the first, coins and index keep part of the edge measured in earlier studies (three
  quarters on average, with its uncertainty). In the second, no strategy has an edge. The oil, gas, metal and currency trends have no edge in either case.
- **Haircut:** the factor by which the simulator cuts every payout, for things its daily engine cannot see (and, for strategies without proven edge, for luck in
  the years it was built on). The simulator also lets firms fail and refuse payouts.
- **The range is kind:** it uses real days of 2021-26, the years the lists were chosen on.

## Registration (frozen 25 December 2026, before the first day; lists and rules replaced the same afternoon, also before the first day)
- **Window:** 360 UTC days from the first full UTC day after the merge. The start is one line in `book.json` (`start`). If the merge comes later than that day, move
  it and run `freeze.py` again: days that are already known are no forward test.
- **Main number:** gain of book P after 360 days, payouts received minus fees, at list prices.
- **Compared with the range:** the same gain with payouts cut by the haircut (`gain_after_haircut`), because the range has it too.
- **Good result:** P is above zero after the haircut on day 360 and the monthly check never failed. **Bad result:** anything else.

| Check | When | What | Failed if |
|---|---|---|---|
| Operations | day 14 | every day logged once, day-one purchases as listed, every red run explained | a day is missing or logged twice |
| Files | day 21 | `test_c527f.py --files DIR` calculates every account, event and book again from `tape.csv`; a replay from the start date gives the same tape | any difference without a data reason |
| Range | every 30 days | gain after haircut against the simulated lines (`summary.md`) | F is below its 10% line at two checks in a row |

- **Why F for the range:** the 10% line of P is close to losing every fee, so P can hardly fall below it.
- **What one path cannot show:** whether there is an edge, because a book without any edge also ends ahead in about half of the simulated years (line below the last
  table). The three books hold the same strategies, so they count as about one observation.
- **No proven edge:** the oil, gas, silver, gold, copper and currency trends were added for spread, not because they are known to earn money.
- **No retuning.** Lists, sizes, prices and rules stay as they are. Any change, bug fixes included, is a dated amendment here and in `book.json`. The job refuses to run
  when `book.json` or the borrowed C450F / C348F code changes without one. Accounts cannot be added or removed: that needs a new log.

## Amendments
None since the first day. **Before the first day** (25 December 2026, afternoon): the lists and plan rules of the morning (commit 17413a11) were replaced, because two outside checks and a second reading of every
firm's pages found wrong account rules (study C529, amendment A1). The account engine changed with them: a payout is requested and sized by what is left after closing the position; an account that had its last allowed
payout is bought again like a lost one; new rules for a fixed fee per payout, no payout while the worst day is larger than the best, a best day that counts for the life of the account, and a fixed sum for passing.
Nothing had been logged before.

## Rules that are logged
- **Strategy days** (`tape.csv`), one row per calendar date and strategy at size 1. An account holds its strategy times its size, less where the firm's leverage limit is lower (all markets in an account share one margin).
  - *Coins (X):* BTC and ETH trend from C348F, decided at 00:00 UTC, changed at 01:00 UTC. Binance perpetual hours and funding.
  - *Index (I):* S&P 500 and Nasdaq 100 swing from C450F, changed at the US close that decides it. Cash index while New York trades, futures outside those hours.
  - *Both (XI):* the two added up.
  - *Mixes (I~06_gold_trend\*0.5):* both rules in one account, the second at the stated share. The worst points of the parts in the same hour add up in full.
  - *Switch (I>06_gold_trend\*1):* the trend is held only while the index rule is flat. A trend is chosen at a settlement hours before that day's US close, so it knows the index
    position after the close before that one: both can overlap for a day, and the account is empty for a day after an index trade ends.
  - *Trends (06_...):* sign of the 21, 63 and 252-day change over volatility, decided at one settlement and held to the next. Days of a contract change are cleaned as
    in the simulator: crude takes Brent's change, gas counts zero, currencies lose a month of the interest difference.
  - *Two strategies (A//B@3):* A until the evaluation is passed, B at size 3 once the account is funded.
- **Accounts:** the simulator's `acct9.c`, one path, with saved state. Purchase on day one, again 5 days after an account is lost while tries are left, none after day 226.
- **Target reached, days missing:** when an evaluation reaches its target before its minimum of trading days or good days is complete, everything is closed. Missing good days are collected with a small
  position (at most 0.8 units) that is closed as soon as the day counts, missing trading days with one token trade a day.
- **Firm limits:** each firm allows one person only so much funded money and evaluation money, and one firm cuts the profit of a person above $10,000 a day (table above). A place that is lost during a day is
  free from the next morning. An account that passes while the funded money is used up waits, flat, until
  a place is free; a purchase waits until evaluation money is free. The order of the list decides who goes first.
- **Stops and targets** are checked hour by hour, the worst point of an hour before its best. A stop fills at its level or at that hour's open, whichever is worse, plus
  3% of the stop distance and slippage. The account then stays flat for the day.
- **Payouts** are requested as soon as the plan allows, counted on what is left after closing the position, and arrive 10 days later. The account trades again on that day. After its last allowed payout an
  account ends and is bought again after 5 days, like a lost one, while tries are left.
- **Opening costs:** an account that was flat pays for opening the whole position, after a purchase, a stop, a payout or a passed step. Closing at the target or before a payout costs money too.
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
- **Same days, both engines (1 October to 17 November 2026, older version of both with the 19 accounts of study C527):** 15 of the 19 end in the same stage. Four do not: gas (10) reached its target before the day's dip, silver (5) has a
  daily low on Yahoo below all its hours, gold (7) missed its stop by a hair, and oil (2) opened its three parts later because of a weekend.
- **Taken over from the simulator:** a new account, or one that was stopped the day before, takes over the strategy's running position. Positions change at the price that decides them (index: US close, trends: settlement).
- **Interest rates for currencies** are frozen at the last month published on 24 December 2026; the dollar rate goes on with Yahoo's 13-week bill.

## What a paper log cannot see
Approval by the firm, bans on programs or on the same trade in two accounts, news rules (on Fed days all orders due between 13:55 and 15:00 New York time would go in at 15:00; FTMO US index
orders before a weekend at 14:55), the smallest-size trade that keeps an account open after 25 quiet days, refused payouts, changed prices and rules, wider spreads at night, trades a few minutes after
the price that decides them, and each firm's own reset hour (here 00:00 UTC, or the settlement for futures strategies).

## Tests
- `python3 c527f/test_c527f.py` (runs before every log): the payout rules on made-up accounts; every account of the books equals the simulator to the cent on 100 random years, with and without price jumps, in
  the evaluation and funded stages; groups of accounts that share one firm's limits; mixes and the switch; hourly stops; daily, repeated, late and interrupted runs and a closed data hole give the same files; 360 days calculated again from `tape.csv`.
- `--live` also replays from 1 October 2026 twice with public data.
- `freeze.py` is a developer tool that fills `book.json`, the test data and the tables above from the private research lab.

Research only, not advice.
