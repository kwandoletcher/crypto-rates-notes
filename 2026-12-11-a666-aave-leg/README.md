# A666's Aave v3 Arbitrum leg: financing cost, liquidation distance and a size curve (Jun 12 to Dec 11, 2026)

## Decision

**Question:** what does the leveraged leg of Post Fiat's A666 NAVCoin reserve cost to finance against the 3-month bill, how far is it from liquidation, and what would the same leg cost at the size a real reserve needs?

**Answer, from 127 closes (Jun 12 to Dec 11, 2026, 4:00 PM ET; 1:00 PM on Nov 27) on Arbitrum:**
- **Financing: cheaper than the bill most days, with spikes.** USDC variable debt on Aave v3 Arbitrum cost less than the 3-month bill on 112 of 127 closes. The mean spread over the bill was +7.5 bp, ranging from −86.8 bp (Oct 16) to +1,098.5 bp (Nov 16).
  - The spikes come from utilization crossing the rate kink: 92% at Dec 11. The parameters were read at Dec 11 only, and the Sep-Oct closes fit a lower kink. On Nov 16 the USDC reserve was 99.92% used and the borrow rate was 15.28%.
- **Liquidation distance: wide at this size.** The leg's health factor never fell below 1.7789 (Dec 8). At the Dec 11 close it was 1.7844, so ETH could fall 43.96%, to $805.56, before liquidation.
- **The leg is small.** About $200 of USDC debt against $433-$812 of WETH. On-chain, debt grew $4.01 between the first and last close ($199.96 to $203.97), under the $4.08 the bill would have cost. The close-sampled estimate of $4.18 overstates, because each close's rate is held until the next close.
- **Size curve at the Dec 11 close:**
  - $1M more debt costs 4.3502% APY, 8.2 bp under the bill.
  - $10M costs 6.2195% APY, 178.8 bp over the bill, because it pushes utilization to 93.23%, past the kink.
  - $50M is infeasible. The reserve held $19,880,080 of USDC cash, and the borrow cap left $11,308,543 of room.

**For a NAVCoin issuer sizing a leveraged reserve:**
- At a few million dollars, this leg finances at or under the bill on most days. Plan for kink spikes and set the reserve's liquidity floor for them. The sample has closes at 15% (Nov 16 and Nov 20) and 10.8% (Nov 17), with 4.4% closes between them.
- At $10M the leg pays about 1.8 points over the bill, and the borrow-cap room is close to binding.
- Above about $11.3M, the leg needs a second venue or a cap raise.

## Who uses this

