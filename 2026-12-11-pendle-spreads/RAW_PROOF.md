# Raw proof: sUSDe's PT pays 4.456% fixed (+13 bp over the bill) but 3.803% after a $250K buy; sUSDfr +1702 bp, +532 bp of it above realized yield; reUSDe cannot fill $250K

"L" means a line of `reads_pendle_spreads.json`. Block 26609525 (0x1960775) is the last Ethereum block at or before 2026-12-11 21:00 UTC; the window start is block 26394233, exactly 30 days earlier.

**1. sUSDe** (market 0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2; hex words shown without leading zeros):

| Line | Read | Raw | Decode |
|---|---|---|---|
| L247 | `_storage()` word 3 | `0x9d9209b27da94a` | lastLnImpliedRate 44352141690513738 |
| L249 | `expiry()` | `0x6b7f6f00` | 1803513600 = 2027-02-25 00:00, 75.125 days |
| L253 | SY `exchangeRate()`, close | `0x1186dc3e645d4c6a` | 1262938906053921898 |
| L254 | SY `exchangeRate()`, 30 d earlier | `0x11746f940946828a` | 1257752877544669834 |
| L255 | RouterStatic `swapExactSyForPtStatic`, $250,000 | word 1 `0x355a9c4db23f2f295357` | PT out 251956.893413 |

- PT price = exp(−0.044352142 × 75.125 / 365) = 0.9909129; fixed = (1 / 0.9909129 − 1) × 365 / 75.125 = **4.456%**.
- Bill: 8-week 4.19 and 13-week 4.26 discount → 4.2761% and 4.3662% simple; at 75.125 days 4.3253%. Spread **+13 bp**.
- Realized: (1262938906053921898 / 1257752877544669834 − 1) × 365 / 30 = 5.017%; residual −56 bp.
- $250,000 buys 251956.893 PT: price 0.9922332, fixed **3.803%**, below the 4.325% bill.

**2. sUSDfr** (market 0x687dedecd5d2899ef497b3ff13af066ac3d152b0; the SY has 24 decimals):
- **L265** `_storage()` word 3: `0x2e882032baa2f8d` = 209560332801814413. Over 47.125 days: PT price 0.9733065, fixed **21.242%**, bill 4.220%, spread **+1702 bp**.
- **L271 / L272** SY rate `0xf4e461c26a` / `0xf1baa91869` = 1051803632234 / 1038218762345. (ratio − 1) × 365 / 30 = 15.920% realized, so the residual is **+532 bp**: unexplained, not credit.
- At 0% / 50% recovery the spread compensates a 17.02% / 34.04% annual loss probability.

**3. reUSDe, $250,000:** L202 `"message": "execution reverted: Slippage: APPROX_EXHAUSTED"`. L203: $100,000 fills, with PT out `0x1619da2ee401312c6f42` = 104368.953, so the fixed yield is 10.021% against 12.248% at the margin.

**4. Bills** (Treasury CSV row, verbatim): `12/11/2026,4.11,4.18,4.11,4.19,4.19,4.28,4.26,4.36,4.33,4.45,4.40,4.56,4.47,4.68`.

Replays. The first returns the sUSDe `_storage()` result above:
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'content-type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2","data":"0xc3fb90d6"},"0x1960775"]}'
curl -s "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv" | grep '^12/11/2026'
```

**5. All seven markets** (generated from the archive: `_storage()` word 3 = lastLnImpliedRate; SY `exchangeRate()` at the close and at the window start, with its block; RouterStatic PT-out word, with the size that filled):
```
L265 sUSDfr 0x2e882032baa2f8d | L271 0xf4e461c26a | L272 close - 30 d block 26394233 0xf1baa91869 | L273 $250,000 0x36467215c6c36f2ea470
L146 apyUSD 0x212b5da77adbdad | L152 0x1470c1b236e0975a | L153 close - 30 d block 26394233 0x143770ac3c686314 | L154 $250,000 0x3625601096a688e56a96
L282 sUSDx 0x1b3fc13f45b818a | L288 0xeb6c66bdd0bbe55 | L289 close - 30 d block 26394233 0xe90eb307667f65a | L290 $250,000 0x3652ac222ff43cab9496
L192 reUSDe 0x1a7ec378c34a818 | L198 0x143bd3765e32119c | L201 close - 14 d block 26509097 0x142450f9b91b06d4 | L203 $100,000 0x1619da2ee401312c6f42
L341 strUSD 0x167eea70d789a0b | L348 0xe8787c1436692ce | L349 close - 30 d block 26394233 0xe690748e6c26184 | L350 $250,000 0x35f9aec79cd267bf6823
L178 reUSD 0xfd71a35a939b5c | L184 0xf87eef504093e84 | L189 close - 14 d block 26509097 0xf7d84ed1cf99e74 | L190 $250,000 0x35d3ffc2f51bcaabb619
L247 sUSDe 0x9d9209b27da94a | L253 0x1186dc3e645d4c6a | L254 close - 30 d block 26394233 0x11746f940946828a | L255 $250,000 0x355a9c4db23f2f295357
```
Replay of L255, the sUSDe $250,000 quote. The calldata is `swapExactSyForPtStatic(market, SY in)`, and the call returns `0x...355a9c4db23f2f295357` as its first word:
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'content-type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x263833d47ea3fa4a30f269323aba6a107f9eb14c","data":"0xb1f36065000000000000000000000000643c3a3ba7af0151ad7e1ab5873a32aa197fd0a20000000000000000000000000000000000000000000029eaf1c2e177b731718b"},"0x1960775"]}'
```
The candidate list was Pendle's active-market API, pulled 2026-12-14T06:12:01Z. A market delisted between the close and the pull would be missing from it, but it would have had under 30 days to maturity, so it changes nothing.

**6. Cross-check.** Pendle's own API hourly record at the close (L256) shows `"impliedApy": 0.04535049444737882` for sUSDe, which equals exp(0.044352142) − 1 on-chain. All seven markets agree within 1.0 bp.

**7. Runs.** The replay prints "34 PASS, 0 FAIL"; the tests print "Ran 8 tests" and "OK". `clean_clone_rerun.txt` is a fresh LF clone of ba285d8: hashes check, tests pass, the replay output is identical, and `git status` is empty. The pinned commit adds only that transcript and this file.
