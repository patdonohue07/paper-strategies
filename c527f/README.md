# C527F: forward paper log of three books of prop-firm accounts

**Paper only.** No orders, no logins, nothing is bought. Public Yahoo and Binance data.

**Question:** do these books, run by the same account rules as the simulator but on new days, land inside the range the simulator gives?

**Lists** from study C529 with its amendments A1 to A4 (25 to 27 December 2026: account rules read again and corrected, lists built again, days counted as the firms count them, every market of an account on its own books), only accounts a program may trade: P (at most $5,000 of fees), P2 (at most $10,000) and F, every account that adds money on average in the
simulator, up to the limits of each firm. P is the main book. Every book has accounts of its own, so the same kind of account can be in more than one book.
The three books are alternatives, not parts of one plan: bought together they would exceed what some firms allow one person.

<!-- tables:start -->
### Dates

First day 2026-12-28 (UTC), last day 2027-12-22. Checks: day 14 is 2027-01-10, day 21 is 2027-01-17, then every 30 days from 2027-01-26.

### Books

| Book | Accounts | Fees on day one | Fees at most | Simulated, measured edge: ahead, median, mean | Simulated, no edge: ahead, median, mean |
|---|---|---|---|---|---|
| P | 2 | $1,650 | $4,949 | 58%, $3,004, $10,183 | 50%, $190, $6,492 |
| P2 | 2 | $1,784 | $9,687 | 64%, $8,846, $16,579 | 59%, $5,079, $11,265 |
| F | 55 | $47,318 | $352,738 | 82%, $178,967, $208,789 | 71%, $90,411, $116,571 |

The simulated columns come from the 6,120 training paths. The final check of study C529 on 12,240 new paths gave these averages (75% of measured edge plus estimation uncertainty / half the edge / no edge / stress): P +$10,216 / +$8,797 / +$6,367 / +$2,706; P2 +$16,814 / +$14,808 / +$11,345 / +$4,951; F +$208,487 / +$176,672 / +$115,929 / +$4,722. Stress means half the edge, double costs, payouts after 21 days and one request in ten refused.

### Accounts

