# Tokenized T-bill funds vs on-chain dollar lending, net of fees (Dec 8, 2026, 4:00 PM ET)

## Decision
**Treasury (assumption):** $5M of idle USDC.
- **Constraint 1, liquidity:** the full $5M comes back as USDC within an hour on any day, weekends included. The exit must be sized at $5M or more, either as cash visible on-chain at the close or as a limit the issuer states.
- **Constraint 2, access:** the treasury is a US entity that qualifies as an accredited investor and a qualified purchaser, and can pass an issuer's KYC.

**Recommendation: OUSG.** Its 7-day net yield is 3.768%, against 3.396% for the best lending leg (Aave v3 USDC, 7-day average): +37.2 bp, or +53.6 bp against Aave's 3.232% spot rate. OUSG is the only fund that states an exit sized for $5M: instant USDC, 24/7, 0% fee, $25M per investor and $50M for all investors per 24 hours. Ondo's fee waiver ends Jan 1, 2027. After that the net yield is about 3.618%, still +22.2 bp over Aave on the 7-day basis.

The script computes this choice for every access level, using the yields and the constraint-1 test below.

| Access the treasury has | Best leg passing constraint 1 | 7-day yield | Spot | Over best lending, 7-day | Over best lending, spot | After fee waivers end |
|---|---|---|---|---|---|---|
| No allowlisting (e.g. a multisig) | Aave v3 USDC | 3.396% | 3.232% | +0.0 bp | +0.0 bp | 3.396% |
| Non-US institution | Aave v3 USDC | 3.396% | 3.232% | +0.0 bp | +0.0 bp | 3.396% |
| **US accredited investor + qualified purchaser (constraint 2)** | **OUSG** | **3.768%** | **3.768%** | **+37.2 bp** | **+53.6 bp** | **3.618%** |

Constraint 1 by leg:

| Leg | Constraint 1 | Why |
|---|---|---|
| Aave v3 USDC | Pass | $583.4M of USDC in the market at the close, 117 times the position. A $5M deposit moves utilization from 81.35% to 81.22%. |
| OUSG | Pass | The issuer states $25M per investor and $50M for all investors per 24 hours. |
| USTB | Fail | It pays USDC "including non-business days, subject to available liquidity", with no stated size. Its redemption contract held $966 at the close. |
| USYC | Fail | Its Teller pays 24/7 but states no size. It held $0 at the close, and the issuer shows capacity only on a live page. |
| BUIDL, BUIDL-I | Fail | The fund redeems in USD on business days only. Instant exits run through third parties that are "not guaranteed". |

Value of access: on the 7-day basis, OUSG over Aave USDC is 37.2 bp now and 22.2 bp after the waiver ends. On $5M that is $18,600 and $11,100 a year, before onboarding costs.

**Who uses this:** a crypto network treasury or contributor holding idle stablecoins, deciding where to park them and whether onboarding with a fund issuer pays. The script reruns the whole comparison for another trading day from public data, with no API keys.

## Snapshot
4:00 PM ET (21:00 UTC), Tuesday, December 8, 2026. Ethereum block **26588012** is the last block at or before the close: mined at 20:59:59 UTC, with the next block at 21:00:11. The script reads every close value at that block, and the values a week earlier at the matching close blocks.

Inputs not observable exactly at the close (flagged, not backfilled):
- **OUSG:** Ondo sets its NAV between 4 and 6 PM ET, so at 4:00 PM the price in force was Dec 7's (set 22:08 UTC, 22.9 h old).
- **BUIDL and BUIDL-I:** each new daily accrual first appears in the evening, and RedStone re-pushes the same value during the day (the "Last pushed" column in the script output). The close carries Dec 7's accrual, pushed 23:31 UTC, 21.5 h old.
- **USYC and USTB:** the Dec 8 prices, published 13:38 UTC (7.4 h old) and 14:23 UTC (6.6 h old).
- **3-month bill:** Treasury quotes it near 20:30 UTC (3:30 PM ET) and publishes after the close. The Dec 7 rate, published before the close, was also 4.37%, so either rate gives the same result.
- **SOFR:** the Dec 7 rate (3.91%), published by the NY Fed at about 13:00 UTC on Dec 8.

