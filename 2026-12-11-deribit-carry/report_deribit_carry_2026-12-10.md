# Deribit BTC and ETH futures carry against Treasury bills, close of 2026-12-10 (4:00 PM ET = 2026-12-10 21:00:00 UTC)

Basis = last trade price / index price in the same trade record - 1. Annualized simple actual/365 to expiry. Fees charged on notional, taker: buy spot on Deribit (5 bp), short the future (3.5 bp), delivery at expiry (2.5 bp; weeklies 0), sell spot at expiry (5 bp). Maker column: 2 / 1.5 / delivery / 2 bp. Bills: Treasury bank discount converted to simple actual/365, interpolated by days. Ranked by net taker carry minus the bill; trades older than 60 minutes are listed but unranked.

## Net carry minus bills, by tenor

| Rank | Future | Trade (UTC) | Age | Days | Basis | Annualized | Fees (taker) | Net (taker) | Bill | **Net - bill** | Net (maker) - bill |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | BTC-24SEP27 | 12-10 20:59 | 0 min | 287.46 | +261.5 bp | 3.32% | 16.0 bp (0.20%/yr) | 3.12% | 4.665% | **-155 bp** | -145 bp |
| 2 | ETH-24SEP27 | 12-10 20:59 | 1 min | 287.46 | +236.8 bp | 3.01% | 16.0 bp (0.20%/yr) | 2.80% | 4.665% | **-186 bp** | -176 bp |
| 3 | BTC-25JUN27 | 12-10 20:57 | 2 min | 196.46 | +152.4 bp | 2.83% | 16.0 bp (0.30%/yr) | 2.53% | 4.567% | **-203 bp** | -188 bp |
| 4 | BTC-26MAR27 | 12-10 20:59 | 0 min | 105.46 | +61.9 bp | 2.14% | 16.0 bp (0.55%/yr) | 1.59% | 4.406% | **-282 bp** | -254 bp |
| 5 | ETH-26MAR27 | 12-10 20:56 | 3 min | 105.46 | +61.4 bp | 2.12% | 16.0 bp (0.55%/yr) | 1.57% | 4.406% | **-284 bp** | -256 bp |
| 6 | ETH-26FEB27 | 12-10 20:54 | 5 min | 77.46 | +34.4 bp | 1.62% | 16.0 bp (0.75%/yr) | 0.87% | 4.325% | **-346 bp** | -308 bp |
| 7 | BTC-26FEB27 | 12-10 20:59 | 0 min | 77.46 | +30.0 bp | 1.41% | 16.0 bp (0.75%/yr) | 0.66% | 4.325% | **-366 bp** | -329 bp |
| 8 | ETH-29JAN27 | 12-10 20:30 | 30 min | 49.48 | +16.3 bp | 1.20% | 16.0 bp (1.18%/yr) | 0.02% | 4.239% | **-422 bp** | -363 bp |
| 9 | BTC-29JAN27 | 12-10 20:52 | 7 min | 49.46 | +11.4 bp | 0.84% | 16.0 bp (1.18%/yr) | -0.34% | 4.239% | **-458 bp** | -399 bp |
| 10 | BTC-1JAN27 | 12-10 20:52 | 7 min | 21.46 | +1.4 bp | 0.24% | 13.5 bp (2.30%/yr) | -2.06% | 4.180% (flat) | **-624 bp** | -488 bp |
| 11 | ETH-1JAN27 | 12-10 20:54 | 5 min | 21.46 | +1.2 bp | 0.20% | 13.5 bp (2.30%/yr) | -2.10% | 4.180% (flat) | **-628 bp** | -492 bp |
| 12 | BTC-25DEC26 | 12-10 20:57 | 2 min | 14.46 | +1.4 bp | 0.35% | 16.0 bp (4.04%/yr) | -3.69% | 4.180% (flat) | **-787 bp** | -585 bp |
| 13 | ETH-25DEC26 | 12-10 20:59 | 0 min | 14.46 | +1.1 bp | 0.28% | 16.0 bp (4.04%/yr) | -3.76% | 4.180% (flat) | **-794 bp** | -592 bp |
| 14 | ETH-18DEC26 | 12-10 20:12 | 47 min | 7.49 | -5.2 bp | -2.55% | 13.5 bp (6.58%/yr) | -9.13% | 4.180% (flat) | **-1331 bp** | -941 bp |
| 15 | BTC-18DEC26 | 12-10 20:58 | 1 min | 7.46 | -6.8 bp | -3.33% | 13.5 bp (6.61%/yr) | -9.94% | 4.180% (flat) | **-1412 bp** | -1021 bp |
| unranked (stale) | ETH-25JUN27 | 12-10 19:15 | 105 min STALE | 196.53 | +141.6 bp | 2.63% | 16.0 bp (0.30%/yr) | 2.33% | 4.568% | **-223 bp** | -209 bp |