| No. | Account | Strategy | Size | Asks for a payout at | Tries | List price | Sale price | Book | Haircut on payouts, measured edge / no edge |
|---|---|---|---|---|---|---|---|---|---|
| 1 | FundingPips 1-Step 100K | I>06_silver_trend*1//I~06_silver_trend*1@3 | 3 | +5% | 3 | $733 | $571.40 | P | 0.80 / 0.75 |
| 2 | Atlas 2-Step 200K | I>06_gas_trend*1//I>06_gas_trend*1@2.22 | 3 | +3% | 3 | $917 | $917.00 | P | 0.86 / 0.80 |
| 3 | Atlas 1-Step 200K | 06_gas_trend//I>06_silver_trend*1@2.22 | 3 | +3% | 8 | $867 | $867.00 | P2 | 0.80 / 0.75 |
| 4 | Atlas 2-Step 200K | I>06_gas_trend*1//I>06_gas_trend*1@2.22 | 3 | +3% | 3 | $917 | $917.00 | P2 | 0.86 / 0.80 |
| 5 | Atlas 1-Step 200K +split | I>06_gas_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +3% | 8 | $1,040 | $1,040.40 | F | 0.83 / 0.77 |
| 6 | Atlas 1-Step 200K +split | I>06_gas_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +5% | 8 | $1,040 | $1,040.40 | F | 0.83 / 0.77 |
| 7 | Atlas 1-Step Pro 200K | I>06_gold_trend*1//I~06_fx_trend_fair*1@2.22 | 2.5 | +5% | 8 | $884 | $884.00 | F | 0.83 / 0.77 |
| 8 | Atlas 1-Step 200K +split | 06_gas_trend//I~06_fx_trend_fair*1@2.22 | 3 | +5% | 8 | $1,040 | $1,040.40 | F | 0.80 / 0.77 |
| 9 | Atlas 1-Step 200K +split | I>06_gas_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +3% | 8 | $1,040 | $1,040.40 | F | 0.83 / 0.77 |
| 10 | Atlas 1-Step Pro 200K +days | I>06_oil_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +3% | 8 | $1,061 | $1,060.80 | F | 0.83 / 0.77 |
| 11 | Atlas 2-Step 200K +days | I>06_oil_trend*1//I~06_fx_trend_fair*1@3 | 3 | +5% | 8 | $1,100 | $1,100.40 | F | 0.83 / 0.77 |
| 12 | Atlas 1-Step 200K +split | I>06_gas_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +5% | 8 | $1,040 | $1,040.40 | F | 0.83 / 0.77 |
| 13 | Atlas 1-Step Pro 200K +split | I~06_gold_trend*1//I~06_silver_trend*1@2.22 | 2.22 | +1.5% | 8 | $1,061 | $1,060.80 | F | 0.80 / 0.75 |
| 14 | Atlas 1-Step 200K +split | I>06_gas_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +5% | 8 | $1,040 | $1,040.40 | F | 0.83 / 0.77 |
| 15 | Atlas 1-Step Pro 200K +days | I>06_gold_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +1.5% | 8 | $1,061 | $1,060.80 | F | 0.83 / 0.77 |
| 16 | Atlas 1-Step 200K +days | I~06_oil_trend*1//I~06_fx_trend_fair*1@2.22 | 3 | +3% | 8 | $1,040 | $1,040.40 | F | 0.83 / 0.77 |
| 17 | Atlas 2-Step 200K +days | I>06_oil_trend*1//I~06_fx_trend_fair*1@3 | 3 | +5% | 8 | $1,100 | $1,100.40 | F | 0.83 / 0.77 |
| 18 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $733 | $571.40 | F | 0.80 / 0.75 |
| 19 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $733 | $571.40 | F | 0.80 / 0.75 |
| 20 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $733 | $571.40 | F | 0.80 / 0.75 |
| 21 | FundingPips 1-Step 100K | I~06_silver_trend*1 | 3 | +1.5% | 8 | $733 | $571.40 | F | 0.80 / 0.75 |
| 22 | Blue Guardian 2-Step 200K | I>06_oil_trend*1//I>06_oil_trend*1@2.22 | 3 | +1.5% | 4 | $930 | $697.50 | F | 0.83 / 0.77 |
| 23 | Blue Guardian 2-Step 200K | I>06_gold_trend*1//I>06_gold_trend*1@2.22 | 3 | +3% | 8 | $930 | $697.50 | F | 0.86 / 0.80 |
| 24 | Blue Guardian 2-Step 200K | 06_silver_trend | 3 | +3% | 4 | $930 | $697.50 | F | 0.75 / 0.75 |
| 25 | Blue Guardian 2-Step 200K | I>06_oil_trend*1//I>06_oil_trend*1@2.22 | 3 | +3% | 8 | $930 | $697.50 | F | 0.83 / 0.77 |
| 26 | Blue Guardian 2-Step 200K | 06_silver_trend | 3 | +1.5% | 8 | $930 | $697.50 | F | 0.75 / 0.75 |
| 27 | Blue Guardian 2-Step 200K | I>06_oil_trend*1//I>06_oil_trend*1@2.22 | 3 | +3% | 4 | $930 | $697.50 | F | 0.83 / 0.77 |
| 28 | Blue Guardian 2-Step 200K | I>06_silver_trend*1 | 2.5 | +1.5% | 8 | $930 | $697.50 | F | 0.80 / 0.75 |
| 29 | AquaFunded 200K | I~06_gold_trend*1 | 2 | +3% | 8 | $947 | $615.55 | F | 0.86 / 0.80 |
| 30 | AquaFunded 200K | I~06_oil_trend*1 | 2 | +3% | 8 | $947 | $615.55 | F | 0.83 / 0.77 |
| 31 | AquaFunded 200K | I>06_oil_trend*1 | 2 | +3% | 4 | $947 | $615.55 | F | 0.83 / 0.77 |
| 32 | AquaFunded 200K | I~06_gold_trend*1 | 2 | +3% | 8 | $947 | $615.55 | F | 0.86 / 0.80 |
| 33 | AquaFunded 200K | I~06_oil_trend*1 | 2 | +3% | 1 | $947 | $615.55 | F | 0.83 / 0.77 |
| 34 | AquaFunded 200K | 06_gold_trend | 2 | +1.5% | 1 | $947 | $615.55 | F | 0.80 / 0.80 |
| 35 | FTMO US 200K | I~06_gold_trend*1//I~06_silver_trend*1@3 | 2.5 | +5% | 8 | $1,249 | $1,249.00 | F | 0.85 / 0.58 |
| 36 | FTMO US 200K | I~06_gold_trend*1//I~06_silver_trend*1@3 | 2.5 | +5% | 8 | $1,249 | $1,249.00 | F | 0.85 / 0.58 |
| 37 | Propr 2-Step 100K | X//I>06_gas_trend*1@3 | 3 | +1.5% | 8 | $749 | $524.30 | F | 0.83 / 0.88 |
| 38 | Propr 2-Step 100K | X//06_gas_trend@3 | 3 | +3% | 8 | $749 | $524.30 | F | 0.83 / 0.88 |
| 39 | Propr 2-Step 100K | X//06_gas_trend@3 | 3 | +3% | 8 | $749 | $524.30 | F | 0.83 / 0.88 |
| 40 | Propr 2-Step 100K | X//06_gas_trend@3 | 3 | +3% | 8 | $749 | $524.30 | F | 0.83 / 0.88 |
| 41 | CFT 100K | X~06_gold_trend*1//XI@1.33 | 2.5 | +5% | 8 | $660 | $528.00 | F | 0.85 / 0.88 |
| 42 | CFT 50K | 06_silver_trend//06_silver_trend@2.22 | 3 | +1.5% | 8 | $389 | $311.20 | F | 0.86 / 0.86 |
| 43 | CFT 50K | I~06_gold_trend*1//06_silver_trend@2.22 | 2.5 | +1.5% | 8 | $389 | $311.20 | F | 0.85 / 0.86 |
| 44 | City Traders 100K | I>06_fx_trend_fair*1//I~06_fx_trend_fair*1@3 | 3 | +5% | 8 | $549 | $466.65 | F | 0.80 / 0.74 |
| 45 | City Traders 100K | I>06_fx_trend_fair*1//I~06_fx_trend_fair*1@3 | 3 | +5% | 8 | $549 | $466.65 | F | 0.80 / 0.74 |
| 46 | Goat 2-Step 100K | I>06_oil_trend*1//I>06_oil_trend*1@1.33 | 3 | +1.5% | 4 | $497 | $248.50 | F | 0.83 / 0.77 |
| 47 | Goat 2-Step 100K | I>06_gold_trend*1//I>06_gold_trend*1@1.33 | 3 | +3% | 8 | $497 | $248.50 | F | 0.86 / 0.80 |
| 48 | Goat 2-Step 100K | I>06_oil_trend*1//I>06_oil_trend*1@1.33 | 3 | +3% | 8 | $497 | $248.50 | F | 0.83 / 0.77 |
| 49 | Goat 2-Step 100K | I>06_oil_trend*1//I>06_oil_trend*1@1.33 | 3 | +3% | 8 | $497 | $248.50 | F | 0.83 / 0.77 |
| 50 | Goat 2-Step 100K | I~06_gold_trend*0.5//I~06_gold_trend*0.5@1.67 | 3 | +3% | 2 | $497 | $248.50 | F | 0.86 / 0.80 |
| 51 | Velotrade 100K | 06_gas_trend | 3 | +3% | 8 | $769 | $461.40 | F | 0.78 / 0.78 |
| 52 | Velotrade 100K | 06_gas_trend//06_gas_trend@3 | 2.5 | +5% | 2 | $769 | $461.40 | F | 0.78 / 0.78 |
| 53 | FunderPro 200K | I>06_fx_trend_fair*1 | 3 | +3% | 8 | $1,565 | $1,564.55 | F | 0.81 / 0.74 |
| 54 | SFX Instant Flex 100K | I>06_silver_trend*1 | 0.8 | +1.5% | 8 | $999 | $399.60 | F | 0.80 / 0.75 |
| 55 | SFX Instant Flex 100K | 06_gas_trend | 0.6 | +1.5% | 8 | $999 | $399.60 | F | 0.80 / 0.80 |
| 56 | SFX Instant Flex 100K | X~06_gold_trend*1 | 0.4 | +1.5% | 8 | $999 | $399.60 | F | 0.86 / 0.80 |
| 57 | Hyro One 200K | X | 1.33 | +1.5% | 8 | $1,299 | $1,169.10 | F | 0.61 / 0.38 |
| 58 | Hypernova Standard 100K | XI | 1.33 | +1.5% | 8 | $1,350 | $1,350.00 | F | 0.83 / 0.88 |
| 59 | Lark Career 100K | I>06_silver_trend*1//06_silver_trend@2.22 | 3 | +1.5% | 8 | $880 | $836.00 | F | 0.75 / 0.75 |