## Inputs (observed)
| Input | Source | Value at close | Unit | Time (UTC) | Fee treatment |
|---|---|---|---|---|---|
| 3-month bill | https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv | 4.37% | 13-week coupon-equivalent | Dec 8, quote ~20:30 | n/a |
| SOFR | https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2026-11-28&endDate=2026-12-08 | 3.91% | overnight, ACT/360 | Dec 8 ~13:00 (Dec 7 rate) | n/a |
| BUIDL | RedStone feed, `latestRoundData`: https://etherscan.io/address/0x9c303927dC4939692CC60641D6ceABa9185d687a | 9608e-8 | daily accrual | Dec 7 23:31 | Net. $1 NAV, so the 50 bp fee comes out of the dividend (inference) |
| BUIDL-I | RedStone feed, `latestRoundData`: https://etherscan.io/address/0xd6156F8177aA1a6E0c5278CE437A9BDB32F203ef | 10512e-8 | daily accrual | Dec 7 23:31 | Net; fee not published |
| USYC | oracle, `latestRoundData`: https://etherscan.io/address/0x74f2199AEb743f68f05943e5715A33EaF2b61f53 | 1.146281233 | USD per token | Dec 8 13:38 | Net of the 10% yield fee (inference from the issuer's price reports, https://usyc.hashnote.com/api/price-reports) |
| OUSG | oracle, `getAssetPrice(OUSG)`: https://etherscan.io/address/0x9Cad45a8BF0Ed41Ff33074449B357C7a1fAb4094 | 117.538112 | USD per token | Dec 7 22:08 | Net; the issuer says NAV includes accrued fees |
| USTB | oracle, `latestRoundData`: https://etherscan.io/address/0x289B5036cd942e619E1Ee48670F98d214E745AAC | 11.306218 | USD per token | Dec 8 14:23 | Net; the issuer says the fee accrues into NAV per share |
| Aave v3 USDC | Pool, `getReserveData(USDC)`: https://etherscan.io/address/0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 | 3.181% APR | supply rate | 20:59:59, block 26588012 | Net of reserve factor |
| Aave v3 USDT | Pool, `getReserveData(USDT)`: https://etherscan.io/address/0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 | 2.766% APR | supply rate | 20:59:59, block 26588012 | Net of reserve factor |
| Compound v3 USDC | Comet, `getSupplyRate(getUtilization())`: https://etherscan.io/address/0xc3d688B66703497DAA19211EEdff47f25384cdc3 | 2.240% APR | supply rate | 20:59:59, block 26588012 | Net of reserve factor |
| Compound v3 USDT | Comet, `getSupplyRate(getUtilization())`: https://etherscan.io/address/0x3Afdc9BCA9213A35503b077a6072F3D0d5AB0840 | 2.487% APR | supply rate | 20:59:59, block 26588012 | Net of reserve factor |

The Etherscan links identify each contract; the script reads them at the close block through the free public nodes https://gateway.tenderly.co/public/mainnet and https://eth-mainnet.public.blastapi.io. `tbill_lending_inputs_2026-12-08.json` keeps every contract read (block, contract, calldata, raw return) and every URL fetched. The week-earlier values and all seven BUIDL accruals are in the script output.

**Issuer terms, retrieved Dec 9, 2026 (UTC).** Each quote below was checked on the page.

