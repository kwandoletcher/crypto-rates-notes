# Deribit BTC and ETH futures carry against Treasury bills, close of 2026-12-11 (4:00 PM ET = 2026-12-11 21:00:00 UTC)

Basis = last trade price / index price in the same trade record - 1. Annualized simple actual/365 to expiry. Fees charged on notional, taker: buy spot on Deribit (5 bp), short the future (3.5 bp), delivery at expiry (2.5 bp; weeklies 0), sell spot at expiry (5 bp). Maker column: 2 / 1.5 / delivery / 2 bp. Bills: Treasury bank discount converted to simple actual/365, interpolated by days. Ranked by net taker carry minus the bill; trades older than 60 minutes are listed but unranked.

## Net carry minus bills, by tenor

| Rank | Future | Trade (UTC) | Age | Days | Basis | Annualized | Fees (taker) | Net (taker) | Bill | **Net - bill** | Net (maker) - bill |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | BTC-24SEP27 | 12-11 20:59 | 1 min | 286.46 | +268.3 bp | 3.42% | 16.0 bp (0.20%/yr) | 3.21% | 4.668% | **-145 bp** | -135 bp |
| 2 | ETH-24SEP27 | 12-11 20:58 | 1 min | 286.46 | +242.6 bp | 3.09% | 16.0 bp (0.20%/yr) | 2.89% | 4.668% | **-178 bp** | -168 bp |
| 3 | BTC-25JUN27 | 12-11 20:59 | 0 min | 195.46 | +161.0 bp | 3.01% | 16.0 bp (0.30%/yr) | 2.71% | 4.576% | **-187 bp** | -172 bp |
| 4 | BTC-26MAR27 | 12-11 20:55 | 5 min | 104.46 | +64.5 bp | 2.25% | 16.0 bp (0.56%/yr) | 1.69% | 4.408% | **-271 bp** | -243 bp |
| 5 | ETH-26MAR27 | 12-11 20:58 | 1 min | 104.46 | +60.6 bp | 2.12% | 16.0 bp (0.56%/yr) | 1.56% | 4.408% | **-285 bp** | -257 bp |
| 6 | BTC-26FEB27 | 12-11 20:24 | 36 min | 76.48 | +24.6 bp | 1.17% | 16.0 bp (0.76%/yr) | 0.41% | 4.329% | **-392 bp** | -354 bp |
| 7 | ETH-29JAN27 | 12-11 20:59 | 1 min | 48.46 | +11.0 bp | 0.83% | 16.0 bp (1.21%/yr) | -0.38% | 4.228% | **-460 bp** | -400 bp |
| 8 | BTC-29JAN27 | 12-11 20:57 | 2 min | 48.46 | +6.4 bp | 0.48% | 16.0 bp (1.21%/yr) | -0.73% | 4.228% | **-495 bp** | -435 bp |
| 9 | ETH-1JAN27 | 12-11 20:16 | 44 min | 20.49 | -2.2 bp | -0.40% | 13.5 bp (2.40%/yr) | -2.80% | 4.180% (flat) | **-698 bp** | -556 bp |
| 10 | BTC-1JAN27 | 12-11 20:55 | 5 min | 20.46 | -7.4 bp | -1.33% | 13.5 bp (2.41%/yr) | -3.74% | 4.180% (flat) | **-792 bp** | -649 bp |
| 11 | ETH-25DEC26 | 12-11 20:58 | 2 min | 13.46 | -3.9 bp | -1.06% | 16.0 bp (4.34%/yr) | -5.40% | 4.180% (flat) | **-958 bp** | -741 bp |
| 12 | BTC-25DEC26 | 12-11 20:59 | 0 min | 13.46 | -8.4 bp | -2.29% | 16.0 bp (4.34%/yr) | -6.63% | 4.180% (flat) | **-1081 bp** | -864 bp |
| unranked (stale) | ETH-25JUN27 | 12-11 18:58 | 122 min STALE | 195.54 | +145.6 bp | 2.72% | 16.0 bp (0.30%/yr) | 2.42% | 4.576% | **-216 bp** | -201 bp |
| unranked (stale) | ETH-26FEB27 | 12-11 02:09 | 1130 min STALE | 77.24 | +36.3 bp | 1.72% | 16.0 bp (0.76%/yr) | 0.96% | 4.331% | **-337 bp** | -299 bp |

