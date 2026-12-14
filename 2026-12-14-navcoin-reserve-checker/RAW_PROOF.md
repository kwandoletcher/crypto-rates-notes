# Raw proof: the checker reproduces A666 epoch-8's published Aave assets and liabilities to the unit, and its 26 tests pass

**1. Published values.** postfiatl1v2 at db159c4, `tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json`, sha256 `943af79761b91fd03479795acabd6898dc6a2e2d2837370957add90b25bb53e1`:
- `gross_assets` 56466228620 and `total_liabilities` 20094965843 (USD, 1e8);
- `quantity_evidence.proof.owner` 0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0 and pool 0x794a61358d6845594f94dc1db02a252b5b4814ad;
- checkpoint `source_height` 490442989, `source_block_hash` 0xcc2f57c613f7826d10c661cc9ad337a43a10d38cc052da612244cc2bb31bf8a1, `source_timestamp_ms` 1785702900000.

```
curl -sL https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json | python3 -c "import json,sys; d=json.load(sys.stdin); c=d['quantity_evidence']['proof']['checkpoint_certificate']['checkpoint']; print(d['gross_assets'], d['total_liabilities'], c['source_height'], c['source_block_hash'])"
```

**2. Chain read** (`reads_epoch-8.json` L4-L9, pulled from `https://arbitrum-one.public.blastapi.io` at 2026-12-14T02:16:11Z; the leg file is committed byte for byte as `reads_epoch-8_leg.json`, same sha256, so replays need no network). Block 490442989 = 0x1d3b90ed. `getUserAccountData(owner)`, calldata `0xbf92857c0000000000000000000000001455bd7fbfbf92a171ef36025e13959e3b0ad8c0`:
```
0x0000000000000000000000000000000000000000000000000000000d25a6458c00000000000000000000000000000000000000000000000000000004adc0d85300000000000000000000000000000000000000000000000000000005d6c42c1d00000000000000000000000000000000000000000000000000000000000020d00000000000000000000000000000000000000000000000000000000000001f4000000000000000000000000000000000000000000000000020c1bb847a5e4cea
```
- Word 0 = 0xd25a6458c = **56466228620** = `gross_assets`, difference 0.
- Word 1 = 0x4adc0d853 = **20094965843** = `total_liabilities`, difference 0.
- Liquidation threshold 0x20d0 = 8400 bp.
- HF 0x20c1bb847a5e4cea / 1e18 = **2.3604**.
- ETH (L12, oracle `getAssetPrice(WETH)`) = 0x2bc353cc64 / 1e8 = $1,879.61, so the liquidation price is 1,879.61 / 2.36037 = $796.32.

- USDC reserve (L36): `getReserveData(USDC)` on 0x243aa95cac2a25651eda86e80bee66114413c43b, calldata `0x35ea6a75000000000000000000000000af88d065e77c8cc2239327c5edb3a432268e5831`. Word 5 = 0x14e6d2839a0ee6f6db3818 / 1e27 = 2.5269% APR, so supply APY is 2.5590%. Word 6 = 0x1d384a8f55b7735ace95c6 / 1e27 = 3.5325% APR, so borrow APY is 3.5956%.
- Bill: the Treasury 07/31/2026 row (latest before the checkpoint), 13-week CEY 3.77, APY 3.8237%. Borrow spread = 3.5956 − 3.8237 = **−22.8 bp**. Sleeve drag = 7.00% of NAV (the paper's $700,000 sleeve over $10M) × (3.8237 − 2.5590) = **8.9 bp**.
- Candles: `reads_epoch-8_ETH-USD.csv.gz`, sha256 38f03d969b6a755af3f55d1052e58b219e77717d89b00c1a9311ee581fcb8759. It has 25,921 closes and 25,920 orders, from which the timing option is 3.12 bp.

Replays (keyless):
```
curl -s -X POST https://arbitrum-one.public.blastapi.io -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x794a61358d6845594f94dc1db02a252b5b4814ad","data":"0xbf92857c0000000000000000000000001455bd7fbfbf92a171ef36025e13959e3b0ad8c0"},"0x1d3b90ed"]}'
curl -s -X POST https://arbitrum-one.public.blastapi.io -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":["0x1d3b90ed",false]}'   # hash 0xcc2f57c6...f8a1, timestamp 0x6a6fa9f4 = 1785702900
```

**3. Tests** (`test_output.txt`, `python -m unittest test_navcoin_reserve_check -v`): "Ran 26 tests", "OK".
- From the white paper's sec. 1.5 worked example: ratio 86.00%, r_max $666,666.67 (below the $700,000 sleeve), in-kind cap $2,000,000, and 84.95% after the full sleeve.
- The Aave rate model at 4.2247% APR, and HF 1.7789 for the Dec 8 row.
- Timing option: the redeem payoff breaks even at exactly the spread, plus a hand-computed path.
- Threshold boundaries and input validation.
- The epoch-8 reconciliation above.

**Clean-clone rerun** (`clean_clone_rerun.txt`, Git Bash): a fresh LF clone of 8113758 ran the tests with exit code 0 ("Ran 26 tests", "OK", same results as `test_output.txt`). It then replayed both profiles with exit code 0, printing `report identical` and `run output identical` for each, and left the clone unchanged.

**4. Sample reports.** `python navcoin_reserve_check.py --profile profiles/a666_example.json --archive reads_epoch-8.json` writes `sample_report_epoch-8_example.md`. Every metric has a threshold except the in-kind cap and the issue-side option, which are reported only:
- HF 2.3604 PASS;
- ETH drop to liquidation 57.63% PASS;
- spread −22.8 bp PASS;
- gate 86.00% PASS;
- r_max 6.67% of NAV PASS;
- sleeve ≥ r_max PASS;
- drag 8.9 bp PASS;
- option 3.12 bp vs 5.0 bp PASS.

`profiles/a666_stress.json` tightens the thresholds and sets a 1 h price age with a 1 h window. On the same reads it FLAGs HF, liquidation distance, spread, r_max share, drag and the option (22.44 / 33.87 bp), in `sample_report_epoch-8_stress.md`.

The composition and facility inputs are the white paper's and the spec's worked examples, labelled as assumptions, because Post Fiat publishes none for A666.