### Most money at one firm

What the firms allow one person. Where a firm sets no limit, the study sets none.

| Firm | Funded | In evaluations | Both together | Profit a person may make a day |
|---|---|---|---|---|
| AquaFunded | $400,000 | no limit | no limit | no limit |
| Atlas Funded | $400,000 | no limit | no limit | no limit |
| Blue Guardian | $400,000 | no limit | no limit | no limit |
| City Traders Imperium | $200,000 | $200,000 | $200,000 | no limit |
| Crypto Fund Trader | $300,000 | no limit | no limit | $10,000 |
| FTMO US | $400,000 | $400,000 | $400,000 | no limit |
| FunderPro | $200,000 | $200,000 | $200,000 | no limit |
| FundingPips | $400,000 | $400,000 | $400,000 | no limit |
| Goat Funded Trader | $400,000 | no limit | no limit | no limit |
| Hypernova | $200,000 | $200,000 | $200,000 | $10,000 |
| HyroTrader | $200,000 | $400,000 | no limit | no limit |
| Lark Funding | $200,000 | no limit | no limit | $10,000 |
| Propr | $300,000 | $200,000 | no limit | no limit |
| SFX Funded | $500,000 | no limit | no limit | no limit |
| Velotrade | $200,000 | no limit | no limit | no limit |

