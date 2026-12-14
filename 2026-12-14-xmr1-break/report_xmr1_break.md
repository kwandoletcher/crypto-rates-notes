# XMR1 on Hyperliquid: peg-based haircut vs the 2026-11-20 break

Hourly window 2026-05-18 10:00 to 2026-11-20 03:00 UTC: 4421 traded XMR1 hours before the break (Hyperliquid serves the last 5,000 hourly candles). Basis = XMR1 close / (KuCoin XMR-USDT close / KuCoin USDC-USDT close) - 1.

## Basis before the break

| Statistic | Basis |
|---|---:|
| median | -3.8 bp |
| mean | -2.9 bp |
| p0.1 | -290.2 bp |
| p1 | -86.4 bp |
| p5 | -49.6 bp |
| p95 | +45.0 bp |
| p99 | +108.7 bp |
| p99.9 | +226.6 bp |
| min | -802.1 bp |
| max | +299.8 bp |
| hours beyond +/-50 bp | 9.21% |
| longest run beyond +/-50 bp | 7 h |
| longest run below -50 bp | 4 h |

## Haircut the peg statistics would have set vs the realized price loss

| Measure | Value |
|---|---:|
| Peg haircut at 99% (minus the 1st-percentile basis) | 0.86% |
| Peg haircut at 99.9% | 2.90% |
| Worst pre-break hour | 8.02% |
| 0.1st percentile: position 4.42 of 0..4420, between 2026-09-04 10:00 (XMR1 532.46 vs Monero 549.005, -301.4 bp) and 2026-09-04 08:00 (XMR1 537.02 vs Monero 552.195, -274.8 bp) | -290.2 bp |
| 1st percentile: position 44.20 of 0..4420, between 2026-06-15 20:00 (XMR1 375.54 vs Monero 378.814, -86.4 bp) and 2026-06-28 17:00 (XMR1 310.26 vs Monero 312.956, -86.1 bp) | -86.4 bp |
| Worst hour: 2026-09-04 03:00 (XMR1 464.0 vs Monero 504.461) | -802.1 bp |
| Realized price loss, break-hour close vs the last pre-break close | 67.27% |
| Loss vs Monero, break hour (2026-11-20 04:00 UTC: XMR1 161.93 vs Monero 461.04) | 64.88% |
| Loss vs Monero, 1 hour later (2026-11-20 05:00 UTC: XMR1 1.0 vs Monero 476.52) | 99.79% |
| Loss vs Monero, 24 hours later (the jump loss L used below) (2026-11-21 04:00 UTC: XMR1 0.7157 vs Monero 430.13) | 99.83% |
| Loss vs Monero, 7 days later (2026-11-27 04:00 UTC: XMR1 0.0018 vs Monero 465.33) | 100.00% |

## The break, hour by hour (Hyperliquid candles, verbatim fields)

| Hour (UTC) | Open | High | Low | Close | Volume (XMR1) | Trades |
|---|---:|---:|---:|---:|---:|---:|
| 2026-11-19 22:00 | 490.94 | 505.0 | 489.86 | 497.22 | 918.68 | 169 |
| 2026-11-19 23:00 | 499.15 | 507.0 | 495.41 | 507.0 | 1651.09 | 243 |
| 2026-11-20 00:00 | 501.92 | 512.15 | 501.72 | 504.33 | 2801.46 | 336 |
| 2026-11-20 01:00 | 503.79 | 512.65 | 498.73 | 507.55 | 2881.58 | 249 |
| 2026-11-20 02:00 | 501.57 | 504.2 | 493.27 | 493.79 | 156.23 | 120 |
| 2026-11-20 03:00 | 497.9 | 504.61 | 494.65 | 494.68 | 405.56 | 157 |
| 2026-11-20 04:00 | 496.54 | 503.21 | 85.0 | 161.93 | 34591.54 | 6941 |
| 2026-11-20 05:00 | 161.93 | 369.62 | 0.77 | 1.0 | 244510.16 | 3222 |
| 2026-11-20 06:00 | 1.0 | 1.0 | 0.56 | 0.9 | 54438.32 | 537 |
| 2026-11-20 07:00 | 0.9 | 1.0 | 0.53 | 0.85073 | 110566.93 | 324 |
| 2026-11-20 08:00 | 0.85011 | 0.92 | 0.83 | 0.92 | 2760.25 | 114 |
| 2026-11-20 09:00 | 0.92 | 1.0 | 0.87 | 0.99 | 13651.03 | 224 |
| 2026-11-20 10:00 | 0.99 | 1.0 | 0.87431 | 0.89 | 2897.39 | 114 |

## Monero-named tokens on Hyperliquid spot (tokenDetails)

