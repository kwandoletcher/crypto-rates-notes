# Treasury NAVCoin instant-redemption sleeve vs OUSG, USTB, USYC and BUIDL (Dec 11, 2026, 4:00 PM ET)

## Decision

**Question:** does the Post Fiat white paper's 10-25 bp primary spread band for treasury wrappers cover the yearly carry of an instant-redemption cash sleeve the size of what tokenized T-bill funds post on-chain?

**Answer at the Dec 11 close (Ethereum block 26609525):**
- **Idle USDC sleeve, OUSG-sized: no.** OUSG had $8.50M of USDC ready for instant redemption against $129.1M of Ethereum supply (other chains not read): 6.59%. Holding 6.59% of a bill reserve in idle USDC gives up 29.2 bp a year against the 4.432% 3-month bill. That is the floor: a higher rho_min only adds to it, so it fails 25 bp at any rho_min.
- **Same sleeve lent in Aave v3 USDC and counted as cash: yes, with a tight floor.** It gives up 6.9 bp (bill 4.432% minus Aave's 3.389%), inside both 10 and 25 bp, but only if rho_min sits close to the bills' liquidity factor h: with bills at h = 0.99, rho_min at most 0.99186 for 25 bp and 0.99032 for 10 bp.
- **USTB-sized sleeve (1.29%): yes,** 5.7 bp idle and 1.3 bp lent. USTB's posted cash is a one-day reading, though: $1.92 to $966.25 on Dec 8-10, $7,100,011.74 on Dec 11.
- **BUIDL: no instant facility at the close.** The Circle settlement contract behind its USDC exit was paused with nothing available at all five closes Dec 7-11. That is not a pass.
- **USYC: not comparable.** Its Teller can pull $32.31M from a treasury address, more than its $17.8M Ethereum supply, and we did not read its supply on other chains.

**For an issuer registering a treasury NAVCoin profile:** the band covers an incumbent-sized sleeve only if the sleeve earns a lending rate, counts at or near cash, and rho_min sits just above h. The floor itself drives the cost more than the incumbent match does: with rho_min halfway between h and cash (k = 0.5), the sleeve is 53.3% of the reserve at OUSG's share and gives up 55.6 bp even when lent.

**Disclosure:** we set the 25 bp threshold after our data check had already shown these shares. We did not pre-register it, so the note reports both ends of the paper's band (10 and 25 bp).

## Who uses this

A NAVCoin issuer choosing rho_min, the bills' haircut and the cash sleeve for a treasury profile (the paper names a short-duration reserve as a first customer), and a treasury comparing a NAVCoin's instant exit with OUSG's or USTB's.

## Snapshot

- Close: Dec 11, 2026, 21:00 UTC (4:00 PM ET); block 26609525, mined 20:59:59 UTC.
- 3-month bill: 4.36% coupon-equivalent (12/10/2026 row) = 4.432% annual effective.
- Aave v3 USDC: 3.332% APR = 3.389% APY; $492.1M of USDC cash, 58 times the largest incumbent-sized sleeve ($8.50M).
- Bill yield given up per dollar of sleeve: idle USDC 443.2 bp, Aave-lent 104.3 bp, 3-month bills 0.0 bp.

## Inputs not observable at the close (flagged, not backfilled)

- **USYC's supply on other chains:** we did not read it at this block, so the note gives no USYC share.
- **OUSG, USTB and BUIDL supply on other chains:** we did not read it. The shares are of Ethereum supply, so they are upper bounds. OUSG's idle sleeve fits 25 bp if its all-chain AUM is above $150.7M (17% above its Ethereum AUM).
- **BUIDL's NAV:** assumed $1.00 (stable-NAV share class), not read on-chain. It only sizes BUIDL's AUM; BUIDL's capacity was 0.
- **USYC's fee units:** `redemptionFeeRate` returns 30000000000000000 and the contract doesn't state its scale. `computeRedeemFee` on $1M returned $0.00 at the close, which is what the table uses.
- **The bill:** Treasury quotes near 3:30 PM ET and publishes after the close, so the input is the 12/10 row, the latest published before it. The 12/11 row is also 4.36% (+0 bp).
- **OUSG's NAV:** the price in force was set Dec 10 at 22:28 UTC, 22.5 h before the close.

## Inputs (all read at block 26609525 unless noted)

| Input | Value | Source |
|---|---|---|
| OUSG supply | 1,097,875.72 | `totalSupply()` on [0x1b19…ee92](https://etherscan.io/address/0x1b19c19393e2d034d8ff31ff34c81252fcbbee92) |
| OUSG NAV | $117.572754 | `getAssetPrice(OUSG)` on [0x9cad…4094](https://etherscan.io/address/0x9cad45a8bf0ed41ff33074449b357c7a1fab4094) |
| OUSG instant USDC | $8,500,000.00 | `availableToWithdraw(OUSG, USDC, 0x0)` on the token router [0x99b8…d7bc](https://etherscan.io/address/0x99b8d1d1c17a10cd1a878d1a44c11fd7e4dad7bc); equals the USDC held by its source [0x9f20…b722](https://etherscan.io/address/0x9f205e1ac7698f59edbaa0a28c4a4c4ed605b722) |
| OUSG limits | $50,000,000 global and $25,000,000 per user per 24 h, global fully available; $5,000 minimum | rate limiter [0x98db…003c](https://etherscan.io/address/0x98db502215da1ad9f626d4a0090a8a2f4971003c) and instant manager [0x9335…643a](https://etherscan.io/address/0x93358db73b6cd4b98d89c8f5f230e81a95c2643a) |
| OUSG redemption fee | 0 (active, flat 0, bps 0) | `defaultFee(OUSG)` on [0xe1cb…d20c](https://etherscan.io/address/0xe1cb24077d77d2fe763fcac63e5653d97dc8d20c) |
| USTB supply | 48,801,601.59 | `totalSupply()` on [0x4341…1c4e](https://etherscan.io/address/0x43415eb6ff9db7e26a15b704e7a3edce97d31c4e) |
| USTB NAV | $11.310970 | `latestRoundData()` on [0xe4fa…28a8](https://etherscan.io/address/0xe4fa682f94610ccd170680cc3b045d77d9e528a8), the feed its redemption contract prices with |
| USTB instant USDC | $7,100,011.74 (627,710.244152 USTB); fee 0/10000 | `maxUstbRedemptionAmount()` on RedemptionIdle [0x4c21…54cf](https://etherscan.io/address/0x4c21b7577c8fe8b0b0669165ee7c8f67fa1454cf) |
| USYC supply (Ethereum) | 15,528,672.61 | `totalSupply()` on [0x1364…9f2b](https://etherscan.io/address/0x136471a34f6ef19fe571effc1ca711fdb8e49f2b) |
| USYC NAV | $1.146702 | `latestRoundData()` on [0x74f2…1f53](https://etherscan.io/address/0x74f2199aeb743f68f05943e5715a33eaf2b61f53) |
| USYC instant USDC | $32,306,452.35: treasury balance; allowance to the Teller $34,445,549.27; default limit $100,000,000 a day | Teller [0xee35…30e6](https://etherscan.io/address/0xee35f963bfc71b51ec95147f26c030d674ea30e6), treasury [0x5126…5ec5](https://etherscan.io/address/0x51261c0fead5f7e2e3288b25208faaee70215ec5) |
| BUIDL supply (Ethereum) | 166,301,746.43 | `totalSupply()` on [0x7712…2aec](https://etherscan.io/address/0x7712c34205737192402172409a8f7ccef8aa2aec) |
| BUIDL instant USDC | 0: settlement paused | Circle redemption [0x31d3…0a53](https://etherscan.io/address/0x31d3f59ad4aac0eee2247c65ebe8bf6e9e470a53) (found through OUSG's source `buidlRedeemer()`), settlement [0x57dd…cef0](https://etherscan.io/address/0x57dd4e92712b0fbc8d3f3e3645eebcf2600acef0) |
| Aave v3 USDC | 3.389% APY; $492.1M cash | `getReserveData(USDC)` on [0x8787…4E2](https://etherscan.io/address/0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2) |
| 3-month bill | 4.36% (12/10/2026) | [Treasury daily bill rates CSV](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv) |
| White paper | r_max formula; 10-25 bp band | [postfiatl1v2 `docs/whitepaper.md` at db159c4](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/whitepaper.md), fetched by the script |

Every read (label, block, contract, calldata, raw hex) is in `sleeve_inputs_2026-12-11.json`.

## The paper's terms (postfiatl1v2 at db159c4, retrieved 2026-12-13)

- [L53-61](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/whitepaper.md#L53-L61): each profile registers a floor ρ_min strictly between the non-cash haircut h and 1, and execution caps instant cash redemptions at r_max = (V_liq − ρ_min·V_NAV) / (1 − ρ_min).
- [L86](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/whitepaper.md#L86): instant redemptions draw first from an on-chain cash sleeve, up to r_max.
- [L308](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/whitepaper.md#L308): treasury wrappers "require narrower primary spreads (10–25 bps)" paired with recurring AUM fees.

## Method

1. **Pin.** The last Ethereum block at or before 4:00 PM ET (21:00 UTC), checked against the next block.
2. **Posted share s** = USDC a holder could take out instantly at that block ÷ (Ethereum supply × NAV).
   - OUSG: the smallest of the router's USDC, the global limit left and the per-user limit.
   - USTB: the smaller of `maxUstbRedemptionAmount` × feed price and the USDC the contract holds.
   - USYC: the smallest of the treasury's USDC, its allowance to the Teller and the daily limit left.
   - BUIDL: the Circle settlement's available liquidity, 0 while paused.
3. **Sleeve.** The reserve is bills counted at h_core plus a sleeve counted at h_sleeve (1.0 for USDC). Paying r from the sleeve takes h_sleeve·r out of V_liq, so the paper's gate caps r at (V_liq − ρ_min·V_NAV) / (h_sleeve − ρ_min). With h_sleeve = 1 this is the paper's formula. Setting r_max = s gives the sleeve share c = δ + s(1 − δ), where δ = (ρ_min − h_core) / (h_sleeve − h_core). The smallest possible sleeve is c = s, with ρ_min just above h_core.
4. **Drag** = c × (bill yield − sleeve yield), always against the 3-month bill. The card's three scenarios, as we read them: (a) sleeve in 3-month bills at h_sleeve 0.999 or 0.9995, with zero drag, so its result is the sleeve size; (b) idle USDC at 1.0; (c) Aave v3 USDC at 1.0, 0.9995 or 0.999.
5. **Test:** drag at or under 10 bp and at or under 25 bp. We read the band as a yearly budget: one round trip of primary volume per unit of AUM per year. The budget scales with turnover, and AUM fees are not counted.
6. **Grid:** h_core 0.98, 0.99 and 0.995; ρ_min = h_core + k(1 − h_core) with k = 0.02, 0.05, 0.1, 0.2 and 0.5. These are assumptions. No treasury NAVCoin profile is published.

## Results

**Posted instant-exit share at the close**

| Fund | AUM (Ethereum) | Instant exit posted | Share |
|---|---|---|---|
| OUSG | $129.1M | $8.50M | 6.59% |
| USTB | $552.0M | $7.10M | 1.29% |
| USYC | $17.8M | $32.31M | not comparable (multichain) |
| BUIDL | $166.3M | $0.00M | 0 (no instant facility at the close: paused, 0) |

**Carry of the smallest sleeve (c = s)**, pass or FAIL at each band end. We set the 25 bp threshold after the data check.

| Fund | Share s | Idle USDC drag | 10 bp | 25 bp | Aave-lent drag | 10 bp | 25 bp |
|---|---|---|---|---|---|---|---|
| OUSG | 6.59% | 29.2 bp | FAIL | FAIL | 6.9 bp | pass | pass |
| USTB | 1.29% | 5.7 bp | pass | pass | 1.3 bp | pass | pass |

**Highest ρ_min that keeps the drag within each band end** (sleeve counted at 1.0)

| Fund | h_core | Idle, 10 bp | Idle, 25 bp | Aave-lent, 10 bp | Aave-lent, 25 bp |
|---|---|---|---|---|---|
| OUSG | 0.98 | none | none | 0.98064 | 0.98372 |
| OUSG | 0.99 | none | none | 0.99032 | 0.99186 |
| OUSG | 0.995 | none | none | 0.99516 | 0.99593 |
| USTB | 0.98 | 0.98020 | 0.98088 | 0.98168 | 0.98459 |
| USTB | 0.99 | 0.99010 | 0.99044 | 0.99084 | 0.99230 |
| USTB | 0.995 | 0.99505 | 0.99522 | 0.99542 | 0.99615 |

**Grid excerpt, h_core = 0.99** (drag, then sleeve share; pass or FAIL at 25 bp). The full 180-row grid, with 10 bp marks, is in `sleeve_grid_2026-12-11.csv`, and every h_core is in the run output.

| k | ρ_min | OUSG idle | OUSG Aave h=1 | OUSG Aave h=0.999 | OUSG bills h=0.999: sleeve | USTB idle | USTB Aave h=1 |
|---|---|---|---|---|---|---|---|
| 0.02 | 0.9902 | 37.5 bp (8.5%) FAIL | 8.8 bp (8.5%) pass | 9.0 bp (8.7%) pass | 8.66% | 14.4 bp (3.3%) pass | 3.4 bp (3.3%) pass |
| 0.05 | 0.9905 | 49.9 bp (11.3%) FAIL | 11.7 bp (11.3%) pass | 12.3 bp (11.8%) pass | 11.77% | 27.6 bp (6.2%) FAIL | 6.5 bp (6.2%) pass |
| 0.1 | 0.991 | 70.6 bp (15.9%) FAIL | 16.6 bp (15.9%) pass | 17.7 bp (17.0%) pass | 16.96% | 49.5 bp (11.2%) FAIL | 11.6 bp (11.2%) pass |
| 0.2 | 0.992 | 112.0 bp (25.3%) FAIL | 26.4 bp (25.3%) FAIL | 28.5 bp (27.3%) FAIL | 27.34% | 93.2 bp (21.0%) FAIL | 21.9 bp (21.0%) pass |
| 0.5 | 0.995 | 236.2 bp (53.3%) FAIL | 55.6 bp (53.3%) FAIL | 61.0 bp (58.5%) FAIL | 58.48% | 224.4 bp (50.6%) FAIL | 52.8 bp (50.6%) FAIL |

Counting OUSG's lent sleeve at 0.999 instead of 1.0 flips no cell. The flip comes from where ρ_min sits: between k = 0.1 (16.6 bp, or 17.7 bp at 0.999) and k = 0.2 (26.4 bp, or 28.5 bp).

**The same reads at the five weekday closes ending Dec 11** (context reads in `sleeve_context_reads_2026-12-11.json`)

| Close | OUSG posted | OUSG share | USTB posted | USTB share | BUIDL facility | USYC treasury USDC |
|---|---|---|---|---|---|---|
| 2026-12-07 | $3.59M | 2.94% | $5,259,160.29 | 0.90% | paused | $31.26M |
| 2026-12-08 | $8.50M | 6.96% | $966.25 | 0.00% | paused | $31.28M |
| 2026-12-09 | $8.50M | 6.93% | $2.91 | 0.00% | paused | $32.30M |
| 2026-12-10 | $8.50M | 6.95% | $1.92 | 0.00% | paused | $32.35M |
| 2026-12-11 | $8.50M | 6.59% | $7,100,011.74 | 1.29% | paused | $32.31M |

## Measured results and judgment

**Measured:**
- OUSG keeps a near-constant $8.50M of USDC for instant exits: four of five closes, 6.59-6.96% of Ethereum supply.
- USTB's redemption contract swings from under $3 to $7.10M.
- BUIDL's Circle exit was paused all week.
- Matching OUSG with idle USDC costs at least 29.2 bp a year at this bill rate. Lending the sleeve in Aave cuts that to at least 6.9 bp.

**Judgment:**
- **The 10-25 bp band works for a treasury NAVCoin only with a productive sleeve and a floor set just above the bills' haircut.** An idle sleeve that matches OUSG costs more than the whole band. Post Fiat's deferred reserve-redemption spec allows a productive reserve (`docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md`, section 3.4), which is the route that passes.
- **Register h close to cash and ρ_min just above it.** The gap between them forces a cash buffer even with no instant redemptions: δ of the reserve. At k = 0.5 that buffer alone is half the reserve.
- **Measure a NAVCoin's sleeve against posted cash,** which a verifier can read at the block. OUSG's $25,000,000 per-user limit is real, and OUSG had $8.50M posted.

## What would change the call

- OUSG posting more or less USDC. It posted $3.59M on Dec 7. At that day's 2.94% share, an idle sleeve would fit inside 25 bp.
- The gap between the bill and Aave's USDC rate. Lent drag = s × (bill − Aave), so a falling Aave rate widens it.
- A Post Fiat profile publishing h, ρ_min or a haircut for lent USDC below 1.0. The grid covers 0.999 and 0.9995.
- The bill rate. Idle drag scales with it one for one.
- USYC's all-chain supply, which would give a comparable share, and BUIDL's Circle facility unpausing.

## Correction to our Dec 8 note

`2026-12-08-tbill-funds-vs-lending` said USYC's Teller "held $0 at the close" and failed USYC on exit size. The Teller pays out of a treasury address by allowance, and that address held $31.28M of USDC at the Dec 8 close (this folder's context reads). The Dec 8 note understated USYC's executable exit. That folder is unchanged; this note is the correction.

## How to reproduce

```
python build_navcoin_sleeve_carry.py                    # Dec 11, 2026 close (this snapshot)
python build_navcoin_sleeve_carry.py --date 2026-12-10  # any other regular US trading day
```

Python 3.9+, standard library only, no API keys. It writes `sleeve_inputs_<date>.json`, `sleeve_context_reads_<date>.json`, `sleeve_funds_<date>.csv` and `sleeve_grid_<date>.csv`, and prints every table here plus 25 checks. `run_output_2026-12-11.txt` is the run behind this note, and `run_output_2026-12-10.txt` is the same script on the prior close. Two runs produce byte-identical files, and `clean_clone_rerun.txt` records a fresh clone reproducing every committed output with all 25 checks passing. Function selectors are computed in the script from their signatures, with its own keccak-256.

Built with AI assistance and checked by hand. Not investment advice.