### Plan rules used

| Account | Targets | Loss limit | Firm's daily limit, counted from | The program closes the day at | First payout, next ones | Share paid out | Other rules |
|---|---|---|---|---|---|---|---|
| FundingPips 1-Step 100K | +12% | 12% | 3%, the higher of both | -1.8% | after 14 days, then every 14 | 80% | at least 1% new profit for a request; position at most 1x crypto, 5x index, 5x metal, 5x energy, 30x fx; $10 taken from every payout |
| Atlas 2-Step 200K | +8%, then +5% | 10% | 5% of initial size deducted from reset equity | -3%, funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of at least +0.5% per step; 5 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 1-Step 200K | +10% | 7% | 4% of initial size deducted from reset equity | -2.4%, funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of at least +0.5% per step; 5 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 1-Step 200K +split | +10% | 7% | 4% of initial size deducted from reset equity | -2.4%, funded also at 1.2% open loss | after 14 days, then every 14 | 100% | 3 trading days per step; 3 days of at least +0.5% per step; 5 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 1-Step Pro 200K | +8% | 6% | 4% of reset equity deducted from that equity | -2.4%, funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 3 trading days per step; 3 days of at least +0.5% per step; 3 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 1-Step Pro 200K +days | +8% | 6% | 4% of reset equity deducted from that equity | -2.4%, funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 3 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 2-Step 200K +days | +8%, then +5% | 10% | 5% of initial size deducted from reset equity | -3%, funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 5 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 1-Step Pro 200K +split | +8% | 6% | 4% of reset equity deducted from that equity | -2.4%, funded also at 1.2% open loss | after 14 days, then every 14 | 100% | 3 trading days per step; 3 days of at least +0.5% per step; 3 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Atlas 1-Step 200K +days | +10% | 7% | 4% of initial size deducted from reset equity | -2.4%, funded also at 1.2% open loss | after 14 days, then every 14 | 90% | 5 days of at least +0.5% per payout cycle; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; payouts asked for from Monday to Friday |
| Blue Guardian 2-Step 200K | +8%, then +4% | 8% | 4%, the higher of both | -2.4%, funded also at 1.8% open loss | after 14 days, then every 14 | 82.5% | 3 trading days per step; 3 days of at least +0.5% per step; 3 days of at least +0.5% per payout cycle; payout at most $10,000, for the first 2; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| AquaFunded 200K | +8%, then +5% | 8% | 5%, the higher of both | -3%, funded also at 1.8% open loss | after 14 days, then every 14 | 87.3% | 3 trading days per step; 3 days of at least +0.5% per step; 3 days of at least +0.5% per payout cycle; payout at most $10,000, for the first 2; fee back with payout 4; firm closes funded trades at 2% open loss, 2 strikes end the account, the first cuts the share paid out to 50%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx |
| FTMO US 200K | +10%, then +5% | 10% | 5% of initial size deducted from reset balance (UTC approximation) | -3% | after 14 days, then every 14 | 80% | 4 days with a new opening per step; fee back with payout 1; position at most 1x crypto, 15x index, 9x metal, 9x energy, 30x fx |
| Propr 2-Step 100K | +5%, then +10% | 8% | 5%, balance | -3% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 5x energy, 25x fx |
| CFT 100K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 76% | 5 trading days per step; position at most 5x crypto, 20x index, 30x metal, 30x energy, 30x fx |
| CFT 50K | +8%, then +5% | 10% | 5%, balance | -3% | after 30 days, then every 30 | 76% | 5 trading days per step; position at most 5x crypto, 20x index, 30x metal, 30x energy, 30x fx |
| City Traders 100K | +10%, then +5% | 10% | 5%, balance | -3% | after 10 days, then every 30 | 80% | 3 trading days per step; 3 days of at least +0.5% per step; 7 days of at least +0.5% per payout cycle; at least 2% new profit for a request; position at most 1x crypto, 10x index, 10x metal, 10x energy, 30x fx |
| Goat 2-Step 100K | +8%, then +6% | 10% | 4%, the higher of both | -2.4%, funded also at 0.9% open loss | after 14 days, then every 14 | 77.6% | 3 trading days per step; 3 days of at least +0.5% per step; 4 days of at least +0.5% per payout cycle; payout at most $6,000, for the first 2; firm closes funded trades at 1% open loss, 4 strikes end the account, the first cuts the share paid out to 40%; position at most 1.6x crypto, 8x index, 8x metal, 8x energy, 40x fx; no payout while the worst day since the last one is larger than the best |
| Velotrade 100K | +10%, then +5% | 10% | 5%, the higher of both | -3% | after 14 days, then every 7 | 80% | 5 trading days per step; 5 days of at least +0.8% per step; 5 days of at least +0.8% before the first payout only; payout at most $15,380, for the first 2, the rest is lost; position at most 5x crypto, 5x index, 5x metal, 2x energy, 5x fx |
| FunderPro 200K | +10%, then +5% | 10% | 5%, balance | -3% | after 14 days, then every 14 | 90% | 4 trading days per step; position at most 0.2x crypto, 2x index, 2x metal, 2x energy, 6x fx |
| SFX Instant Flex 100K |  | 5% | 2%, the higher of both | -1.2%, funded also at 0.9% open loss | after 14 days, then every 14 | 85% | 7 days of at least +0.75% per payout cycle; at least 4% new profit for a request; payout at most $5,000; firm closes funded trades at 1% open loss, 2 strikes end the account, the first cuts the share paid out to 40%; position at most 2x crypto, 10x index, 10x metal, 10x energy, 30x fx; loss limit counted again after every payout |
| Hyro One 200K | +10% | 8% | 4%, equity | -2.4% | after 0 days, then every 1 | 80% | 3 trading days per step; payout at most $10,000, the rest is lost; fee back with payout 1; position at most 2x crypto |
| Hypernova Standard 100K | +10% | 7% | 4%, balance | -2.4% | after 0 days, then every 0 | 80% | position at most 5x crypto, 10x index, 5x metal, 1x energy, 10x fx |
| Lark Career 100K | +10% | 7% | 5%, balance | -1.5% | after 14 days, then every 14 | 80% | position at most 1.5x crypto, 7.5x index, 2.5x metal, 3.75x energy, 15x fx; $40 taken from every payout |