| Fund | Who can buy | Exit | Quote | Source |
|---|---|---|---|---|
| BUIDL | Qualified purchasers; $5M minimum | USD on business days, same day if asked 8:00 AM to 3:00 PM ET; instant only via third parties | "Availability of 3rd party liquidity is not guaranteed." | https://securitize.io/blackrock/buidl |
| BUIDL-I | Not published | Not published | n/a | same |
| USYC | Institutions outside the US; $100K minimum | Teller to USDC 24/7 at the latest price; no size stated | "Redemption is available via USYC Teller with USDC 24/7/365" | https://usyc.docs.hashnote.com/llms-full.txt |
| OUSG | Accredited investors who are also qualified purchasers; $5K minimum for instant | Instant USDC 24/7, 0% fee; $25M per investor, $50M for all investors per 24 h; also limited by Circle USDC | "Instantly mint and redeem OUSG, 24/7/365, even on weekends and bank holidays." and "Instant Redemption, 0% Fee" (https://ondo.finance/ousg); "There is also an Individual Limit of $25M within 24 hours." | https://docs.ondo.finance/qualified-access-products/ousg/instant-limits |
| USTB | Accredited investors and qualified purchasers, allowlisted; $100K minimum | USDC immediately; no size stated | "including non-business days, subject to available liquidity" | https://docs.superstate.com/investors/tokenized-funds/available-funds/invesco-ustb.md |

USTB is now managed by Invesco Advisers, with Superstate as transfer agent. Lending legs need no allowlisting and have no minimum.

## Method
1. **One basis: annual effective, ACT/365.**
   - Bill: (1 + y x 91/365)^(365/91) - 1 = 4.442%.
   - SOFR: (1 + r/360)^365 - 1 = 4.044%.
   - Aave: (1 + APR/secs)^secs - 1. Compound: (1 + rate per second)^secs - 1.
2. **Funds, 7-day.**
   - USYC, OUSG, USTB: (P_close / P_week earlier)^(365/7) - 1, where each P is the latest price published before that day's close.
   - BUIDL classes: the seven daily accruals in force at the seven daily closes, compounded, then ^(365/7) - 1.
3. **Lending:** the spot rate at the close block. Its 7-day basis is the average APY at the seven daily closes, comparable to the funds' 7-day yields. The decision ranks legs on the 7-day basis.
4. **Fees:** every fund value is already net of fund fees, so nothing is subtracted again. The memo shows the fees and uses them only to estimate the yield before fees.
5. **Spread:** net yield minus the bill. Each spread splits as -(bill minus SOFR) - fee + residual, which is an identity.
6. **Assumptions:** a $5M position; SOFR flat for a year.

## Yields and spreads (computed)
| Leg | Net yield | 7-day basis | Spread to bill | Bill minus SOFR | Fund fee | Residual |
|---|---|---|---|---|---|---|
| BUIDL-I | 3.934% | 3.934% | -50.8 bp | -39.8 bp | -17.0 bp (est.) | +6.1 bp |
| OUSG | 3.768% | 3.768% | -67.4 bp | -39.8 bp | 0.0 bp | -27.5 bp |
| USTB | 3.753% | 3.753% | -69.0 bp | -39.8 bp | -15.0 bp | -14.1 bp |
| USYC | 3.712% | 3.712% | -73.0 bp | -39.8 bp | -41.2 bp (est.) | +8.1 bp |
| BUIDL | 3.592% | 3.592% | -85.0 bp | -39.8 bp | -50.0 bp | +4.8 bp |
| Aave v3 USDC | 3.232% | 3.396% | -121.0 bp | -39.8 bp | n/a | -81.2 bp |
| Aave v3 USDT | 2.805% | 2.862% | -163.7 bp | -39.8 bp | n/a | -123.9 bp |
| Compound v3 USDT | 2.518% | 2.741% | -192.4 bp | -39.8 bp | n/a | -152.5 bp |
| Compound v3 USDC | 2.266% | 2.471% | -217.7 bp | -39.8 bp | n/a | -177.8 bp |

**Fees (issuer):**
- BUIDL: 50 bp on Ethereum.
- BUIDL-I: not published. The estimate assumes both classes hold the same portfolio, so BUIDL's 50 bp minus the measured 33.0 bp accrual gap.
- USYC: 10% of yield, plus 4 bp to subscribe and 3 bp to redeem. The issuer's price report for the round in force shows fee / interest = 13.3%, which would make the fee 57.2 bp and the residual +24.1 bp; I use the stated 10%.
- OUSG: 0.15% waived until Jan 1, 2027; expenses capped at 0.15%; fees of the funds it holds sit inside its NAV.
- USTB: 0.15%, with 0.10% rebated above $25M.

**Measured:** before fees, BUIDL, BUIDL-I and USYC yield 4.09% to 4.12%, against SOFR at 4.04%. Their spread to the 3-month bill is the 39.8 bp bill-minus-SOFR gap plus the fee, with +5 to +8 bp left over (BUIDL-I matches by construction). The OUSG (-27.5 bp) and USTB (-14.1 bp) residuals are not explained by those two terms.

## What the spreads pay for
The script splits each residual across the card's three factors with stated rules. The split is judgment; the inputs to it are measured.

| Leg | Residual | Smart-contract risk | Redemption liquidity | Investor access | Other (market- or fund-specific) |
|---|---|---|---|---|---|
| BUIDL | +4.8 bp | 0 | 0 | 0 | +4.8 bp |
| BUIDL-I | +6.1 bp | 0 | 0 | 0 | +6.1 bp |
| USYC | +8.1 bp | 0 | 0 | 0 | +8.1 bp |
| OUSG | -27.5 bp | 0 | 0 | 0 | -27.5 bp |
| USTB | -14.1 bp | 0 | 0 | 0 | -14.1 bp |
| Aave v3 USDC | -81.2 bp | 0 | 0 | -81.2 bp | 0 |
| Compound v3 USDC | -177.8 bp | 0 | 0 | -81.2 bp | -96.6 bp |
| Aave v3 USDT | -123.9 bp | 0 | 0 | -81.2 bp | -42.7 bp |
| Compound v3 USDT | -152.5 bp | 0 | 0 | -81.2 bp | -71.3 bp |

**Smart-contract risk: 0 bp for every leg.**
- *Measured:* the lending legs carry the most contract risk (pool, oracles, liquidations, bad debt), yet the best of them earns 19.6 to 53.8 bp less than the funds on the 7-day basis.
- *Judgment:* so plain suppliers are not paid for that risk on this day.
- *Measured, context:* Aave does price its first-loss layer. Umbrella stakers put up aUSDC that can be slashed to cover USDC bad debt, and earned a 2.04% reward on top of the base rate. That figure is DefiLlama's daily point, not pinned to the close, and I did not check Umbrella's exit terms. Plain suppliers sit behind that layer.

**Redemption liquidity: 0 bp.**
- *Measured, cash in each exit route at the close:*

  | Exit route | Cash at the close |
  |---|---|
  | Aave USDC | $583.4M |
  | Aave USDT | $595.0M |
  | Compound USDC | $134.6M |
  | Compound USDT | $48.4M |
  | USYC Teller | $0 |
  | USTB redemption contract | $966 |

- *What the cash shows:* you can't read fund exit capacity from those contract balances, because the issuers fund redemptions when called.
- *Judgment:* the BUIDL classes have no guaranteed 24/7 exit. Their residuals (+4.8 and +6.1 bp) sit below USYC's (+8.1 bp), which has one, and above OUSG's and USTB's, whose negative residuals the fee terms don't explain. No consistent premium shows for the weaker exit.

**Investor access: 0 bp for the funds, -81.2 bp for every lending leg.**
- *Rule (judgment):* the funds are gated much like bills themselves. Every lending leg gets the residual of the best lending leg (Aave USDC). That is the part all permissionless dollars share: on-chain lenders who cannot be allowlisted take 81 bp under SOFR, and cannot arbitrage the gap. The rest of each lending residual is market-specific borrowing demand: Compound USDC sits 96.6 bp below Aave USDC with the same access.
- *Measured:* the best eligible fund over the best lending leg is 37.2 bp on the 7-day basis (OUSG over Aave USDC).
- *How the access figures connect:* the funds carry 0 bp of access in the split, and every lending leg carries -81.2 bp. OUSG's residual minus Aave USDC's, -27.5 - (-81.2) = 53.7 bp, is the 53.6 bp spot gap between them (rounding). The 7-day version of that gap is the 37.2 bp the recommendation uses.
- *Reading the zeros (judgment):* two of the three factors come out at 0 bp, so on this day I find a price for access and none for contract risk or exit speed. The fund residuals land in "Other". OUSG's -27.5 bp and USTB's -14.1 bp stay unexplained. OUSG's NAV also carries the fees of the funds it holds, which could account for part of its gap; I did not measure those fees.

## What would change this
- **OUSG's waiver** ends Jan 1, 2027 (about -15 bp). OUSG would then trail USTB (3.753%) by 13.5 bp, so a USTB exit limit of $5M or more would flip the pick to USTB.
- **OUSG's global limit** is shared: $50M for all investors per 24 hours, also limited by Circle USDC. On a day of heavy redemptions, $5M might not clear instantly.
- **Aave USDC's rate** fell from a 3.396% 7-day average to 3.232% at the close. The fallback pick follows the highest-yielding lending market with enough cash.
- **BUIDL-I:** published eligibility and a guaranteed instant exit would put it first among funds (3.934%).

## Reproduce
`python build_tbill_lending_spreads.py` (Python 3.9+, standard library only, no API keys) takes about 30 seconds. It rebuilds every table and figure in this memo from public Ethereum nodes, Treasury, the NY Fed, Hashnote's price reports and DefiLlama (cross-check only). It writes `tbill_lending_inputs_2026-12-08.json` and `tbill_lending_spreads_2026-12-08.csv`; two runs give byte-identical files. One line, the USYC fee ratio, needs Hashnote's API to still serve that day's round; on Dec 9 the API served the 45 most recent rounds (Oct 2 to Dec 8), so a rerun months later skips that line and its JSON field differs.

It prints 33 checks, all PASS:
- The close block is the last one before the close.
- Each Aave and Compound read decodes to the right market.
- Each fund value was published before the close, within 4 days, and each 7-day pair is 7 days apart within 6 h.
- Each BUIDL accrual was pushed before its own close.
- SOFR is at most 4 days old.
- Each lending rate sits within DefiLlama's daily points around the close (+/- 10 bp), with no reward-token yield.
- Every spread recomputes from the table.

`--date YYYY-MM-DD` runs another regular trading day; a Dec 7 run also passes 33 of 33. Early-close days are not handled.

**Price-feed addresses:** from DefiLlama's yield-server adapters (`blackrock-buidl`, `circle-usyc`, `invesco-ustb`, `ondo-yield-assets`) and the issuer docs, each confirmed here by decoding.

Built with AI assistance (data gathering and scripting), checked by hand. A framework for a stated hypothetical treasury, not investment advice.