A NAVCoin issuer (Post Fiat's A666 or a new leveraged reserve) deciding how much USDC to borrow against crypto collateral, which venue, and what liquidity floor and health factor to hold.

## Sources

- **The position:** owner `0x1455bd7fbfbf92a171ef36025e13959e3b0ad8c0`, from Post Fiat's own reserve-proof inputs: postfiatl1v2 at db159c4, [`tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json`](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json), field `quantity_evidence.proof.owner`. The policy lists positions `collateral-weth` and `debt-usdc` on pool `0x794a…14ad`, and gross assets of 56466228620 against liabilities of 20094965843 (1e8 USD). The leg is the "Aave debt + collateral, Arbitrum" line in Post Fiat's proof-of-leverage post.
- **Contracts on Arbitrum, discovered on-chain at the Dec 11 close:**
  - Aave v3 Pool [`0x794a61358d6845594f94dc1db02a252b5b4814ad`](https://arbiscan.io/address/0x794a61358d6845594f94dc1db02a252b5b4814ad)
  - Addresses provider `0xa97684ead0e402dc232d5a977953df7ecbab3cdb`
  - Data provider [`0x243aa95cac2a25651eda86e80bee66114413c43b`](https://arbiscan.io/address/0x243aa95cac2a25651eda86e80bee66114413c43b)
  - Oracle `0xb56c2f0b653b2e0b10c9b928c8580ac5df02c7c7`
  - USDC [`0xaf88d065e77c8cc2239327c5edb3a432268e5831`](https://arbiscan.io/address/0xaf88d065e77c8cc2239327c5edb3a432268e5831), its aToken `0x724dc807b04555b71ed48a6896b6f41593b8c637` and its variable debt token `0xf611aeb5013fd2c0511c9cd55c7dc5c1140741a6`
  - USDC rate strategy `0x429f16dba3b9e1900087cbaa7b50d38bc60fb73f`
- **The first borrow:** found by bisection on `getUserAccountData(owner)`. Block 472599491 shows debt 0. Block 472599492, at 2026-06-12 04:08 UTC, shows $199.96 of debt. Both reads are archived.
- **Archive node:** `https://arbitrum-one.public.blastapi.io`, keyless, pulled 2026-12-13T04:24:39Z. Tenderly's Arbitrum gateway, arb1.arbitrum.io, 1rpc and drpc did not serve these historical reads.
- **The bill:** [Treasury's daily bill rates CSV](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv), the 13-week coupon-equivalent rate from the latest row published before each close.

## Observed and assumed

| Item | Status |
|---|---|
| Collateral, debt, health factor, liquidation threshold (`getUserAccountData`) | observed at each close block |
| USDC total supply, total variable debt, borrow rate (data provider `getReserveData`) | observed at each close block |
| ETH price (Aave oracle `getAssetPrice`) | observed at each close block |
| USDC cash in the aToken, borrow and supply caps, rate-strategy parameters | observed at the Dec 11 close block |
| 3-month bill | observed, from the latest Treasury row before each close |
| Collateral is WETH only and debt is USDC only | from Post Fiat's reserve-proof policy; the liquidation price moves ETH alone with debt fixed |
| Size curve | assumed: supply fixed, no new deposits; the whole added debt priced at the post-borrow utilization |
| Interest accrued | estimated as close-to-close debt × borrow APY × days/365, which overstates; on-chain debt growth ($4.01) is observed |

## Method

1. **Closes:** every NYSE trading day from Jun 12 to Dec 11, 2026 at 4:00 PM ET (1:00 PM on Nov 27). Holidays skipped: Jun 19, Jul 3, Sep 7 and Nov 26. Each close is read at the last Arbitrum block at or before it, checked against the next block's time.
2. **Health factor:** HF = collateral × liquidation threshold ÷ debt. The ETH liquidation price is ETH ÷ HF, so the ETH drop to liquidation is 1 − 1/HF.
3. **Rates:** the borrow APY is (1 + APR/31,536,000)^31,536,000 − 1 from the reserve's variable borrow rate. The bill APY is (1 + CEY × 91/365)^(365/91) − 1.
4. **Rate model:** base + slope1 × u/optimal below the kink, and base + slope1 + slope2 × (u − optimal)/(1 − optimal) above it, with u = debt ÷ (debt + cash). At the Dec 11 close it reproduces the live rate, 4.2247% APR.
5. **Size curve:** add $1M, $10M or $50M of debt at the Dec 11 close, recompute u and the rate, and check against the reserve's cash and the borrow cap.

## Results

**Selected closes** (the first, the first of each month, and the last; all 127 are in `a666_aave_closes_2026-12-11.csv`)

| Close | Collateral | Debt | HF | ETH | ETH liq. price | ETH drop to liq. | USDC borrow APY | Utilization | Bill APY | Spread |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-06-12 | $499.45 | $199.96 | 2.0981 | $1,664.79 | $793.47 | 52.34% | 3.3395% | 73.91% | 3.7620% | −42.2 bp |
| 2026-07-01 | $485.09 | $200.28 | 2.0346 | $1,616.08 | $794.31 | 50.85% | 3.5407% | 78.29% | 3.8854% | −34.5 bp |
| 2026-08-03 | $561.73 | $200.96 | 2.348 | $1,869.79 | $796.34 | 57.41% | 3.6222% | 80.07% | 3.8237% | −20.2 bp |
| 2026-09-01 | $726.47 | $201.52 | 3.0281 | $2,416.35 | $797.98 | 66.98% | 3.5012% | 77.46% | 3.9266% | −42.5 bp |
| 2026-10-01 | $812.23 | $202.19 | 3.3744 | $2,699.44 | $799.97 | 70.37% | 3.9610% | 87.45% | 4.1945% | −23.3 bp |
| 2026-11-02 | $675.85 | $202.79 | 2.7995 | $2,244.26 | $801.66 | 64.28% | 3.8262% | 80.46% | 4.1429% | −31.7 bp |
| 2026-12-01 | $507.40 | $203.70 | 2.0924 | $1,683.68 | $804.67 | 52.21% | 6.4803% | 93.42% | 4.3802% | 210.0 bp |
| 2026-12-11 | $433.30 | $203.97 | 1.7844 | $1,437.45 | $805.56 | 43.96% | 4.3152% | 86.37% | 4.4319% | −11.7 bp |

**Window summary:**
- Average debt was $201.83. On-chain, debt grew $4.01 between the first and last close. The close-sampled interest estimate is $4.18, against $4.08 at the bill, over 0.499 years; it overstates because each close's rate is held until the next close.
- Spread over the bill: mean 7.5 bp, minimum −86.8, maximum 1,098.5. 15 of 127 closes were above the bill.
- The lowest health factor was 1.7789 on 2026-12-08, with ETH at $1,432.74, a 43.78% drop from liquidation.

**Utilization spikes** (from the per-close CSV):
- 2026-11-16: utilization 99.92%, borrow 15.2829%, +1,098.5 bp.
- 2026-11-20: utilization 99.72%, borrow 15.0799%, +1,075.1 bp.
- 2026-11-17: utilization 95.96%, borrow 10.7996%, +647.1 bp.

**Size curve at the Dec 11 close (block 532469264):**
- USDC reserve debt $125,994,253 and cash $19,880,080, so utilization was 86.37%.
- Borrow cap 137,302,796 USDC, leaving $11,308,543 of room. Supply cap 200,000,000 USDC.
- Rate model: optimal utilization 92%, base 0.00%, slope1 4.50%, slope2 10.00%. Bill 4.4319% (the 2026-12-10 row).

| Added debt | Utilization after | Borrow APY | Spread over bill | Yearly cost | Within cash | Within borrow cap |
|---|---|---|---|---|---|---|
| $1,000,000 | 87.06% | 4.3502% | −8.2 bp | $43,502 | yes | yes |
| $10,000,000 | 93.23% | 6.2195% | 178.8 bp | $621,949 | yes | yes |
| $50,000,000 | 120.65% | n/a (exceeds cash) | n/a | n/a | no | no |

## Measured results and judgment

**Measured:**
- Over 127 closes, the leg's USDC debt was cheaper than the bill on 112 of them.
- Mid-November utilization spikes took the rate to 15%.
- The leg never came closer than 43.78% of an ETH drop to liquidation.
- At the Dec 11 close, $10M of added debt crosses the rate kink and $50M exceeds the reserve's cash.

**Judgment:**
- **Small and safe today; capacity is the constraint, not cost.** Aave v3 Arbitrum USDC is a cheap funding leg at a few million dollars. Above about $11M, the borrow cap binds before the price does.
- **A leveraged NAVCoin reserve on this venue should hold:**
  - a health-factor floor that survives a 40-50% ETH drop, which this leg did;
  - a plan for 15% funding when utilization pins near 100%, as at the Nov 16 and Nov 20 closes.

## What would change the call

- A cap raise or new USDC supply on Aave v3 Arbitrum, which moves the size curve.
- A rate-strategy change: the optimal ratio, slope1 or slope2 can be reset by governance.
- Collateral other than WETH, or debt other than USDC, which changes the liquidation price.
- A larger leg, which would itself move utilization; the size curve shows by how much.

## How to reproduce

```
python build_a666_aave_leg.py           # replays every on-chain value from a666_aave_reads_2026-12-11.json (fetches only Treasury's CSV)
python build_a666_aave_leg.py --fetch   # re-reads all values from the public Arbitrum archive node and rewrites the archive
```

- **Requirements:** Python 3.9+, standard library only, no API keys. Selectors are computed in the script from their signatures.
- **Outputs:** the run prints every table here and 6 checks. `run_output_2026-12-11.txt` is the replay run behind this note.
- **Reproducibility:**
  - Two replays produce byte-identical files.
  - The replay tables are byte-identical to the fetch run's.
  - `clean_clone_rerun.txt` records a fresh LF clone of 65ee31a reproducing the run output and both tables, with all 6 checks passing.
- **The archive:** it holds every read (label, block, contract, calldata, raw hex), each close's block and the block times used to check it.

This note was built with AI assistance (Claude) and checked by hand. Not investment advice.
