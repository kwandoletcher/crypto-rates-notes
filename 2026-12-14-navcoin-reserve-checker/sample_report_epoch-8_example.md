# NAVCoin reserve check: A666 epoch 8 (Aave leg), with the white paper's worked composition example

Leg file: `reads_epoch-8_leg.json` (sha256 `943af79761b91fd0...`). Owner `0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0`, Aave pool `0x794a61358d6845594f94dc1db02a252b5b4814ad`.
Checkpoint: Arbitrum block 490442989 (2026-08-02 20:35:00 UTC), hash `0xcc2f57c613f7826d10c661cc9ad337a43a10d38cc052da612244cc2bb31bf8a1`.

## Reconciliation with the published proof (to the unit)

| Item | Published | Chain read | Difference |
|---|---|---|---|
| gross_assets (1e8 USD) | 56466228620 | 56466228620 | 0 |
| total_liabilities (1e8 USD) | 20094965843 | 20094965843 | 0 |

## Metrics and thresholds

| Metric | Value | Threshold | Result |
|---|---|---|---|
| Collateral / debt | $564.66 / $200.95 | - | - |
| Health factor | 2.3604 | >= 1.5 | PASS |
| ETH liquidation price (drop) | $796.32 (57.63%) at ETH $1,879.61 | drop >= 40% | PASS |
| USDC borrow APY vs 3-month bill (07/31/2026 row) | 3.5956% vs 3.8237% = -22.8 bp | <= 100 bp | PASS |
| USDC utilization | 79.49% | - | - |
| V_liq / V_NAV (white paper gate) | 86.00% | >= rho_min 85.00% | PASS |
| Instant cash cap r_max (share of V_NAV) | $666,666.67 (6.67%) | >= 5.00% | PASS |
| On-chain sleeve covers r_max | $700,000.00 vs $666,666.67 | sleeve >= r_max | PASS |
| In-kind subscription cap | $2,000,000.00 | reported | - |
| Sleeve drag (7.00% of NAV in the on-chain sleeve, yield 2.5590%) | 8.9 bp/yr | <= 25 bp | PASS |
| Timing option, ETH-USD, 5 min age, 0 min window: redeem floor / upper | 3.12 / 3.12 bp | upper <= 5.0 bp (redeem spread 5.0 bp) | PASS |
| Timing option: issue floor / upper | 0.17 / 0.17 bp | - | - |

Candles: 25921 Coinbase 5-minute closes over 90 days to the checkpoint, 0 gaps, 25920 orders; archive `reads_epoch-8_ETH-USD.csv.gz` sha256 `38f03d969b6a755a...`.

## Checks

- PASS block hash at source_height equals the leg's source_block_hash
- PASS block time equals the leg's source_timestamp_ms
- PASS reconciliation: chain collateral 56466228620 = published gross_assets 56466228620
- PASS reconciliation: chain debt 20094965843 = published total_liabilities 20094965843
- PASS health factor recomputes from collateral x liquidation threshold / debt (within 1e-4)
- PASS ETH-USD candles: 25921 of 25921 5-minute closes, 0 gaps

Profile notes: Post Fiat publishes no rho_min, haircut or facility spreads for A666, so these are example settings, not A666 parameters. Composition is the white paper's worked NAV-epoch example (sec. 1.5): E $7,000,000 at h 0.80, C $3,200,000 of which $700,000 is the on-chain pfUSDC instant-redemption sleeve, L $200,000, rho_min 0.85. Facility multipliers follow the reserve-redemption spec's pfBTC example (issue 1.005, redeem 0.9995). Thresholds are illustrative and configurable.
