# Raw proof: A666 Aave leg HF 1.7844 and ETH liquidation $805.56; USDC 86.37% used; $10M costs 178.8 bp over the bill (Dec 11, 2026 close)

Arbitrum block 532469264 (0x1fbcd610), the last block at or before 2026-12-11 21:00 UTC: block time 1797022800 = 21:00:00 UTC, next block 532469265 at 1797022801. Raws are verbatim from `a666_aave_reads_2026-12-11.json` (line numbers given), pulled from `https://arbitrum-one.public.blastapi.io` at 2026-12-13T04:24:39Z. The owner `0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0` is from Post Fiat's reserve-proof inputs (postfiatl1v2 db159c4, `tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json`).

**1. Position** (L3817): Pool `0x794a61358d6845594f94dc1db02a252b5b4814ad`, `getUserAccountData(owner)`, calldata `0xbf92857c0000000000000000000000001455bd7fbfbf92a171ef36025e13959e3b0ad8c0`:
```
0x0000000000000000000000000000000000000000000000000000000a16b1dd8000000000000000000000000000000000000000000000000000000004bfc7082e000000000000000000000000000000000000000000000000000000036c348f1300000000000000000000000000000000000000000000000000000000000020d00000000000000000000000000000000000000000000000000000000000001fa400000000000000000000000000000000000000000000000018c38d04401ee1fc
```
Collateral 0xa16b1dd80 / 1e8 = $433.30; debt 0x4bfc7082e / 1e8 = $203.97; liquidation threshold 0x20d0 = 8400 bp; HF 0x18c38d04401ee1fc / 1e18 = **1.7844**.

**2. ETH price** (L3833): oracle `0xb56c2f0b653b2e0b10c9b928c8580ac5df02c7c7`, `getAssetPrice(WETH)`, calldata `0xb3596f0700000000000000000000000082af49447d8a07e3bd95bd0d56f35241523fbab1` → `0x…2177e5d0b1` = $1,437.45. Liquidation price = 1,437.45 / 1.78442 = **$805.56**, a 43.96% drop.

**3. USDC reserve** (L3825): data provider `0x243aa95cac2a25651eda86e80bee66114413c43b`, `getReserveData(USDC)`, calldata `0x35ea6a75000000000000000000000000af88d065e77c8cc2239327c5edb3a432268e5831`. Word 2 = 0x84abcc393f0b (aToken supply 145,873,400.58 USDC); word 4 = 0x729752ab332e (variable debt 125,994,252.58); word 6 = 0x22f23125d85ab792067319 / 1e27 = 4.2247% APR. Cash (L3857): USDC `balanceOf(aToken 0x724d…c637)` = 0x1214b11e4691 = 19,880,080.20. Utilization = 125,994,252.58 / (125,994,252.58 + 19,880,080.20) = **86.37%**. The per-close CSV uses variable debt ÷ aToken supply, which is the same 86.37% here.

**4. Rate model and caps.**
- Strategy `0x429f16dba3b9e1900087cbaa7b50d38bc60fb73f` (L3849), `getInterestRateData(USDC)`, calldata `0x131e889c000000000000000000000000af88d065e77c8cc2239327c5edb3a432268e5831`. The words are `0x2f90193ef3075fa98000000`, `0`, `0x25391ee35a05c54d000000` and `0x52b7d2dcc80cd2e4000000`; ÷ 1e27 they give optimal 0.92, base 0, slope1 0.045 and slope2 0.10. These were read at Dec 11 only.
- Check: 0.045 × 0.86372 / 0.92 = 4.2247% APR, the live rate.
- Caps (L3841): `getReserveCaps(USDC)` = 0x082f130c and 0x0bebc200, a borrow cap of 137,302,796 USDC and a supply cap of 200,000,000. Borrow room = 137,302,796 − 125,994,252.58 = $11,308,543.
- **$10M:** u = 135,994,252.58 / 145,874,332.78 = 93.227%, past the kink. APR = 0.045 + 0.10 × (0.93227 − 0.92) / 0.08 = 6.0337%, so APY = **6.2195%**. Minus the 4.4319% bill (13-week CEY 4.36%, 12/10/2026 row) = **178.8 bp**.
- **$50M: infeasible.** It exceeds both cash and the cap room.

**5. The spike and the first borrow.**
- Nov 16 (L3393, block 524854859): `getReserveData(USDC)` words 2 and 4 = 0x953fde988f05 and 0x9522b2ce6692, so utilization = 163,976,261 / 164,101,550 = 99.92%. Word 6 = 14.22% APR, or 15.28% APY.
- Lowest HF (L3745): Dec 8, block 531530778, HF word `0x18afd7755530284f` = 1.7789.
- Cheaper than the bill on 112 of 127 closes: rows with `spread_over_bill_bp` < 0 in `a666_aave_closes_2026-12-11.csv`.
- First borrow (L777, L785): `getUserAccountData(owner)` debt word = 0 at block 472599491 and 0x4a7d3911c ($199.96) at block 472599492 (2026-06-12 04:08 UTC).

**Replay** (no keys; returns the raw in section 1). Swap in the contract, calldata and block from the JSON for any other read:
```
curl -s -X POST https://arbitrum-one.public.blastapi.io -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x794a61358d6845594f94dc1db02a252b5b4814ad","data":"0xbf92857c0000000000000000000000001455bd7fbfbf92a171ef36025e13959e3b0ad8c0"},"0x1fbcd610"]}'
```
`python build_a666_aave_leg.py` replays every read from the archive; `--fetch` re-reads them all from the node. `clean_clone_rerun.txt`: a fresh clone of 65ee31a printed `identical` against the run output, left both tables byte-identical, and passed 6/6 checks.