### Strategies in use

| Strategy | What it is | Edge |
|---|---|---|
| 06_gas_trend | natural gas trend | none proven |
| 06_gold_trend | gold trend | none proven |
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
| 30 | -$3,299 / -$2,382 / -$1,650 | -$3,299 / -$2,382 / -$1,650 | -$84,785 / -$66,244 / -$50,761 | -$86,500 / -$67,370 / -$52,112 |
| 60 | -$4,216 / -$2,567 / $3,924 | -$4,216 / -$3,115 / $2,762 | -$115,451 / -$76,366 / -$1,134 | -$119,768 / -$81,890 / -$16,389 |
| 90 | -$4,949 / -$3,299 / $10,432 | -$4,949 / -$3,299 / $8,000 | -$133,395 / -$65,649 / $58,060 | -$141,314 / -$80,077 / $26,937 |
| 120 | -$4,949 / -$3,115 / $15,885 | -$4,949 / -$3,484 / $12,531 | -$143,402 / -$45,473 / $116,651 | -$155,425 / -$69,678 / $69,403 |
| 150 | -$4,949 / -$433 / $20,782 | -$4,949 / -$3,115 / $16,202 | -$146,333 / -$22,862 / $169,468 | -$162,672 / -$55,873 / $110,320 |
| 180 | -$4,949 / $840 / $24,020 | -$4,949 / -$1,253 / $19,074 | -$141,549 / $3,819 / $216,809 | -$164,227 / -$43,436 / $147,050 |
| 210 | -$4,949 / $1,599 / $27,192 | -$4,949 / -$520 / $21,445 | -$134,347 / $31,125 / $274,301 | -$163,956 / -$25,716 / $187,223 |
| 240 | -$4,949 / $2,146 / $30,044 | -$4,949 / -$302 / $23,770 | -$117,661 / $65,542 / $332,029 | -$149,813 / $1,873 / $224,232 |
| 270 | -$4,949 / $2,592 / $32,767 | -$4,949 / $16 / $25,587 | -$94,541 / $105,836 / $387,769 | -$129,037 / $33,294 / $274,912 |
| 300 | -$4,949 / $2,773 / $34,717 | -$4,949 / $132 / $26,508 | -$73,753 / $138,433 / $446,396 | -$112,738 / $59,642 / $317,075 |
| 330 | -$4,949 / $2,938 / $36,435 | -$4,949 / $155 / $27,360 | -$61,177 / $162,051 / $482,904 | -$106,075 / $80,578 / $347,505 |
| 360 | -$4,949 / $3,004 / $37,633 | -$4,949 / $190 / $27,764 | -$53,232 / $178,967 / $514,523 | -$101,933 / $90,411 / $369,152 |