| Token | Name | Canonical | Deployer | Deployed (UTC) | Max supply | Circulating | Mark now |
|---|---|---|---|---|---:|---:|---:|
| 404 XMR1 | XMR - Wagyu.xyz | False | 0x207700bd207df757825f9193ef9c648c1c65e06a | 2025-12-17T12:20:01 | 20000000.0 | 19999992.2995120399 | 0.0095 |
| 851 FXMR | Freedom XMR | False | 0x1b7fb7709b146d74aad0b2b853bc741d8885bdb2 | 2026-07-27T11:10:43 | 1000000.0 | 999996.9929219401 | 32.6485 |
| 1333 XMR2 | XMR - Beluga | False | 0xc0e9995aa9b6345089a4a5455f654beb5a591f01 | 2026-11-10T04:25:10 | 20000000.0 | 19999999.995082099 | 349.86 |
| 1336 XMRN | XMR - noiho.xyz | False | 0x6e6f69686f119d7e5d6bd7fa1c6925ac3717647a | 2026-11-15T14:45:26 | 18446744073.7095527649 | 18446744073.7084693909 | 350.08 |
| 1339 HXMR | Hyperliquid XMR - Wagyu.xyz | False | 0x429c7679b01c8f27c4e38b2d04b176f13d2be9ba | 2026-11-22T18:03:03 | 20000000.0 | 19999999.9999083132 | 353.74 |

## A666 reserve exposure path (public reads)

- Epoch 7 reader log: 23.77334700 XMR1 at $364.670.
- Epoch 8 reader log: 23.77334700 XMR1 at $364.078, 30.27% of epoch-8 gross.
- Owner fills in XMR1 (verbatim fields: time, side, px, sz, dir):
  - 2026-06-11 22:10 B 371.27 0.16 (Buy)
  - 2026-06-11 23:09 B 381.38 0.05 (Buy)
  - 2026-06-11 23:09 B 381.47 10.45 (Buy)
  - 2026-06-12 02:08 B 414.0 13.29 (Buy)
  - 2026-09-30 18:48 A 542.49 0.05 (Sell)
  - 2026-09-30 18:48 A 542.4 0.35 (Sell)
  - 2026-09-30 18:48 A 542.39 0.5 (Sell)
  - 2026-09-30 18:48 A 542.32 10.16 (Sell)
  - 2026-09-30 18:48 A 542.28 11.06 (Sell)
  - 2026-09-30 18:48 A 542.28 1.65 (Sell)
  - 2026-11-21 00:00 A 0.706926 0.003347 (Spot Dust Conversion)
- Owner spot balances now: USDC 44433.17159812, HYPE 0.00010403.
- The Jun 11-12 buys total 23.95 XMR1. The first 0.16 lot had left the account before the next buy (that fill's startPosition is 0.0); the other three buys net of their XMR1 fees sum to 23.773347, the holding at epochs 7 and 8.
- Had the epoch-8 holding been held through the break to 2026-11-21 04:00 UTC: 23.773347 x (494.68 - 0.7157) = $11,743.18. For scale only (Nov 20-21 prices against the Aug 2 NAV, not a re-marked NAV): 41.35% of epoch-8 NAV $28,396.94.

## XMR1 supply (tokenDetails and the deployer's balance, read now)

Max 20,000,000.00; total 19,999,998.32258408; circulating 19,999,992.29951204; held by the deployer now 13,398,825.65072555; outside the deployer now 6,601,172.67185853. Public reads give no supply at the break hour.

## Jump-risk term

Jump loss from this one event: L = 0.9983. Haircut: h_b = max(h_peg 99.9%, J x L), J = 1 for a non-canonical token whose reserve cannot be checked from public reads. Alternatively, cap bridged collateral that counts in V_liq at full value: B_max = (V_liq - rho_min V_NAV) / ((1 - rho_min) L). On the white paper's sec. 1.5 example (V_liq 8.6M, V_NAV 10M, rho_min 0.85): B_max = $667,778 ($666,667 at L = 1).

## Checks

- PASS pre-break window: 4421 traded XMR1 hours from 2026-05-18 10:00 to 2026-11-20 03:00 UTC, each with a KuCoin XMR-USDT and USDC-USDT close
- PASS USDC-USDT stayed within 1% of par over the window (0.9997 to 1.0018)
- PASS break hour 2026-11-20 04:00 UTC: close 161.93 against Monero 461.04 (basis -64.88%); last pre-break traded hour 2026-11-20 03:00 closed 494.68 (basis +0.06%)
- PASS @260 trades token 404 (XMR1, "XMR - Wagyu.xyz") against USDC; isCanonical False
- PASS HXMR ("Hyperliquid XMR - Wagyu.xyz") was deployed 2026-11-22T18:03 by 0x429c7679..., not XMR1's deployer 0x207700bd...
- PASS the Jun 11-12 buys net of their XMR1 fees, after the first 0.16 lot (gone before the next fill: its startPosition is 0.0), sum to 23.773347 XMR1 = the epoch holding
- PASS after the epoch-8 checkpoint the owner's @260 fills sell 23.773347 and buy 0.000000 XMR1: the epoch-8 holding 23.77334700 - 23.773347 + 0.000000 = 0.00000000, the zero balance held now
- PASS the owner holds no XMR1 now
- PASS jump cap on the paper's example: B_max = (8.6M - 0.85 x 10M) / (0.15 x 0.9983) = $667,778