Tenors with net taker carry above the bill: 0 of 12 ranked (0 of 14 with the stale trades); at maker fees 0 of 14. Best ranked: BTC-24SEP27 at -145 bp to the bill (3.21% net vs 4.668%). Worst: BTC-25DEC26 at -1081 bp. Aave v3 USDC realized 30-day supply 3.547%: best ranked net carry minus Aave -33 bp.

## Worked rows

- BTC-24SEP27: basis = 47735.0 / 46487.73 - 1 = 0.02683009; days = (expiry 2027-09-24 08:00:00 - trade 2026-12-11 20:59:03) = 286.458985; annualized = basis x 365 / days = 0.03418634; fees = 16.0 bp x 365 / days = 0.00203869; net = 0.03214765; bill = 0.04562604 + (0.04746614 - 0.04562604) x (286.458985 - 182) / (364 - 182) = 0.04668217; net - bill = -0.01453452 = -145.3 bp. Basis needed to match the bill after taker fees: +382.4 bp (observed +268.3 bp).
- BTC-25DEC26: basis = 46457.5 / 46496.75 - 1 = -0.00084415; days = (expiry 2026-12-25 08:00:00 - trade 2026-12-11 20:59:56) = 13.458378; annualized = basis x 365 / days = -0.02289376; fees = 16.0 bp x 365 / days = 0.04339305; net = -0.06628681; bill = 0.04180447 (flat below 28 d); net - bill = -0.10809128 = -1080.9 bp. Basis needed to match the bill after taker fees: +31.4 bp (observed -8.4 bp).

## Trade records (raw fields)

| Future | trade_id | timestamp (ms) | UTC | price | mark_price | index_price | amount (USD) | Coinbase 1m vs index |
|---|---|---|---|---:|---:|---:|---:|---:|
| BTC-25DEC26 | 487250345 | 1797022796166 | 20:59:56 | 46457.5 | 46464.56 | 46496.75 | 1,000 | +4.4 bp |
| BTC-1JAN27 | 487247895 | 1797022523195 | 20:55:23 | 46532.5 | 46546.81 | 46567.15 | 20,000 | +9.2 bp |
| BTC-29JAN27 | 487248921 | 1797022650862 | 20:57:30 | 46507.5 | 46501.09 | 46477.88 | 30 | -7.1 bp |
| BTC-26FEB27 | 487232709 | 1797020665034 | 20:24:25 | 46610.0 | 46613.2 | 46495.71 | 43,020 | +3.1 bp |
| BTC-26MAR27 | 487247891 | 1797022523067 | 20:55:23 | 46867.5 | 46875.1 | 46567.15 | 10,000 | +9.2 bp |
| BTC-25JUN27 | 487250360 | 1797022796390 | 20:59:56 | 47240.0 | 47240.35 | 46491.71 | 5,000 | +3.3 bp |
| BTC-24SEP27 | 487249741 | 1797022743675 | 20:59:03 | 47735.0 | 47729.76 | 46487.73 | 1,380 | +2.5 bp |
| ETH-25DEC26 | ETH-324478769 | 1797022707214 | 20:58:27 | 1436.5 | 1436.47 | 1437.06 | 2 | +1.3 bp |
| ETH-1JAN27 | ETH-324474218 | 1797020160534 | 20:16:00 | 1435.5 | 1435.49 | 1435.82 | 5 | -4.6 bp |
| ETH-29JAN27 | ETH-324478887 | 1797022757311 | 20:59:17 | 1438.0 | 1437.81 | 1436.42 | 246 | +5.4 bp |
| ETH-26FEB27 | ETH-324363298 | 1796954988257 | 02:09:48 | 1451.75 | 1451.46 | 1446.5 | 116 | -5.8 bp |
| ETH-26MAR27 | ETH-324478816 | 1797022730578 | 20:58:50 | 1446.25 | 1446.62 | 1437.54 | 897 | +4.7 bp |
| ETH-25JUN27 | ETH-324466926 | 1797015485486 | 18:58:05 | 1465.0 | 1465.03 | 1443.98 | 7,241 | -2.2 bp |
| ETH-24SEP27 | ETH-324478819 | 1797022731570 | 20:58:51 | 1472.5 | 1472.34 | 1437.62 | 369 | +5.2 bp |