Book P ends ahead in 58% of the simulated years with the measured edge and in 50% with no edge, so a good result is only 1.2 times as likely with the edge as without it.
<!-- tables:end -->

- **Measured edge / no edge:** the simulator's two cases. In the first, coins and index keep part of the edge measured in earlier studies (three
  quarters on average, with its uncertainty). In the second, no strategy has an edge. The oil, gas, metal and currency trends have no edge in either case.
- **Haircut:** the factor by which the simulator cuts every payout, for things its daily engine cannot see (and, for strategies without proven edge, for luck in
  the years it was built on). The simulator also lets firms fail and refuse payouts.
- **The range is kind:** it uses real days of 2021-26, the years the lists were chosen on. What a strategy without an edge still earned there from the order of the days alone is taken out (amendment A2).

## Registration (frozen 27 December 2026, before the first day; lists and rules replaced four times since 25 December, also before the first day)
- **Window:** 360 UTC days from the first full UTC day after the merge. The start is one line in `book.json` (`start`). If the merge comes later than that day, move
  it and run `freeze.py` again: days that are already known are no forward test.
- **Main number:** gain of book P after 360 days, payouts received minus fees, at list prices.
- **Compared with the range:** the same gain with payouts cut by the haircut (`gain_after_haircut`), because the range has it too.
- **Good result:** P is above zero after the haircut on day 360 and the monthly check never failed. **Bad result:** anything else.

