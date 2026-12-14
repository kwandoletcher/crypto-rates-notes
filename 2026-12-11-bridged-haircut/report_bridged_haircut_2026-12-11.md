# Hyperliquid bridged-token peg haircut screen, hourly history to the December 11, 2026 close (21:00 UTC)

Rules: RULES.md, committed before this script. Basis = Hyperliquid close / reference close - 1 on observed hours. T = 0.1st percentile with 2,000+ hours, else the worst hour. XMR1 uses only candles closing by 2026-11-20 04:00 UTC.

## Tiers and haircuts

| Token | Tier | Haircut | Observed / traded / in window | History | Median | 1st pct | 0.1st pct | Worst hour | Run >50 bp | Median hourly vol | Deployer share |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UBTC | A | 1.0% | 4943 / 4943 / 4943 | 206.0 d | +1.7 bp | -3.7 bp | -9.0 bp | -15.4 bp (2026-09-21 18:00) | 1 h | $900,751 | 0.00% |
| UETH | A | 1.0% | 4943 / 4943 / 4943 | 206.0 d | +1.9 bp | -8.0 bp | -14.8 bp | -21.5 bp (2026-07-22 14:00) | 1 h | $305,427 | 0.00% |
| USOL | A | 1.0% | 4943 / 4943 / 4943 | 206.0 d | +1.8 bp | -11.1 bp | -18.6 bp | -23.7 bp (2026-11-06 14:00) | 1 h | $134,534 | 0.00% |
| UZEC | A | 2.0% | 4946 / 4946 / 4946 | 206.1 d | +2.7 bp | -39.9 bp | -166.4 bp | -461.1 bp (2026-06-02 03:00) | 9 h | $229,293 | 0.00% |
| XMR2 | B | 10.5% | 354 / 510 / 754 | 31.4 d | +38.8 bp | -232.0 bp | n/a | -501.8 bp (2026-11-12 15:00) | 11 h | $46,322 | 99.99% |
| XMRN | insufficient history | - | 244 / 456 / 621 | 25.9 d | +0.5 bp | -315.2 bp | n/a | -1161.2 bp (2026-11-17 00:00) | 4 h | $863 | 0.00% |
| HXMR | insufficient history | - | 162 / 437 / 438 | 18.2 d | -22.3 bp | -528.7 bp | n/a | -642.7 bp (2026-11-29 07:00) | 18 h | $36,485 | 0.00% |
| XMR1 (control, pre-break) | B | 6.0% | 4441 / 4441 / 4478 | >= 186.6 d | -1.4 bp | -83.7 bp | -287.7 bp | -800.2 bp (2026-09-04 03:00) | 7 h | $53,441 | 66.99% |

Observed = traded on Hyperliquid and a reference close for the same hour. Reference coverage: BTC to 2026-12-11 21:00 UTC; ETH to 2026-12-11 21:00 UTC; SOL to 2026-12-11 21:00 UTC; XMR to 2026-11-30 08:00 UTC; ZEC to 2026-12-11 21:00 UTC.

## Why each tier

- UBTC: A; meets every Tier A test.
- UETH: A; meets every Tier A test.
- USOL: A; meets every Tier A test.
- UZEC: A; meets every Tier A test.
- XMR2: B; 354 observed hours < 2,000; |median| 38.8 bp > 25 bp; T -501.8 bp < -200 bp.
- XMRN: insufficient history; history 25.9 d < 30 d.
- HXMR: insufficient history; history 18.2 d < 30 d.
- XMR1: B; T -287.7 bp < -200 bp.

## The XMR1 check

Before its break, these rules put XMR1 in B at a 6.0% haircut. They would not have flagged it.

Described after the fact, not a rule: XMR1's float outside its genesis holder at the break was not rebuilt (not reconstructable); the holder's outbound transfers before the break: 112, totalling 1,408,763.74020494 XMR1, the largest 100,000.00000000 (first on 2026-01-17 08:43; 7 transfer(s) of that size). Every one is listed in xmr1_outbound_prebreak.txt.

## Worst hours (raw candles)

