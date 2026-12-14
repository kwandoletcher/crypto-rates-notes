# Raw proof: rules fixed first put XMR1 in Tier B at a 6.0% haircut before its break (not flagged, as predicted); UBTC, UETH and USOL Tier A at 1.0%

"L" means a line of `reads_bridged.json`; "B" means a line of `reads_bridged_bulk.json`.

**1. Rules before results.**
- `RULES.md` was committed alone in c3825e7 at 2026-12-14T06:02:33Z, and it is unchanged: its sha256 is `f637c8fb865461ffa88942fa500d303cde14570c31708ea148f22e32eef9d857` in `SHA256SUMS.txt`.
- The results commit fcbbf28 is at 06:23:21Z.
- Its prediction, before the run: XMR1 "Tier B at about a 6% haircut", not flagged.

**2. XMR1's tail, the control** (4,441 traded pre-break hours; 0.1st percentile at position 0.001 × 4,440 = 4.44):

| UTC | XMR1 o/h/l/**c** | KuCoin XMR-USDT close | Coinbase USDT-USD close | Basis |
|---|---|---|---|---|
| Sep 4 08:00 | B100: 535.93/546.85/504.36/**537.02** | B90: 552.14 | B80: 0.99985 | 537.02 / (552.14 × 0.99985) − 1 = −272.4 bp |
| Sep 4 10:00 | B100: 545.99/558.37/530.0/**532.46** | B90: 548.95 | B80: 0.99994 | 532.46 / (548.95 × 0.99994) − 1 = −299.8 bp |

- T = −299.8 + 0.44 × (−272.4 + 299.8) = **−287.7 bp**.
- Tier A needs T ≥ −200 bp, so XMR1 is Tier B: max(5%, 2 × 2.877%) = 5.75%, rounded up to **6.0%**.
- Not ineligible: median −1.4 bp, run 7 h, median hourly volume $53,441.

**3. XMR2, Tier B at 10.5%** (354 observed hours < 2,000, so T = the worst hour): B97 `"c": "528.47", "t": 1794495600000, "v": "0.06"`, with the KuCoin row (B89) `["1794495600","547.2","557.14","559.57","542.2",...]` (time, open, **close**, high, low) and Coinbase USDT-USD 0.99865 (B86). That gives 528.47 / (557.14 × 0.99865) = 528.47 / 556.388 − 1 = −501.8 bp. It is one hour with two trades totalling 0.06 XMR, and max(5%, 2 × 5.018%) = 10.04%, rounded up to 10.5%.

**4. UBTC, Tier A at 1.0%:** the 0.1st percentile is −9.0 bp (−10.2 and −8.9 bp bracket it), so max(1%, 0.09%) = 1.0%.

**4b. Monero follow-up** (labelled, sets no tier). KuCoin's closes end 2026-11-30 08:00 UTC, so later hours use Bitfinex. The row for the hour ending at the close (B101): `[1797019200000, 321.49, 321.11, 325.74, 320.68, 49.23402484]` (open time, open, close, high, low, volume). The two sources overlap on 4,724 hours, median gap +2.7 bp. XMR2 stays at B, 10.5%. HXMR's float is 73,662 × 321.11 = $23,653,605.
```
curl -s "https://api-pub.bitfinex.com/v2/candles/trade:1h:tXMRUSD/hist?start=1797019200000&end=1797022799999&limit=10&sort=1"
```

Replay of the two XMR1 candles (prints `1788508800000 537.02` and `1788516000000 532.46`):
```
curl -s https://api.hyperliquid.xyz/info -H 'content-type: application/json' --data '{"type":"candleSnapshot","req":{"coin":"@260","interval":"1h","startTime":1788508800000,"endTime":1788516000000}}' | python3 -c "import json,sys;[print(c['t'],c['c']) for c in json.load(sys.stdin)]"
```

**5. Supply.**
- **UBTC genesis** (L3): `"userBalances": [["0xf036a5261406a394bd63eb4df49c464634a66155", "21000000.0"]]`. The holder moved all 21,000,000 to 0x574b…96fa on 2025-02-01, so the pre-registered float equals the mint.
- **Post-hoc** (labelled, sets no tier), L5 `"total": "20987527.262160752"` at that second address, pulled 2026-12-14T06:11:36Z. 21,000,000 − 20,987,527.262 − 1.019 (the genesis holder) = 12,471.72 BTC in other hands.
- **XMR1, after the fact:** 112 outbound XMR1 transfers before the break, 1,408,763.74 XMR1 in all. Seven were of 100,000: five to 0xbeef…eb75 and two to 0x048b…5eb3, on 2026-10-20 and 2026-11-16. Every line, with its hash, is in `xmr1_outbound_prebreak.txt`.
- **XMR1 float:** not reconstructable. The rebuild misses the live 13,398,825.65 by 7,204.08 XMR1, against a tolerance of 20.

The seven 100,000 transfers, verbatim from `xmr1_outbound_prebreak.txt` (time, ms, amount, destination, hash):
```
2026-01-17 08:43 1768639428676 100000.00000000 0xbeef000000414d106d6456ac030ad0ab918ceb75 0x7f1f60643e986e9a809904338210160201bb0049d99b8d6c22e80bb6fd9c4885
2026-02-06 01:30 1770341428119 100000.00000000 0xbeef000000414d106d6456ac030ad0ab918ceb75 0xe603a8538ed5edc1e77d0434c244d70207da003929d90c9389cc53a64dd9c7ac
2026-03-10 03:03 1773111838954 100000.00000000 0xbeef000000414d106d6456ac030ad0ab918ceb75 0x8d77f5dc4ec522ae8ef10436c523c9020ef700c1e9c841803140a12f0dc8fc99
2026-06-14 16:48 1781455711629 100000.00000000 0xbeef000000414d106d6456ac030ad0ab918ceb75 0x28728e11b3d9d74829ec043db6f07001ed00a5f74edcf61acc3b396472ddb132
2026-07-03 12:38 1783082320222 100000.00000000 0xbeef000000414d106d6456ac030ad0ab918ceb75 0x96d322e7328cbbae984c043f1efa3802022800cccd8fda803a9bce39f1809599
2026-10-20 20:34 1792528462391 100000.00000000 0x048b75dc11fd31bc38808478fee0c08d4cc05eb3 0x8070315a473c486581e90446ff41050201ea003fe23f67372438dcad06302250
2026-11-16 11:30 1794828632727 100000.00000000 0x048b75dc11fd31bc38808478fee0c08d4cc05eb3 0x39a0702ce399776a3b1a0448eaa6a60203bb00127e9c963cdd691b7fa29d5154
```

Replay of the first 100,000 transfer (prints its hash, `spotTransfer XMR1 100000.0 0xbeef000000414d106d6456ac030ad0ab918ceb75`):
```
curl -s https://api.hyperliquid.xyz/info -H 'content-type: application/json' --data '{"type":"userNonFundingLedgerUpdates","user":"0x207700bd207df757825f9193ef9c648c1c65e06a","startTime":1768639428676,"endTime":1768639428676}'
```

**6. Runs.** The replay prints "35 PASS, 0 FAIL"; the tests print "Ran 8 tests" and "OK". `clean_clone_rerun.txt` is a fresh LF clone of fcbbf28: `sha256sum -c` passes on all 8 files (RULES.md and the gzip ledger archive included), the replay output is identical, and `git status` is empty. The pinned commit adds only that transcript and this file.