| Check | When | What | Failed if |
|---|---|---|---|
| Operations | day 14 | every day logged once, day-one purchases as listed, every red run explained | a day is missing or logged twice |
| Files | day 21 | `test_c527f.py --files DIR` calculates every account, event and book again from `tape.csv` and `legs.csv`; a replay from the start date gives the same tape | any difference without a data reason |
| Range | every 30 days | gain after haircut against the simulated lines (`summary.md`) | F is below its 10% line at two checks in a row |

- **Why F for the range:** the 10% line of P is close to losing every fee, so P can hardly fall below it.
- **What one path cannot show:** whether there is an edge, because a book without any edge also ends ahead in about half of the simulated years (line below the last
  table). The three books hold the same strategies, so they count as about one observation.
- **No proven edge:** the oil, gas, silver, gold, copper and currency trends were added for spread, not because they are known to earn money.
- **No retuning.** Lists, sizes, prices and rules stay as they are. Any change, bug fixes included, is a dated amendment here and in `book.json`. The job refuses to run
  when `book.json` or the borrowed C450F / C348F code changes without one. That covers the lists, the rules, the pass marks (`sim_range`) and the source of the lists. An
  amendment starts with its date. Accounts cannot be added or removed: that needs a new log.

## Amendments
None since the first day. **Before the first day** the lists of the first morning (25 December 2026, commit 17413a11) were replaced four times, because outside checks and a second reading of the firms' pages found
wrong account rules.
- **A1, afternoon:** new lists and plan rules. The account engine changed too: a payout is requested and sized by what is left after closing the position; an account that had its last allowed payout is bought
  again like a lost one; new rules for a fixed fee per payout, no payout while the worst day is larger than the best, a best day that counts for the life of the account, and a fixed sum for passing.
- **A2, evening:** corrected daily limit of the Atlas Pro plans, first target of the Atlas 2-Step, price of the FundingPips plans, and one shared $10,000 a day for all accounts of a person at Crypto Fund Trader;
  lists built again without a ceiling of the study's own; the simulated range no longer contains what a strategy without an edge earned from the order of the days. The engine knows two more rules, both for Atlas:
  payout requests from Monday to Friday, and free funded money for the account that has waited longest. The first day moved from 26 to 27 December.
- **A3, close to midnight:** days are counted as the firms count them. A good day needs that much closed profit after all charges, and every loss closed that day counts against it. While a market of
  the position is closed or has no price of that day, no payout is requested, no target is taken and no profit counts for a good day; a payout already approved still arrives. The daily limit of Atlas starts from the equity at the reset, the one of FTMO US from the closed balance at
  the firm's midnight, and at FTMO US only days with a new trade are trading days. Seven of A2's 63 accounts do not earn enough under these rules and are out. After a restart the job compares its state with its files.
- **A4, 26 and 27 December:** every market of an account keeps its own open result, its own charges and the day it was opened. Until then an account had one open result, shared out by size when one of several
  markets was closed, so a gain on gas could be booked that really belonged to the Nasdaq position. An account pays only for closing what it holds. A market without a price that day is not traded: an opening
  waits for the first price, a stop closes what can be sold and leaves the rest open, and what the closed market earns all the same is booked once to its own position. At AquaFunded every opening day counts
  once, when everything opened on it is closed and made the size (its rule for CFD accounts), and what is bought again on the same day keeps that day open. Every exit and
  new entry pays the full spread of its market, not only the planned ones, and the daily loss limit also ends an account on a day without a tradable price. Lists checked again with these rules: eight of the
  63 accounts of A2 do not earn enough and are out, 55 stay. The first day moved from 27 to 28 December, because the correction was finished after the 27th had begun.