Tenors with net taker carry above the bill: 0 of 15 ranked (0 of 16 with the stale trades); at maker fees 0 of 16. Best ranked: BTC-24SEP27 at -155 bp to the bill (3.12% net vs 4.665%). Worst: BTC-18DEC26 at -1412 bp. Aave v3 USDC realized 30-day supply 3.574%: best ranked net carry minus Aave -46 bp.

## Worked rows

- BTC-24SEP27: basis = 48527.5 / 47290.91 - 1 = 0.02614858; days = (expiry 2027-09-24 08:00:00 - trade 2026-12-10 20:59:50) = 287.458446; annualized = basis x 365 / days = 0.03320212; fees = 16.0 bp x 365 / days = 0.00203160; net = 0.03117052; bill = 0.04551999 + (0.04746614 - 0.04551999) x (287.458446 - 182) / (364 - 182) = 0.04664767; net - bill = -0.01547715 = -154.8 bp. Basis needed to match the bill after taker fees: +383.4 bp (observed +261.5 bp).
- BTC-18DEC26: basis = 47257.5 / 47289.72 - 1 = -0.00068133; days = (expiry 2026-12-18 08:00:00 - trade 2026-12-10 20:58:36) = 7.459297; annualized = basis x 365 / days = -0.03333909; fees = 13.5 bp x 365 / days = 0.06605850; net = -0.09939760; bill = 0.04180447 (flat below 28 d); net - bill = -0.14120206 = -1412.0 bp. Basis needed to match the bill after taker fees: +22.0 bp (observed -6.8 bp).

## Trade records (raw fields)

| Future | trade_id | timestamp (ms) | UTC | price | mark_price | index_price | amount (USD) | Coinbase 1m vs index |
|---|---|---|---|---:|---:|---:|---:|---:|
| BTC-18DEC26 | 486582464 | 1796936316747 | 20:58:36 | 47257.5 | 47268.21 | 47289.72 | 20 | +5.3 bp |
| BTC-25DEC26 | 486582102 | 1796936264989 | 20:57:44 | 47262.5 | 47256.6 | 47255.94 | 30 | +0.6 bp |
| BTC-1JAN27 | 486579533 | 1796935955741 | 20:52:35 | 47315.0 | 47316.18 | 47308.4 | 50,000 | +1.4 bp |
| BTC-29JAN27 | 486579573 | 1796935964792 | 20:52:44 | 47375.0 | 47380.97 | 47321.19 | 30 | +4.1 bp |
| BTC-26FEB27 | 486583371 | 1796936387643 | 20:59:47 | 47422.5 | 47415.09 | 47280.56 | 470 | -5.1 bp |
| BTC-26MAR27 | 486583234 | 1796936377952 | 20:59:37 | 47562.5 | 47557.05 | 47269.83 | 3,920 | -7.4 bp |
| BTC-25JUN27 | 486582156 | 1796936275161 | 20:57:55 | 47970.0 | 47978.06 | 47249.82 | 540 | -0.7 bp |
| BTC-24SEP27 | 486583423 | 1796936390279 | 20:59:50 | 48527.5 | 48518.14 | 47290.91 | 20 | -2.9 bp |
| ETH-18DEC26 | ETH-324331147 | 1796933563357 | 20:12:43 | 1472.0 | 1471.98 | 1472.77 | 30,000 | +5.7 bp |
| ETH-25DEC26 | ETH-324336238 | 1796936396280 | 20:59:56 | 1462.75 | 1462.4 | 1462.59 | 1,000 | -0.6 bp |
| ETH-1JAN27 | ETH-324335370 | 1796936085259 | 20:54:45 | 1466.0 | 1466.08 | 1465.83 | 119 | +7.9 bp |
| ETH-29JAN27 | ETH-324332845 | 1796934607163 | 20:30:07 | 1474.0 | 1474.01 | 1471.6 | 30 | -7.1 bp |
| ETH-26FEB27 | ETH-324335366 | 1796936084852 | 20:54:44 | 1470.75 | 1470.9 | 1465.71 | 42 | +7.0 bp |
| ETH-26MAR27 | ETH-324335742 | 1796936217650 | 20:56:57 | 1470.25 | 1470.03 | 1461.28 | 30 | -0.1 bp |
| ETH-25JUN27 | ETH-324325151 | 1796930127585 | 19:15:27 | 1487.25 | 1486.92 | 1466.48 | 466 | +4.3 bp |
| ETH-24SEP27 | ETH-324336109 | 1796936366639 | 20:59:26 | 1496.5 | 1496.39 | 1461.88 | 21 | -5.5 bp |