- UBTC 2026-09-21 18:00 UTC: Hyperliquid {"T": 1790017199999, "c": "85939.0", "h": "85991.0", "i": "1h", "l": "85214.0", "n": 11813, "o": "85792.0", "s": "@142", "t": 1790013600000, "v": "226.11331"}; reference [1790013600, 85799.7, 86090.24, 85907.4, 86071.78, 470.16668227] -> 86071.780000; basis -15.4 bp.
- UETH 2026-07-22 14:00 UTC: Hyperliquid {"T": 1784732399999, "c": "1928.0", "h": "1955.0", "i": "1h", "l": "1922.1", "n": 647, "o": "1938.6", "s": "@151", "t": 1784728800000, "v": "590.8512"}; reference [1784728800, 1921.61, 1954.66, 1938.75, 1932.16, 15494.63209019] -> 1932.160000; basis -21.5 bp.
- USOL 2026-11-06 14:00 UTC: Hyperliquid {"T": 1793977199999, "c": "90.635", "h": "91.461", "i": "1h", "l": "89.693", "n": 543, "o": "90.321", "s": "@156", "t": 1793973600000, "v": "5140.116"}; reference [1793973600, 89.68, 91.48, 90.27, 90.85, 96704.68043071] -> 90.850000; basis -23.7 bp.
- UZEC 2026-06-02 03:00 UTC: Hyperliquid {"T": 1780372799999, "c": "574.29", "h": "578.4", "i": "1h", "l": "552.37", "n": 315, "o": "555.31", "s": "@272", "t": 1780369200000, "v": "806.5907"}; reference [1780369200, 553.69, 622.42, 558.2, 602.05, 11778.55729491] -> 602.050000; basis -461.1 bp.
- XMR2 2026-11-12 15:00 UTC: Hyperliquid {"T": 1794499199999, "c": "528.47", "h": "528.47", "i": "1h", "l": "526.35", "n": 2, "o": "526.35", "s": "@1189", "t": 1794495600000, "v": "0.06"}; reference [["1794495600", "547.2", "557.14", "559.57", "542.2", "5028.253", "2756564.77499"], [1794495600, 0.9901, 0.99881, 0.99881, 0.99865, 6844165.57]] -> 556.387861; basis -501.8 bp.
- XMRN 2026-11-17 00:00 UTC: Hyperliquid {"T": 1794877199999, "c": "435.0", "h": "435.0", "i": "1h", "l": "435.0", "n": 1, "o": "435.0", "s": "@1191", "t": 1794873600000, "v": "0.0004"}; reference [["1794873600", "494.53", "492.62", "495.06", "492.26", "697.673", "344303.54355"], [1794873600, 0.9989, 0.99904, 0.99902, 0.99904, 1435474.66]] -> 492.147085; basis -1161.2 bp.
- HXMR 2026-11-29 07:00 UTC: Hyperliquid {"T": 1795939199999, "c": "396.72", "h": "423.54", "i": "1h", "l": "396.72", "n": 15, "o": "423.54", "s": "@1193", "t": 1795935600000, "v": "4.2766"}; reference [["1795935600", "432.39", "424.33", "438", "415.74", "842.773", "355725.16161"], [1795935600, 0.99895, 0.99915, 0.99913, 0.99915, 1181400.04]] -> 423.969319; basis -642.7 bp.
- XMR1 2026-09-04 03:00 UTC: Hyperliquid {"T": 1788494399999, "c": "464.0", "h": "511.86", "i": "1h", "l": "449.57", "n": 941, "o": "506.35", "s": "@260", "t": 1788490800000, "v": "3303.1"}; reference [["1788490800", "506.36", "504.36", "512.91", "503.93", "3695.509", "1876039.57635"], [1788490800, 0.99992, 1.0001, 1.00003, 1, 2543980.58]] -> 504.360000; basis -800.2 bp.

## Tail order statistics (0.1st percentile, linear interpolation)

