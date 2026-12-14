# Raw proof: XMR1's peg statistics set a 0.86-2.90% haircut; the Nov 20, 2026 break was a 99.83% price loss against Monero within a day; A666 held 30.27% of gross in XMR1 and sold it 50.4 days earlier

"L" means a line of `reads_xmr1.json`; "B" means a line of `reads_xmr1_bulk.json`.
- Basis = XMR1 close ÷ (KuCoin XMR-USDT ÷ USDC-USDT) − 1.
- These are market prices. Public reads cannot establish the cause, or whether holders could migrate or redeem.

**1. The break** (B3 @260 1h candles; B5 and B9 KuCoin closes):

| UTC | XMR1 o/h/l/**c**, v, n | XMR-USDT | USDC-USDT | Basis |
|---|---|---|---|---|
| Nov 20 03:00 | 497.9/504.61/494.65/**494.68**, 405.56, 157 | 494.95 | 1.0011 | +0.06% |
| 04:00 | 496.54/503.21/85.0/**161.93**, 34591.54, 6941 | 461.5 | 1.001 | **−64.88%** |
| 05:00 | 161.93/369.62/0.77/**1.0**, 244510.16, 3222 | 477.04 | 1.0011 | −99.79% |
| Nov 21 04:00 | 0.717/0.717/0.7157/**0.7157**, 32.64, 2 | 430.9 | 1.0018 | **−99.83%** = jump loss L |

Replays (two calls each return the rows above):
```
curl -s https://api.hyperliquid.xyz/info -H 'content-type: application/json' --data '{"type":"candleSnapshot","req":{"coin":"@260","interval":"1h","startTime":1795143600000,"endTime":1795233600000}}'
curl -s "https://api.kucoin.com/api/v1/market/candles?type=1hour&symbol=XMR-USDT&startAt=1795143600&endAt=1795237200"
```
Run the KuCoin call again with `symbol=USDC-USDT` for the conversion column.

**2. Peg haircuts** from 4,421 traded pre-break hours (May 18 10:00 to Nov 20 03:00), ranked by basis with linear interpolation:
- **0.1st percentile, position 4.42.** Between Sep 4 10:00 (532.46 vs 549.005, −301.4 bp) and Sep 4 08:00 (537.02 vs 552.195, −274.8 bp), giving −290.2 bp, a haircut of **2.90%**.
- **1st percentile, position 44.20.** Between −86.4 bp (Jun 15 20:00) and −86.1 bp (Jun 28 17:00), giving a haircut of **0.86%**.
- **Worst hour:** Sep 4 03:00 (464.0 vs 504.461), −802.1 bp.
- **Comparison:** L ÷ 2.90% = 34×, and L ÷ the worst hour = 12×.

**3. Tokens** (`tokenDetails` deployer and deployTime, verbatim; `isCanonical` false for all five in `spotMeta`, B13):

| Line | Token | Deployer | deployTime |
|---|---|---|---|
| L4 | XMR1 | 0x207700bd207df757825f9193ef9c648c1c65e06a | 2025-12-17T12:20:01.569613623 |
| L5 | FXMR | 0x1b7fb7709b146d74aad0b2b853bc741d8885bdb2 | 2026-07-27T11:10:43.819145725 |
| L6 | XMR2 | 0xc0e9995aa9b6345089a4a5455f654beb5a591f01 | 2026-11-10T04:25:10.575803926 |
| L7 | XMRN | 0x6e6f69686f119d7e5d6bd7fa1c6925ac3717647a | 2026-11-15T14:45:26.669235263 |
| L8 | HXMR | 0x429c7679b01c8f27c4e38b2d04b176f13d2be9ba | 2026-11-22T18:03:03.412341472 |

XMR1 supply now (L4, L13): max 20000000.0, total 19999998.3225840814, deployer balance 13398825.6507255491.

Replay: `curl -s https://api.hyperliquid.xyz/info -H 'content-type: application/json' --data '{"type":"tokenDetails","tokenId":"0x700beac50c950503f401d218e52014e7"}'` returns HXMR.

**4. A666.**
- **Epoch-8 holding.** The reader log (L11, block 0x282f9fb) has spot row (404, 0x8db33fac, 0x87a12f0c0), which is 23.773347 XMR1 at $364.078 = $8,655.35. Against L9 `"gross_assets": 2859789254961` that is 30.27%.
- **The fills** (B14, verbatim `px`/`sz`/`dir`):
  - Sep 30 18:48: 542.49/0.05, 542.4/0.35, 542.39/0.5, 542.32/10.16, 542.28/11.06, 542.28/1.65, all "Sell". That is 23.77 XMR1, a VWAP of $542.30, $12,890.51.
  - Nov 21: 0.706926/0.003347 "Spot Dust Conversion".
  - 23.773347 − 23.77 − 0.003347 = 0, the balance held now (L12).
  - The holding itself is buys 2-4 net of their XMR1 fees (`startPosition` 0.0 shows the first 0.16 lot had left).
- **Counterfactual.** 23.773347 × (494.68 − 0.7157) = **$11,743.18**. For scale only, that is 41.35% of the Aug 2 `"verified_net_assets": 2839694289118` (L9).

Replay of the fills, which prints the 7 fills and 23.773347:
```
curl -s https://api.hyperliquid.xyz/info -H 'content-type: application/json' --data '{"type":"userFillsByTime","user":"0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0","startTime":1790794000000,"endTime":1795219300000}' | python3 -c "import json,sys;f=[x for x in json.load(sys.stdin) if x['coin']=='@260'];[print(x['px'],x['sz'],x['dir']) for x in f];print(round(sum(float(x['sz']) for x in f),6))"
```

**5. The jump-risk term.**
- h_b = max(h_peg 99.9%, J × L), where J = 1 for a non-canonical token whose reserve cannot be checked publicly.
- Alternatively, B_max = (V_liq − ρ_min V_NAV) / ((1 − ρ_min) L). On the paper's example that is **$667,778**, 6.68% of NAV.
- L comes from this one event.

**6. Runs.** "9 PASS, 0 FAIL" from the offline replay; "Ran 12 tests", "OK". `clean_clone_rerun.txt` records a fresh LF clone of 9ef0361 running both with exit code 0, printing "same 12 tests, same results", `report identical` and `run output identical`, and leaving the clone unchanged.