## Benchmarks

| Bill | Bank discount | Coupon equiv. (Treasury) | Simple act/365 (used) |
|---|---:|---:|---:|
| 4 weeks (28 d) | 4.11% | 4.18% | 4.1804% |
| 6 weeks (42 d) | 4.12% | 4.20% | 4.1974% |
| 8 weeks (56 d) | 4.19% | 4.28% | 4.2761% |
| 13 weeks (91 d) | 4.25% | 4.36% | 4.3558% |
| 17 weeks (119 d) | 4.33% | 4.45% | 4.4539% |
| 26 weeks (182 d) | 4.39% | 4.55% | 4.5520% |
| 52 weeks (364 d) | 4.47% | 4.69% | 4.7466% |

Aave v3 USDC (Ethereum) realized 30-day supply rate: 3.5737% simple act/365, from getReserveNormalizedIncome 1193301772041787719943825785 at block 26387061 (2026-11-10 20:59:59) to 1196806802532034023078518131 at block 26602351 (2026-12-10 20:59:59). Floating; the live liquidity rate at the close block was 3.2977% APR.

## Fees and margin used (Deribit help centre, archived raw)

- Fee table, standard tier: `Standard None 1.5 / 3.5 3 / 3 12.5 0 / 3 2 / 5` (futures maker/taker 1.5/3.5 bp; spot taker 5 bp).
- Delivery: `BTC/ETH Weekly Futures 0% BTC/ETH Futures 0.025%`.
- Standard Margin tier: `Tier 4 25 4 3% 0.35`; futures tiers: `Tiers Instruments (Futures) Tier 4 BTC, ETH, SOL, XRP, HYPE Tier`; MM = 2/3 x IM.
- Inverse futures: `Max Amount (USD) 75,000,000 75,000,000`.

- Article 25944746248989 'Fees': updated 2026-12-11T05:52:45Z, pulled 2026-12-14T05:45:52Z, body sha256 5f1b9bbee6c1183e4e7a8872fc6e865fa80f083856ed16fbf81506ce367a53e5.
- Article 25944811528477 'Standard Margin': updated 2026-11-11T22:30:27Z, pulled 2026-12-14T05:45:53Z, body sha256 c82b9d71704fbbb4267e1e582f33ea16da8301d2589a0ccf3a2aa1c217f44f5a.
- Article 31424938981533 'Inverse Futures': updated 2026-11-14T10:09:18Z, pulled 2026-12-14T05:45:53Z, body sha256 5badd7f5e13f3a26eef715b16101aa077e1f19e7d318d730f2c7c834cf242e1e.

## Liquidation of a $1M short (coin-margined inverse, Standard Margin)

Rally (from the entry futures price) that takes the short to maintenance margin when a fraction of the coins bought sits in the Deribit account: P/F = (1 - MM) / (1 - posted).

| Coin | N / NMax | L(N) | IM | MM | 10% posted | 25% posted | 50% posted |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 1.333% | 25.00x | 4.000% | 2.667% | +8.15% | +29.78% | +94.67% |
| ETH | 1.333% | 25.00x | 4.000% | 2.667% | +8.15% | +29.78% | +94.67% |

## Index cross-checks

- BTC: Coinbase BTC-USD hourly candle [1796932800, 47164.03, 47626.09, 47456.8, 47304.84, 888.75544105] (close 47304.84); Deribit BTC-PERPETUAL trade 486583630 at 2026-12-10 20:59:59, index 47302.18 (-0.6 bp).
- ETH: Coinbase ETH-USD hourly candle [1796932800, 1460, 1476.94, 1470.96, 1462.68, 20296.53274835] (close 1462.68); Deribit ETH-PERPETUAL trade ETH-324336260 at 2026-12-10 20:59:59, index 1462.83 (+1.0 bp).