- UBTC: position 4.942 of 4943 sorted hours, between 2026-07-20 03:00 (HL close 64748.0 vs 64814.390000, -10.2 bp) and 2026-12-07 12:00 (HL close 46807.0 vs 46848.810000, -8.9 bp) -> -9.0 bp; haircut 1.0%.
- UETH: position 4.942 of 4943 sorted hours, between 2026-06-25 23:00 (HL close 1562.7 vs 1565.190000, -15.9 bp) and 2026-06-22 20:00 (HL close 1730.1 vs 1732.650000, -14.7 bp) -> -14.8 bp; haircut 1.0%.
- USOL: position 4.942 of 4943 sorted hours, between 2026-07-28 17:00 (HL close 73.62 vs 73.760000, -19.0 bp) and 2026-12-10 21:00 (HL close 58.641 vs 58.750000, -18.6 bp) -> -18.6 bp; haircut 1.0%.
- UZEC: position 4.945 of 4946 sorted hours, between 2026-09-09 10:00 (HL close 1241.4 vs 1262.410000, -166.4 bp) and 2026-06-04 18:00 (HL close 522.52 vs 531.360000, -166.4 bp) -> -166.4 bp; haircut 2.0%.
- XMR1: position 4.440 of 4441 sorted hours, between 2026-09-04 10:00 (HL close 532.46 vs 548.917063, -299.8 bp) and 2026-09-04 08:00 (HL close 537.02 vs 552.057179, -272.4 bp) -> -287.7 bp; haircut 6.0%.

## Supply

Deployer-held share is a live read (pulled time shown). The float outside the genesis holder is rebuilt from that address's public ledger updates and spot fills at the close (XMR1: at the break), and reconciled to its live balance within 0.0001% of supply.

| Token | Deployer share (live) | Genesis holder(s) | Mint | Float at end | Float (USD) | Status | Rebuilt - live | Outbound transfers (n, total, largest) |
|---|---:|---|---:|---:|---:|---|---:|---|
| UBTC | 0.0000% (2026-12-14T06:04:33Z) | 0xf036a5261406a394bd63eb4df49c464634a66155 | 21,000,000.00000000 | 21,000,006.60010000 BTC | $976,001,556,748 | rebuilt | -7.61873328 | 2, 21,000,001.20000000, 21,000,000.00000000 (2025-02-01 01:40 to 0x574bafce69d9411f662a433896e74e4f153096fa) |
| UETH | 0.0000% (2026-12-14T06:04:37Z) | 0xf036a5261406a394bd63eb4df49c464634a66155 | 100,000,000.00000000 | 100,000,084.23999999 ETH | $143,564,120,938 | rebuilt | -93.21062455 | 3, 100,000,014.23999999, 99,999,999.00000000 (2025-03-25 20:55 to 0x8dafbe89302656a7df43c470e9ebcb4c540835c0) |
| USOL | 0.0000% (2026-12-14T06:04:40Z) | 0xf036a5261406a394bd63eb4df49c464634a66155 | 500,000,000.00000000 | 500,000,000.00000000 SOL | $28,005,000,000 | rebuilt | -230.12256664 | 1, 500,000,000.00000000, 500,000,000.00000000 (2025-05-10 03:27 to 0xa822a9ceb6d6cb5b565bd10098abcfa9cf18d748) |
| UZEC | 0.0000% (2026-12-14T06:04:43Z) | 0x3a8e5b529b9d11b49eaed48a97f21145aa3435db | 21,000,000.00000000 | 21,000,000.00000000 ZEC | $14,770,350,000 | rebuilt | +0.00000000 | 2, 21,000,000.00000000, 20,999,999.00000000 (2026-03-02 20:37 to 0x54cd89623888e8010fdea1c62e86265a9c6da950) |
| XMR2 | 99.9891% (2026-12-14T06:04:46Z) | 0xc0e9995aa9b6345089a4a5455f654beb5a591f01 | 20,000,000.00000000 | 2,200.00000000 XMR | $905,782 (at 2026-11-30 08:00, the last reference hour) | rebuilt | -19.42661369 | 2, 2,200.00000000, 2,000.00000000 (2026-11-10 20:39 to 0xbb254a063a9afc50df4da671c3dbda13fab016e6) |
| XMRN | 0.0000% (2026-12-14T06:04:49Z) | 0x2000000000000000000000000000000000000538 | 18,446,744,073.70955276 | 31.99074936 XMR | $13,171 (at 2026-11-30 08:00, the last reference hour) | rebuilt | +0.00000000 | 332, 352.21101910, 6.97900000 (2026-12-09 15:14 to 0x5e25bb9eb5500cd57447824192152f3f15ee6458) |
| HXMR | 0.0005% (2026-12-14T06:04:53Z) | 0x3980feaade07f42cd5b93916996a4b1afdc113d9 | 20,000,000.00000000 | 73,662.00000000 XMR | $30,328,044 (at 2026-11-30 08:00, the last reference hour) | rebuilt | +0.00000000 | 8, 73,662.00000000, 15,000.00000000 (2026-12-07 12:09 to 0x19c46f4bb8f50a74e4cc14d97ac070a0d8bc5221) |
| XMR1 | 66.9941% (2026-12-14T06:04:58Z) | 0x207700bd207df757825f9193ef9c648c1c65e06a | 20,000,000.00000000 | - | - | not reconstructable | -7204.08002970 | 112, 1,408,763.74020494, 100,000.00000000 (2026-01-17 08:43 to 0xbeef000000414d106d6456ac030ad0ab918ceb75) |