- **The log of the morning's lists:** the scheduler may have started it on 26 December (UTC). `book.json` names it under `replaced`. The job moves such a log into the folder `replaced_2026-12-26` of the state
  branch and starts the new one empty. Its numbers are kept, but not used.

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
- **Firm limits:** each firm allows one person only so much funded money and evaluation money, and some firms cut the profit of a person above $10,000 a day (table above). A place that is lost during a day is
  free from the next morning. An account that passes while the funded money is used up waits, flat, until
  a place is free; a purchase waits until evaluation money is free. The order of the list decides who goes first. At Atlas the account that has waited longest gets the free money and nobody jumps the queue
  (`queue` in `book.json`); accounts that passed on the same day come in the order of the list.
- **Stops and targets** are checked hour by hour, the worst point of an hour before its best. A stop fills at its level or at that hour's open, whichever is worse, plus
  3% of the stop distance and slippage. The account then stays flat for the day.
- **Payouts** are requested as soon as the plan allows, counted on what is left after closing the position, and arrive 10 days later. The account trades again on that day. After its last allowed payout an
  account ends and is bought again after 5 days, like a lost one, while tries are left.
- **Own books:** the open result, the charges and the opening day are kept market by market. A good day is reached by closing the markets with the largest open gain, whole or in part, and opening them again.
- **Opening costs:** an account that was flat pays for opening the whole position (for coins and futures what the strategy already holds is bought at the start of the day), after a purchase, a stop, a payout or a passed step. Closing at the target or before a payout costs money too.
- **Weekends and holidays:** coins trade. In closed markets a position costs its holding fee and keeps what the market does all the same (the first hour of an index on Sunday evening). An exit that falls on such a day is booked at the last price before
  the closure and counts on the first day on which every market has a price; the gap to the next open is missing here.

## Files (branch `state-c527f`)
| File | One row per | Content |
|---|---|---|
| `books.csv` | day and book | gain, fees, payouts received and on the way, gain with either haircut, fees at sale prices, accounts trading, funded and lost |
| `accounts.csv` | day and account | stage, day result, result of the step or cycle, open result, distance to target (funded: to the next request) and to the loss limit |
| `events.csv` | event | purchase, day stop, step passed, account lost, payout request, payout received, reopened (a carried loss was in the way), profit realised (for a good day), strike |
| `signals.csv` | day, account and market | position to hold that day in units and dollars; loss and profit since the start of the day at which everything is closed |
| `legs.csv` | day, strategy and market | the same day market by market: return, position carried over, closed and traded, held at the end, financing, the part of an index return after the trade at the close, whether that trade comes at the close, whether the market has no price that day |
| `tape.csv` | day and strategy | return, financing, amounts traded and held, share of yesterday's position still open, hours as open/worst/best in basis points, whether part of the position has no price that day, whether a new trade is opened |
| `summary.md` | - | books now, 30-day comparison, all accounts |

Job: `.github/workflows/c527f-books.yml`, daily 09:50 and 21:50 ET via `ci/scheduler.py`. Binance publishes a day's file some hours after midnight UTC, so in practice the
morning run completes a day and writes the positions for the running one; they use only closes from before that day. A second run changes nothing, a missed day is
caught up, and the job fails with an error when a day is still incomplete three days later.

## Known differences from the simulator
- **Known days instead of assumptions:** hour-by-hour stops, a fixed 10-day payout, no failed firms, no refused payouts, no haircut. While a market of the position is closed all day there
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
  the evaluation and funded stages; groups of accounts that share one firm's limits; mixes and the switch; hourly stops; good days, closed markets and the daily limits of Atlas and FTMO US; an independent ledger of quantities, prices and average entry prices against the books market by market (12,000 positions) and the single cases of the audit of 26 December; a restart with a changed state or file; a replaced list whose log is set aside; daily, repeated, late and interrupted runs and a closed data hole give the same files; 360 days calculated again from `tape.csv` and `legs.csv`.
- `--live` also replays from 1 October 2026 twice with public data.
- `freeze.py` is a developer tool that fills `book.json`, the test data and the tables above from the private research lab.

Research only, not advice.
