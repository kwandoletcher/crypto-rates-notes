# Raw reads behind the joint exit figures (2026-12-09 close)
Block 26595172 (mined 20:59:59 UTC), the last at or before the 21:00 UTC close. (n) = line n of `morpho_close_reads_2026-12-09.jsonl`, [n] = line n of `morpho_simulations_2026-12-09.jsonl`, verbatim. USDC has 6 decimals.

## 1. Both vaults' plain withdraw draws on the same market
- Steakhouse Prime USDC `0xbeef088055857739c12cd3765f20b7679def0f51` and Gauntlet USDC Prime `0x8c106eedad96553e64287a5a6839c3cc78afa3d0`: liquidityData() (8, 56) payloads equal idToMarketParams(64d65c9a) (92) word for word. Idle USDC balanceOf (4, 52) = 0 and 0.
- Payload words: loan USDC, collateral cbBTC 0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf, oracle 0xa6d6950c9f177f1de7f7757fb33539e3ec60182a, IRM 0x870ac11d48b15db9a138cf899d20f13f79ba00bc, LLTV 0.86. Market id `0x64d65c9a2d91c36d56fbc42d69e979335320169b3df63bf92789e2c8883fcc64`.
- Line (8), verbatim:
```
{"label": "Steakhouse Prime USDC liquidityData()", "contract": "0xbeef088055857739c12cd3765f20b7679def0f51", "calldata": "0x2e029228", "raw": "0x000000000000000000000000000000000000000000000000000000000000002000000000000000000000000000000000000000000000000000000000000000a0000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48000000000000000000000000cbb7c0000ab88b473b1f5afd9ef808440eed33bf000000000000000000000000a6d6950c9f177f1de7f7757fb33539e3ec60182a000000000000000000000000870ac11d48b15db9a138cf899d20f13f79ba00bc0000000000000000000000000000000000000000000000000bef55718ad60000"}
```
- Line (91), verbatim:
```
{"label": "market(64d65c9a)", "contract": "0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb", "calldata": "0x5c60e39a64d65c9a2d91c36d56fbc42d69e979335320169b3df63bf92789e2c8883fcc64", "raw": "0x0000000000000000000000000000000000000000000000000000d27de8a6a07500000000000000000000000000000000000000000000000b6042bf87ddc98e070000000000000000000000000000000000000000000000000000bed7ee45a2ae00000000000000000000000000000000000000000000000a2d3d828445b0d986000000000000000000000000000000000000000000000000000000006b19c0170000000000000000000000000000000000000000000000000000000000000000"}
```
- Decode: w0 totalSupplyAssets 231438215979125 - w2 totalBorrowAssets 209834624787118 = free cash **21603591192007 = $21,603,591.192007**. Accrual adds the same interest to both, so free cash is the same after accrual.

## 2. Simulation: each vault can pull exactly that cash, and not 1 unit more
- Steakhouse Prime USDC, holder 0x087e2aac2e2457a5107700a58543e35ff63391b4: [3] returns penalty shares 207293858778569867272; +1 [4] reverts `execution reverted: insufficient liquidity`.
- Gauntlet USDC Prime, holder 0xf014fef41ccb703975827c8569a3f0940cfd80a4: [19] returns penalty shares 2066517225595387547931; +1 [20] reverts `execution reverted: insufficient liquidity`.
- Jointly, plain withdraw reaches $21.60M, not $43.21M. forceDeallocate charges a penalty in any market; a plain withdraw reaches this one without it.

## 3. Per market ($M; vault supply = expectedSupplyAssets; others = supply - both vaults, stored totals)
| Market id (market() line) | Coll. | Free | Steak. | Gaunt. | Others | Ceil. | Floor |
|---|---|---|---|---|---|---|---|
| 0x64d65c9a2d91c36d56fbc42d69e979335320169b3df63bf92789e2c8883fcc64 (91) | cbBTC | 21.60 | 36.59 | 39.02 | 155.83 | 21.60 | 0.00 |
| 0x3a85e619751152991742810df6ec69ce473daef99e28a64ab2340d7b7ccfee49 (96) | WBTC | 6.53 | 19.92 | 17.69 | 33.47 | 6.53 | 0.00 |
| 0x7e585a933ffe8443c371b4f8cfeb4430f5f6a14c2f32a898c26662c67a1cb8b8 (101) | wstETH | 2.88 | 24.58 | 4.29 | 2.56 | 2.88 | 0.32 |
| 0xb323495f7e4148be5643a4ea4a8221eef163e4bccfdedc2a6f4696baacbc86cc (106) | wstETH | 3.05 | 8.24 | 7.33 | 17.32 | 3.05 | 0.00 |
| 0xbc99de6a88904cd0e69042ad6f266e63182801f030c636507c3caf590ffd84fe (110) | cbBTC | 0.88 | 4.72 | 1.87 | 3.34 | 0.88 | 0.00 |
| 0x94b823e6bd8ea533b4e33fbc307faea0b307301bc48763acc4d4aa4def7636cd (114) | WETH | 0.95 | 2.75 | 2.41 | 5.14 | 0.95 | 0.00 |
| 0x85252bb8485c99bba46fe149c7dd2aad83672640f53c630890673cf1848ba16e (119) | weETH | 0.45 | 3.25 | 0.00 | 1.66 | 0.45 | 0.00 |
| 0x09dc9e7eb5d8fc54b2bc41d1135fd4e99057a580f680321faeb90c7a21e631c1 (124) | WBTC | 0.06 | 0.04 | 0.16 | 0.44 | 0.06 | 0.00 |
| 0x34377fc4f617c51818e92c79df31ff270c6a91bc94ad32e367fdf59b9f4ac5dd (128) | weETH | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
Ceiling $36.40M = sum of min(both vaults' supply, free); floor $0.32M = sum of max(0, free - others); combined assets $172.86M.
- Floor 7e585a93 (101): free 2880658408526 - others 2564102457736 = 316555950790. Others = w0 31432848194228 - 24579655268563 - 4289090467929; vault amounts = position shares (103, 104) x (w0+1)/(w1+1e6).
- Penalty Steakhouse Prime USDC: 10000000000000/1e18 (9) x 14,773,999.620033 forced outside the withdraw market = $147.74 (rounded up per market).
- Penalty Gauntlet USDC Prime: 100000000000000/1e18 (57) x 14,342,112.747613 forced outside the withdraw market = $1,434.21 (rounded up per market).

## Replay (keyless)
Free cash, line 91: `curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb","data":"0x5c60e39a64d65c9a2d91c36d56fbc42d69e979335320169b3df63bf92789e2c8883fcc64"},"0x195cf64"]}'` returns its `raw`. Any other line: the same call with that line's `contract` and `calldata` (simulations add its `from`).