Ledger pages read: UBTC: 0xf036a5261406a394bd63eb4df49c464634a66155: 82 entries, 2025-01-27 16:41 to 2026-11-16 09:38 | UETH: 0xf036a5261406a394bd63eb4df49c464634a66155: 76 entries, 2025-02-27 20:23 to 2026-11-16 09:38 | USOL: 0xf036a5261406a394bd63eb4df49c464634a66155: 71 entries, 2025-04-11 12:19 to 2026-11-16 09:38 | UZEC: 0x3a8e5b529b9d11b49eaed48a97f21145aa3435db: 27 entries, 2026-01-10 17:47 to 2026-09-17 17:52 | XMR2: 0xc0e9995aa9b6345089a4a5455f654beb5a591f01: 6 entries, 2026-11-09 19:51 to 2026-11-10 20:39 | XMRN: 0x2000000000000000000000000000000000000538: 1178 entries, 2026-11-15 16:03 to 2026-12-13 23:29 | HXMR: 0x3980feaade07f42cd5b93916996a4b1afdc113d9: 11 entries, 2026-11-22 16:19 to 2026-12-10 16:03 | XMR1: 0x207700bd207df757825f9193ef9c648c1c65e06a: 221850 entries, 2025-12-17 11:59 to 2026-11-23 17:17.

## Added after the rules commit (not pre-registered; sets no tier)

Where the genesis holder moved 99% or more of the mint to one address, the supply outside both addresses, from their live balances (read with the run, not at the close).

| Token | Second address | Its live balance | Genesis holder live balance | Supply outside both (live) | USD at the close reference |
|---|---|---:|---:|---:|---:|
| UBTC | 0x574bafce69d9411f662a433896e74e4f153096fa | 20,987,527.26216075 | 1.01863328 | 12,471.71920597 BTC | $579,638,740 |
| UETH | 0x8dafbe89302656a7df43c470e9ebcb4c540835c0 | 99,940,463.18367717 | 8.97062455 | 59,527.84569828 ETH | $85,460,556 |
| USOL | 0xa822a9ceb6d6cb5b565bd10098abcfa9cf18d748 | 499,444,855.83404416 | 230.12256664 | 554,914.04338920 SOL | $31,080,736 |
| UZEC | 0x54cd89623888e8010fdea1c62e86265a9c6da950 | 20,851,818.41777543 | 0.00000000 | 148,181.58222457 ZEC | $104,223,516 |

## Monero follow-up (added after the rules commit, not pre-registered; sets no tier)

KuCoin's XMR-USDT hourly closes end at 2026-11-30 08:00 UTC. For later hours to the close this follow-up uses the Bitfinex tXMRUSD close (rows [open time ms, open, close, high, low, volume]; 2026-05-17 13:00 to 2026-12-11 20:00 UTC). Splice check: 4724 overlapping hours, median Bitfinex minus KuCoin x USDT-USD +2.7 bp, largest 560.3 bp. Bitfinex row for the hour ending at the close: [1797019200000, 321.49, 321.11, 325.74, 320.68, 49.23402484].