## Checks

- FAIL 'Fees' (article 25944746248989) last updated 2026-12-11T05:52:45Z, before the close
- PASS 'Standard Margin' (article 25944811528477) last updated 2026-11-11T22:30:27Z, before the close
- PASS 'Inverse Futures' (article 31424938981533) last updated 2026-11-14T10:09:18Z, before the close
- PASS Standard Margin: MM = 2/3 x IM, and BTC and ETH dated futures are Tier 4 (C1 25, C2 4, C3 3%, C4 0.35)
- PASS BTC listing pulled 2026-12-14T05:45:54Z, under 7 days after the close, so every future with more than 7 days to expiry at the close is still listed
- PASS BTC_USDC spot taker commission 0.0005 equals the fee page's spot taker 0.0005
- PASS BTC-18DEC26: trade 486582464 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-18DEC26: trade price 47257.5 within 25 bp of Deribit's mark 47268.21 in the same record (-2.3 bp)
- PASS BTC-18DEC26: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-25DEC26: trade 486582102 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-25DEC26: trade price 47262.5 within 25 bp of Deribit's mark 47256.6 in the same record (+1.2 bp)
- PASS BTC-25DEC26: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-1JAN27: trade 486579533 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-1JAN27: trade price 47315.0 within 25 bp of Deribit's mark 47316.18 in the same record (-0.2 bp)
- PASS BTC-1JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-29JAN27: trade 486579573 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-29JAN27: trade price 47375.0 within 25 bp of Deribit's mark 47380.97 in the same record (-1.3 bp)
- PASS BTC-29JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-26FEB27: trade 486583371 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-26FEB27: trade price 47422.5 within 25 bp of Deribit's mark 47415.09 in the same record (+1.6 bp)
- PASS BTC-26FEB27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-26MAR27: trade 486583234 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-26MAR27: trade price 47562.5 within 25 bp of Deribit's mark 47557.05 in the same record (+1.1 bp)
- PASS BTC-26MAR27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-25JUN27: trade 486582156 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-25JUN27: trade price 47970.0 within 25 bp of Deribit's mark 47978.06 in the same record (-1.7 bp)
- PASS BTC-25JUN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-24SEP27: trade 486583423 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-24SEP27: trade price 48527.5 within 25 bp of Deribit's mark 48518.14 in the same record (+1.9 bp)
- PASS BTC-24SEP27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH listing pulled 2026-12-14T05:46:04Z, under 7 days after the close, so every future with more than 7 days to expiry at the close is still listed
- PASS ETH_USDC spot taker commission 0.0005 equals the fee page's spot taker 0.0005
- PASS ETH-18DEC26: trade ETH-324331147 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-18DEC26: trade price 1472.0 within 25 bp of Deribit's mark 1471.98 in the same record (+0.1 bp)
- PASS ETH-18DEC26: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-25DEC26: trade ETH-324336238 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-25DEC26: trade price 1462.75 within 25 bp of Deribit's mark 1462.4 in the same record (+2.4 bp)
- PASS ETH-25DEC26: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-1JAN27: trade ETH-324335370 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-1JAN27: trade price 1466.0 within 25 bp of Deribit's mark 1466.08 in the same record (-0.5 bp)
- PASS ETH-1JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-29JAN27: trade ETH-324332845 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-29JAN27: trade price 1474.0 within 25 bp of Deribit's mark 1474.01 in the same record (-0.1 bp)
- PASS ETH-29JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-26FEB27: trade ETH-324335366 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-26FEB27: trade price 1470.75 within 25 bp of Deribit's mark 1470.9 in the same record (-1.0 bp)
- PASS ETH-26FEB27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-26MAR27: trade ETH-324335742 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-26MAR27: trade price 1470.25 within 25 bp of Deribit's mark 1470.03 in the same record (+1.5 bp)
- PASS ETH-26MAR27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-25JUN27: trade ETH-324325151 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-25JUN27: trade price 1487.25 within 25 bp of Deribit's mark 1486.92 in the same record (+2.2 bp)
- PASS ETH-25JUN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-24SEP27: trade ETH-324336109 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-24SEP27: trade price 1496.5 within 25 bp of Deribit's mark 1496.39 in the same record (+0.7 bp)
- PASS ETH-24SEP27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC: Deribit index in the last perpetual trade before the close (47302.18 at 2026-12-10 20:59:59) within 25 bp of the Coinbase hourly close 47304.84 (-0.6 bp)
- PASS BTC-18DEC26: trade index 47289.72 within 25 bp of Coinbase's 1-minute candle for that minute (close 47264.56, +5.3 bp)
- PASS BTC-25DEC26: trade index 47255.94 within 25 bp of Coinbase's 1-minute candle for that minute (close 47253.03, +0.6 bp)
- PASS BTC-1JAN27: trade index 47308.4 within 25 bp of Coinbase's 1-minute candle for that minute (close 47301.82, +1.4 bp)
- PASS BTC-29JAN27: trade index 47321.19 within 25 bp of Coinbase's 1-minute candle for that minute (close 47301.82, +4.1 bp)
- PASS BTC-26FEB27: trade index 47280.56 within 25 bp of Coinbase's 1-minute candle for that minute (close 47304.84, -5.1 bp)
- PASS BTC-26MAR27: trade index 47269.83 within 25 bp of Coinbase's 1-minute candle for that minute (close 47304.84, -7.4 bp)
- PASS BTC-25JUN27: trade index 47249.82 within 25 bp of Coinbase's 1-minute candle for that minute (close 47253.03, -0.7 bp)
- PASS BTC-24SEP27: trade index 47290.91 within 25 bp of Coinbase's 1-minute candle for that minute (close 47304.84, -2.9 bp)
- PASS ETH: Deribit index in the last perpetual trade before the close (1462.83 at 2026-12-10 20:59:59) within 25 bp of the Coinbase hourly close 1462.68 (+1.0 bp)
- PASS ETH-18DEC26: trade index 1472.77 within 25 bp of Coinbase's 1-minute candle for that minute (close 1471.93, +5.7 bp)
- PASS ETH-25DEC26: trade index 1462.59 within 25 bp of Coinbase's 1-minute candle for that minute (close 1462.68, -0.6 bp)
- PASS ETH-1JAN27: trade index 1465.83 within 25 bp of Coinbase's 1-minute candle for that minute (close 1464.68, +7.9 bp)
- PASS ETH-29JAN27: trade index 1471.6 within 25 bp of Coinbase's 1-minute candle for that minute (close 1472.65, -7.1 bp)
- PASS ETH-26FEB27: trade index 1465.71 within 25 bp of Coinbase's 1-minute candle for that minute (close 1464.68, +7.0 bp)
- PASS ETH-26MAR27: trade index 1461.28 within 25 bp of Coinbase's 1-minute candle for that minute (close 1461.29, -0.1 bp)
- PASS ETH-25JUN27: trade index 1466.48 within 25 bp of Coinbase's 1-minute candle for that minute (close 1465.85, +4.3 bp)
- PASS ETH-24SEP27: trade index 1461.88 within 25 bp of Coinbase's 1-minute candle for that minute (close 1462.68, -5.5 bp)
- PASS Treasury bill row dated 12/10/2026 present
- PASS 13-week bill: simple actual/365 yield from the 4.25% discount (4.3558%) within 3 bp of Treasury's coupon equivalent 4.36%
- PASS Ethereum block 26602351 is the last block at or before the close (2026-12-10 20:59:59; next block 2026-12-10 21:00:11)
- PASS Ethereum block 26387061 is the last block at or before the 30 days before (2026-11-10 20:59:59; next block 2026-11-10 21:00:11)
- PASS Aave v3 getReserveData(USDC) decodes to the right market (aToken 0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c)
- PASS Aave v3 USDC normalized income rose over the 30 days (1193301772041787719943825785 -> 1196806802532034023078518131)
- PASS 16 futures with more than 7 days to expiry priced (BTC and ETH both present)
- PASS every row's net carry minus bill recomputes from its rounded parts (6 dp)
- PASS BTC: every posted margin tested (10%, 25%, 50%) is at or above the initial margin 4.00% needed to open the $1M short
- PASS ETH: every posted margin tested (10%, 25%, 50%) is at or above the initial margin 4.00% needed to open the $1M short