## Benchmarks

| Bill | Bank discount | Coupon equiv. (Treasury) | Simple act/365 (used) |
|---|---:|---:|---:|
| 4 weeks (28 d) | 4.11% | 4.18% | 4.1804% |
| 6 weeks (42 d) | 4.11% | 4.19% | 4.1872% |
| 8 weeks (56 d) | 4.19% | 4.28% | 4.2761% |
| 13 weeks (91 d) | 4.26% | 4.36% | 4.3662% |
| 17 weeks (119 d) | 4.33% | 4.45% | 4.4539% |
| 26 weeks (182 d) | 4.40% | 4.56% | 4.5626% |
| 52 weeks (364 d) | 4.47% | 4.68% | 4.7466% |

Aave v3 USDC (Ethereum) realized 30-day supply rate: 3.5470% simple act/365, from getReserveNormalizedIncome 1193435256746636157887129949 at block 26394233 (2026-11-11 20:59:59) to 1196914537150400549201544438 at block 26609525 (2026-12-11 20:59:59). Floating; the live liquidity rate at the close block was 3.3325% APR.

## Fees and margin used (Deribit help centre, archived raw)

- Fee table, standard tier: `Standard None 1.5 / 3.5 3 / 3 12.5 0 / 3 2 / 5` (futures maker/taker 1.5/3.5 bp; spot taker 5 bp).
- Delivery: `BTC/ETH Weekly Futures 0% BTC/ETH Futures 0.025%`.
- Standard Margin tier: `Tier 4 25 4 3% 0.35`; futures tiers: `Tiers Instruments (Futures) Tier 4 BTC, ETH, SOL, XRP, HYPE Tier`; MM = 2/3 x IM.
- Inverse futures: `Max Amount (USD) 75,000,000 75,000,000`.

- Article 25944746248989 'Fees': updated 2026-12-11T05:52:45Z, pulled 2026-12-14T05:42:57Z, body sha256 5f1b9bbee6c1183e4e7a8872fc6e865fa80f083856ed16fbf81506ce367a53e5.
- Article 25944811528477 'Standard Margin': updated 2026-11-11T22:30:27Z, pulled 2026-12-14T05:42:58Z, body sha256 c82b9d71704fbbb4267e1e582f33ea16da8301d2589a0ccf3a2aa1c217f44f5a.
- Article 31424938981533 'Inverse Futures': updated 2026-11-14T10:09:18Z, pulled 2026-12-14T05:42:59Z, body sha256 5badd7f5e13f3a26eef715b16101aa077e1f19e7d318d730f2c7c834cf242e1e.

## Liquidation of a $1M short (coin-margined inverse, Standard Margin)

Rally (from the entry futures price) that takes the short to maintenance margin when a fraction of the coins bought sits in the Deribit account: P/F = (1 - MM) / (1 - posted).

| Coin | N / NMax | L(N) | IM | MM | 10% posted | 25% posted | 50% posted |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 1.333% | 25.00x | 4.000% | 2.667% | +8.15% | +29.78% | +94.67% |
| ETH | 1.333% | 25.00x | 4.000% | 2.667% | +8.15% | +29.78% | +94.67% |

## Index cross-checks

- BTC: Coinbase BTC-USD hourly candle [1797019200, 46422.44, 46653.07, 46610.87, 46476.25, 618.83382078] (close 46476.25); Deribit BTC-PERPETUAL trade 487250393 at 2026-12-11 20:59:59, index 46491.06 (+3.2 bp).
- ETH: Coinbase ETH-USD hourly candle [1797019200, 1434.92, 1442.54, 1440.88, 1435.64, 9063.53266879] (close 1435.64); Deribit ETH-PERPETUAL trade ETH-324479028 at 2026-12-11 20:59:59, index 1435.73 (+0.6 bp).