| Token | Pre-registered (hours, tier, haircut) | Extended: hours | Last observed | Median | 1st pct | Worst hour | Run >50 bp | Median hourly vol | Tier | Haircut | Float (USD at the close) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| XMR2 | 354, B, 10.5% | 510 | 2026-12-11 19:00 | +40.2 bp | -247.7 bp | -501.8 bp (2026-11-12 15:00) | 11 h | $46,322 | B | 10.5% | $706,442 |
| XMRN | 244, insufficient history, - | 456 | 2026-12-11 20:00 | -6.3 bp | -282.7 bp | -1161.2 bp (2026-11-17 00:00) | 12 h | $484 | insufficient history | - | $10,273 |
| HXMR | 162, insufficient history, - | 437 | 2026-12-11 20:00 | +19.9 bp | -339.2 bp | -642.7 bp (2026-11-29 07:00) | 18 h | $81,352 | insufficient history | - | $23,653,605 |

## Checks

- PASS USDT-USD stayed within 1% of par over the window (0.99763 to 1.00029)
- PASS @142 is UBTC/USDC (Unit Bitcoin)
- PASS UBTC: float outside the genesis holder rebuilt (rebuilt minus live holder balance -7.61873328, tolerance 21.00000000)
- PASS UBTC: 4943 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS UBTC: no candle after 2026-12-11 21:00 UTC is used
- PASS @151 is UETH/USDC (Unit Ethereum)
- PASS UETH: float outside the genesis holder rebuilt (rebuilt minus live holder balance -93.21062455, tolerance 99.99999997)
- PASS UETH: 4943 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS UETH: no candle after 2026-12-11 21:00 UTC is used
- PASS @156 is USOL/USDC (Unit Solana)
- PASS USOL: float outside the genesis holder rebuilt (rebuilt minus live holder balance -230.12256664, tolerance 499.99999972)
- PASS USOL: 4943 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS USOL: no candle after 2026-12-11 21:00 UTC is used
- PASS @272 is UZEC/USDC (Unit Zcash)
- PASS UZEC: float outside the genesis holder rebuilt (rebuilt minus live holder balance +0.00000000, tolerance 20.99999999)
- PASS UZEC: 4946 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS UZEC: no candle after 2026-12-11 21:00 UTC is used
- PASS @1189 is XMR2/USDC (XMR - Beluga)
- PASS XMR2: float outside the genesis holder rebuilt (rebuilt minus live holder balance -19.42661369, tolerance 20.00000000)
- PASS XMR2: 354 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS XMR2: no candle after 2026-12-11 21:00 UTC is used
- PASS @1191 is XMRN/USDC (XMR - noiho.xyz)
- PASS XMRN: float outside the genesis holder rebuilt (rebuilt minus live holder balance +0.00000000, tolerance 18446.74407371)
- PASS XMRN: 244 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS XMRN: no candle after 2026-12-11 21:00 UTC is used
- PASS @1193 is HXMR/USDC (Hyperliquid XMR - Wagyu.xyz)
- PASS HXMR: float outside the genesis holder rebuilt (rebuilt minus live holder balance +0.00000000, tolerance 20.00000000)
- PASS HXMR: 162 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS HXMR: no candle after 2026-12-11 21:00 UTC is used
- PASS @260 is XMR1/USDC (XMR - Wagyu.xyz)
- PASS XMR1: float outside the genesis holder not reconstructable (rebuilt minus live holder balance -7204.08002970, tolerance 19.99999832)
- PASS XMR1: 4441 observed hours, every one with a positive Hyperliquid volume and a reference close for the same hour
- PASS XMR1: no candle after 2026-11-20 04:00 UTC is used (pre-break control)
- PASS Follow-up splice: Bitfinex tXMRUSD and KuCoin XMR-USDT x Coinbase USDT-USD overlap on 4724 hours, median gap +2.7 bp (within 50 bp), largest 560.3 bp
- PASS Follow-up: Bitfinex has the hour ending at the close ([1797019200000, 321.49, 321.11, 325.74, 320.68, 49.23402484])