## Checks

- PASS 'Fees' (article 25944746248989) last updated 2026-12-11T05:52:45Z, before the close
- PASS 'Standard Margin' (article 25944811528477) last updated 2026-11-11T22:30:27Z, before the close
- PASS 'Inverse Futures' (article 31424938981533) last updated 2026-11-14T10:09:18Z, before the close
- PASS Standard Margin: MM = 2/3 x IM, and BTC and ETH dated futures are Tier 4 (C1 25, C2 4, C3 3%, C4 0.35)
- PASS BTC listing pulled 2026-12-14T05:42:59Z, under 7 days after the close, so every future with more than 7 days to expiry at the close is still listed
- PASS BTC_USDC spot taker commission 0.0005 equals the fee page's spot taker 0.0005
- PASS BTC-25DEC26: trade 487250345 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-25DEC26: trade price 46457.5 within 25 bp of Deribit's mark 46464.56 in the same record (-1.5 bp)
- PASS BTC-25DEC26: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-1JAN27: trade 487247895 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-1JAN27: trade price 46532.5 within 25 bp of Deribit's mark 46546.81 in the same record (-3.1 bp)
- PASS BTC-1JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-29JAN27: trade 487248921 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-29JAN27: trade price 46507.5 within 25 bp of Deribit's mark 46501.09 in the same record (+1.4 bp)
- PASS BTC-29JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-26FEB27: trade 487232709 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-26FEB27: trade price 46610.0 within 25 bp of Deribit's mark 46613.2 in the same record (-0.7 bp)
- PASS BTC-26FEB27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-26MAR27: trade 487247891 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-26MAR27: trade price 46867.5 within 25 bp of Deribit's mark 46875.1 in the same record (-1.6 bp)
- PASS BTC-26MAR27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-25JUN27: trade 487250360 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-25JUN27: trade price 47240.0 within 25 bp of Deribit's mark 47240.35 in the same record (-0.1 bp)
- PASS BTC-25JUN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC-24SEP27: trade 487249741 decodes to this instrument, at or before the close, and the spec is an inverse BTC future (future_type reversed, settles in BTC)
- PASS BTC-24SEP27: trade price 47735.0 within 25 bp of Deribit's mark 47729.76 in the same record (+1.1 bp)
- PASS BTC-24SEP27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH listing pulled 2026-12-14T05:43:08Z, under 7 days after the close, so every future with more than 7 days to expiry at the close is still listed
- PASS ETH_USDC spot taker commission 0.0005 equals the fee page's spot taker 0.0005
- PASS ETH-25DEC26: trade ETH-324478769 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-25DEC26: trade price 1436.5 within 25 bp of Deribit's mark 1436.47 in the same record (+0.2 bp)
- PASS ETH-25DEC26: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-1JAN27: trade ETH-324474218 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-1JAN27: trade price 1435.5 within 25 bp of Deribit's mark 1435.49 in the same record (+0.1 bp)
- PASS ETH-1JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-29JAN27: trade ETH-324478887 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-29JAN27: trade price 1438.0 within 25 bp of Deribit's mark 1437.81 in the same record (+1.3 bp)
- PASS ETH-29JAN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-26FEB27: trade ETH-324363298 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-26FEB27: trade price 1451.75 within 25 bp of Deribit's mark 1451.46 in the same record (+2.0 bp)
- PASS ETH-26FEB27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-26MAR27: trade ETH-324478816 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-26MAR27: trade price 1446.25 within 25 bp of Deribit's mark 1446.62 in the same record (-2.6 bp)
- PASS ETH-26MAR27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-25JUN27: trade ETH-324466926 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-25JUN27: trade price 1465.0 within 25 bp of Deribit's mark 1465.03 in the same record (-0.2 bp)
- PASS ETH-25JUN27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS ETH-24SEP27: trade ETH-324478819 decodes to this instrument, at or before the close, and the spec is an inverse ETH future (future_type reversed, settles in ETH)
- PASS ETH-24SEP27: trade price 1472.5 within 25 bp of Deribit's mark 1472.34 in the same record (+1.1 bp)
- PASS ETH-24SEP27: API taker commission 0.00035 equals the fee page's futures taker 0.00035
- PASS BTC: Deribit index in the last perpetual trade before the close (46491.06 at 2026-12-11 20:59:59) within 25 bp of the Coinbase hourly close 46476.25 (+3.2 bp)
- PASS BTC-25DEC26: trade index 46496.75 within 25 bp of Coinbase's 1-minute candle for that minute (close 46476.25, +4.4 bp)
- PASS BTC-1JAN27: trade index 46567.15 within 25 bp of Coinbase's 1-minute candle for that minute (close 46524.36, +9.2 bp)
- PASS BTC-29JAN27: trade index 46477.88 within 25 bp of Coinbase's 1-minute candle for that minute (close 46510.99, -7.1 bp)
- PASS BTC-26FEB27: trade index 46495.71 within 25 bp of Coinbase's 1-minute candle for that minute (close 46481.35, +3.1 bp)
- PASS BTC-26MAR27: trade index 46567.15 within 25 bp of Coinbase's 1-minute candle for that minute (close 46524.36, +9.2 bp)
- PASS BTC-25JUN27: trade index 46491.71 within 25 bp of Coinbase's 1-minute candle for that minute (close 46476.25, +3.3 bp)
- PASS BTC-24SEP27: trade index 46487.73 within 25 bp of Coinbase's 1-minute candle for that minute (close 46476.25, +2.5 bp)
- PASS ETH: Deribit index in the last perpetual trade before the close (1435.73 at 2026-12-11 20:59:59) within 25 bp of the Coinbase hourly close 1435.64 (+0.6 bp)
- PASS ETH-25DEC26: trade index 1437.06 within 25 bp of Coinbase's 1-minute candle for that minute (close 1436.87, +1.3 bp)
- PASS ETH-1JAN27: trade index 1435.82 within 25 bp of Coinbase's 1-minute candle for that minute (close 1436.48, -4.6 bp)
- PASS ETH-29JAN27: trade index 1436.42 within 25 bp of Coinbase's 1-minute candle for that minute (close 1435.64, +5.4 bp)
- PASS ETH-26FEB27: trade index 1446.5 within 25 bp of Coinbase's 1-minute candle for that minute (close 1447.34, -5.8 bp)
- PASS ETH-26MAR27: trade index 1437.54 within 25 bp of Coinbase's 1-minute candle for that minute (close 1436.87, +4.7 bp)
- PASS ETH-25JUN27: trade index 1443.98 within 25 bp of Coinbase's 1-minute candle for that minute (close 1444.3, -2.2 bp)
- PASS ETH-24SEP27: trade index 1437.62 within 25 bp of Coinbase's 1-minute candle for that minute (close 1436.87, +5.2 bp)
- PASS Treasury bill row dated 12/11/2026 present
- PASS 13-week bill: simple actual/365 yield from the 4.26% discount (4.3662%) within 3 bp of Treasury's coupon equivalent 4.36%
- PASS Ethereum block 26609525 is the last block at or before the close (2026-12-11 20:59:59; next block 2026-12-11 21:00:11)
- PASS Ethereum block 26394233 is the last block at or before the 30 days before (2026-11-11 20:59:59; next block 2026-11-11 21:00:11)
- PASS Aave v3 getReserveData(USDC) decodes to the right market (aToken 0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c)
- PASS Aave v3 USDC normalized income rose over the 30 days (1193435256746636157887129949 -> 1196914537150400549201544438)
- PASS 14 futures with more than 7 days to expiry priced (BTC and ETH both present)
- PASS every row's net carry minus bill recomputes from its rounded parts (6 dp)
- PASS BTC: every posted margin tested (10%, 25%, 50%) is at or above the initial margin 4.00% needed to open the $1M short
- PASS ETH: every posted margin tested (10%, 25%, 50%) is at or above the initial margin 4.00% needed to open the $1M short
