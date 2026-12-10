# Which published dollar yields can a network treasury mark from? 14 instruments at the Dec 9, 2026 close

## One-page policy: the call at $100,000

**Mark at the published figure (haircut 5 bp or less):** BUIDL, Aave v3 USDC, Aave v3 USDT, Compound v3 USDC and Compound v3 USDT.
**Mark with a haircut:** USYC, 18 bp; OUSG, 16 bp; USTB, 23 bp.
**Reject the published figure:** all six Pendle PTs.

- **Pendle.** PT-sUSDe Feb-2027 fills a $100,000 trade, but buying costs 34.1 bp of yield to maturity and selling costs 32.5 bp. That is above the 25 bp reject line, so the treasury marks it from the chain figure less that cost: 4.077%. The other five markets cannot fill $100,000 at the close block, so there is no mark at that size. At $10,000, PT-sUSDe takes a 20 bp haircut.
- **Funds.** USYC, OUSG and USTB publish above their 7-day chain yields, by 14.9, 15.7 and 22.1 bp. Each takes that gap as its haircut, and USYC adds its 3 bp redemption fee. USTB's 23 bp sits 2 bp under the reject line. m is 0.0 for all three: DefiLlama's print matches its own method rerun from chain reads. The gap sits between DefiLlama's 30-day figure, printed 22 h before the close, and the 7-day chain yield at the close. BUIDL publishes 1.2 bp below its chain yield and marks at 0 bp.
- **Aave v3.** Both reserves publish below the chain, by 18.4 bp (USDC) and 20.6 bp (USDT): the rates rose after DefiLlama's print. A mark below the chain is conservative, so the haircut is only the rate drop from a $100,000 deposit, which prints as 0.0 bp and rounds up to 1 bp.

**Out of sample.** We set the thresholds after seeing the December 8 close; December 9 is the first close they met unseen. Against December 8, USYC, OUSG and USTB moved from mark to haircut, and both Aave reserves moved from haircut to mark. The six Pendle rejects, BUIDL and both Compound marks held. A feed that marks one day can need a haircut the next, so the treasury reruns the check at each close.

**The rules were fixed before the December 9 close.** Every threshold is in `marking_params.json`, committed alone as [caa71e6](https://github.com/kwandoletcher/crypto-rates-notes/commit/caa71e6b21ee380626a8e6ff67eb26145df7ccf8) at 05:06 UTC on December 9. The script's first check fails unless the file matches that commit byte for byte, after normalizing line endings to LF. Only `marking_params.json` was pre-registered; the script and this memo were finished after the close.

**Who uses this:** a network treasury, or a contributor booking a treasury's dollar positions, that marks PTs, tokenized bill funds and lending deposits each day from public feeds. It answers which feed it can book from, at what size, and with what haircut. Example: the December 8 Pendle curve note quoted the four PT-USDe pools from Pendle's API as indicative only. Under this policy those figures cannot be marked at $10,000, $100,000 or $1,000,000.

**Constraints stated:** the trade size is $100,000, with $10,000 and $1,000,000 shown alongside. The 5 bp and 25 bp thresholds are judgment; 25 bp sits inside the OUSG-over-Aave margin in the December 8 T-bill note (22.2 to 37.2 bp).

## Snapshot

4:00 PM ET (21:00 UTC), Wednesday, December 9, 2026. Ethereum block 26595172 is the last block at or before the close: mined 20:59:59 UTC, with the next block at 21:00:11. The script reads every chain figure and every liquidity quote at that block. The 7-day fund yields also use the close block 7 days earlier (BUIDL: the 7 daily close blocks).

## Not observable at the close (flagged, not backfilled)

- **DefiLlama's print for the day** lands about 23:00 UTC, after the close. The rule takes the last print stamped at or before the close, which is the prior day's (21.7 to 22.0 h old). DefiLlama keeps one point per UTC day and overwrites the current day's point until the day ends. A check confirms each pool's December 9 point was already stamped after the close (23:00 to 23:14 UTC) when the script ran, so the choice of print is final.
- **Fund prices in force at the close** were published before it: USYC 7.2 h, USTB 6.8 h and OUSG 23.6 h earlier. OUSG's oracle emits no event, so the script finds the block where its price was set by bisection.
- **Pendle's hourly record** is stamped 21:00 UTC, at the close, and matches the chain at the close block for PT-sUSDe and PT-sUSDS.

## The policy (`marking_params.json`, pre-registered)

| Term | Definition |
|---|---|
| Chain figure C | Pendle: exp(lastLnImpliedRate/1e18) - 1. Lending: supply rate at the close block, compounded per second. Funds: 7-day yield from oracle prices (BUIDL: 7 daily accruals, standard share class), annual effective. |
| Published figure P | The last figure stamped at or before the close. Pendle: the API hourly record (DefiLlama shown as a second column). Lending and funds: DefiLlama's daily apyBase. |
| g | P converted to annual effective with the publisher's own convention, minus C. |
| m | P minus the publisher's method replicated from chain reads at P's own timestamp (DefiLlama yield-server adapters at commit 7f54603). For Pendle, the adapter passes the API figure through, so m is P minus exp(ln) - 1 at that block. |
| Liquidity floor and L | Pendle: RouterStatic buy and sell quotes at the close block; a revert fails; L = the worse of the two in bp of yield to maturity. Lending: cash at least the trade size; L = the supply-rate drop from depositing it. Funds: a verbatim issuer quote for redemption within one business day; L = the redemption fee over a 1-year hold. |
| Haircut h | ceil(max(0, g) + L), whole bp. |

Rules, in order: reject if nothing is published; reject if the floor fails; reject if |m| > 25 bp; reject if h > 25 bp; mark if h is 5 bp or less; otherwise haircut by h. **On a reject** the published figure is not used: the treasury marks from C less L if the floor passes, and has no mark if it fails.

## Inputs

| Input | Source | Read |
|---|---|---|
| Pendle markets (6) | PT-sUSDe Feb-2027 [0x643c3a3b](https://etherscan.io/address/0x643c3a3ba7af0151ad7e1ab5873a32aa197fd0a2), PT-sUSDS May-2027 [0x50d24456](https://etherscan.io/address/0x50d24456ed009a1461a159a2b4dcd12adfe6a60b), PT-USDe Feb-2027 [0xf1f53912](https://etherscan.io/address/0xf1f53912c156a8c06927746cb20ba11ecec526ce), May-2027 [0x00b0d464](https://etherscan.io/address/0x00b0d4645233b74fd84f39ea3df52bd0202a1448), Aug-2027 [0x1abe622f](https://etherscan.io/address/0x1abe622fb6876b98f3aa1cf2ed86a32af954b3f9), Nov-2027 [0x3f714e76](https://etherscan.io/address/0x3f714e7623c33cd9bf1f30c6f1326a4ea933d45b) | `_storage`, `expiry`, `readTokens`; SY `exchangeRate` |
| Pendle RouterStatic | [0x263833d4](https://etherscan.io/address/0x263833d47eA3fA4a30f269323aba6a107f9eB14C), from Pendle's `deployments/1-core.json` | `swapExactSyForPtStatic`, `swapExactPtForSyStatic` |
| Aave v3 Pool | [0x87870Bca](https://etherscan.io/address/0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2) and each reserve's rate strategy | `getReserveData`, `getVirtualUnderlyingBalance`, `calculateInterestRates` |
| Compound v3 Comets | USDC [0xc3d688B6](https://etherscan.io/address/0xc3d688B66703497DAA19211EEdff47f25384cdc3), USDT [0x3Afdc9BC](https://etherscan.io/address/0x3Afdc9BCA9213A35503b077a6072F3D0d5AB0840) | `getUtilization`, `getSupplyRate`, `totalSupply`, `totalBorrow`; cash |
| BUIDL | RedStone feed [0x9c303927](https://etherscan.io/address/0x9c303927dC4939692CC60641D6ceABa9185d687a) | `latestRoundData` at 7 daily closes |
| USYC, USTB, OUSG | oracles [0x74f2199A](https://etherscan.io/address/0x74f2199AEb743f68f05943e5715A33EaF2b61f53), [0x289B5036](https://etherscan.io/address/0x289B5036cd942e619E1Ee48670F98d214E745AAC), [0x9Cad45a8](https://etherscan.io/address/0x9Cad45a8BF0Ed41Ff33074449B357C7a1fAb4094) | price at the close and 7 days earlier |
| Pendle API | `https://api-v2.pendle.finance/core/v2/1/markets/<market>/historical-data?time_frame=hour` | record stamped at the close |
| DefiLlama | `https://yields.llama.fi/chart/<pool>` (pool ids in the script) | last point at or before the close |

`marking_close_reads_<date>.jsonl` holds every read at the close block, one per line (label, block, block time, contract, calldata, raw hex or revert message). `marking_inputs_<date>.json` holds the other reads, the published records used, verbatim, and every URL fetched. `RAW_PROOF.md` decodes the reads behind each call.

## Issuer terms (verbatim, retrieved 2026-12-09 UTC; also in `marking_params.json`)

> BUIDL: "Requests for redemptions must be received in good order by the Transfer Agent between 8:00 AM and 3:00 PM ET on the applicable Redemption Date to achieve same-day settlement." (https://securitize.io/blackrock/buidl)

> USYC: "Redemption is available via USYC Teller with USDC 24/7/365"; fee table: Redemption Fee 3 bps. (https://usyc.docs.hashnote.com/llms-full.txt)

> OUSG: "Instant redemptions have a $50M Global Limit ... There is also an Individual Limit of $25M within 24 hours." (https://docs.ondo.finance/qualified-access-products/ousg/instant-limits)

> USTB: "Proceeds are delivered immediately (including non-business days, subject to available liquidity) for payout requests in USDC, or same-day for USD if received before 1pm ET." (https://docs.superstate.com/investors/tokenized-funds/available-funds/invesco-ustb.md)

## Results

**Policy table at $100,000.** Rates are annual effective; g, m, staleness and convention in bp.

| Instrument | Close block | Chain at close | Published (source, stamp UTC) | Published, effective | g | m | Staleness (g - m) | Convention (not in g) | Floor | L | Haircut | Call | Reason | Marked yield (basis) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PT-sUSDe Feb-2027 | 26595172 | 4.418% | 4.418% (Pendle API hour, 12-09 21:00) | 4.418% | +0.0 | +0.0 | +0.0 | +0.0 | pass: buy and sell quotes fill | 34.1 | 35 | **reject** | haircut 35 bp exceeds 25 bp | 4.077% (chain less L) |
| PT-sUSDS May-2027 | 26595172 | 3.383% | 3.383% (Pendle API hour, 12-09 21:00) | 3.383% | +0.0 | +0.0 | +0.0 | +0.0 | fail: no fill: buy quote reverts |  |  | **reject** | liquidity floor fails (no fill: buy quote reverts) | no mark |
| PT-USDe Feb-2027 | 26595172 | 5.292% | 5.250% (Pendle API hour, 12-09 21:00) | 5.250% | -4.2 | -4.2 | +0.0 | +0.0 | fail: no fill: buy and sell quote reverts |  |  | **reject** | liquidity floor fails (no fill: buy and sell quote reverts) | no mark |
| PT-USDe May-2027 | 26595172 | 5.728% | 5.513% (Pendle API hour, 12-09 21:00) | 5.513% | -21.5 | -21.5 | +0.0 | +0.0 | fail: no fill: buy and sell quote reverts |  |  | **reject** | liquidity floor fails (no fill: buy and sell quote reverts) | no mark |
| PT-USDe Aug-2027 | 26595172 | 6.472% | 5.848% (Pendle API hour, 12-09 21:00) | 5.848% | -62.4 | -62.4 | +0.0 | +0.0 | fail: no fill: buy and sell quote reverts |  |  | **reject** | liquidity floor fails (no fill: buy and sell quote reverts) | no mark |
| PT-USDe Nov-2027 | 26595172 | 5.949% | 6.000% (Pendle API hour, 12-09 21:00) | 6.000% | +5.1 | +5.1 | +0.0 | +0.0 | fail: no fill: buy and sell quote reverts |  |  | **reject** | liquidity floor fails (no fill: buy and sell quote reverts) | no mark |
| BUIDL | 26595172 | 3.581% | 3.569% (DefiLlama, 12-08 23:01) | 3.569% | -1.2 | +0.0 | -1.2 | +0.0 | pass: pass on terms (assumption): issuer states redemption within one business day, no size | 0.0 | 0 | **mark** | haircut 0 bp within 5 bp | 3.569% (published) |
| USYC | 26595172 | 3.587% | 3.673% (DefiLlama, 12-08 23:00) | 3.736% | +14.9 | +0.0 | +14.9 | +6.3 | pass: pass on terms (assumption): issuer states redemption within one business day, no size | 3.0 | 18 | **haircut** | g +14.9 bp, L 3.0 bp | 3.556% (published) |
| OUSG | 26595172 | 3.763% | 3.920% (DefiLlama, 12-08 23:01) | 3.920% | +15.7 | +0.0 | +15.7 | +0.0 | pass: issuer limit $25M per 24 h | 0.0 | 16 | **haircut** | g +15.7 bp, L 0.0 bp | 3.760% (published) |
| USTB | 26595172 | 3.779% | 3.928% (DefiLlama, 12-08 23:01) | 4.000% | +22.1 | +0.0 | +22.1 | +7.2 | pass: pass on terms (assumption): issuer states redemption within one business day, no size | 0.0 | 23 | **haircut** | g +22.1 bp, L 0.0 bp | 3.770% (published) |
| Aave v3 USDC | 26595172 | 3.356% | 3.123% (DefiLlama, 12-08 23:01) | 3.173% | -18.4 | +0.0 | -18.4 | +4.9 | pass: $512.1M cash | 0.0 | 1 | **mark** | haircut 1 bp within 5 bp | 3.163% (published) |
| Aave v3 USDT | 26595172 | 3.008% | 2.763% (DefiLlama, 12-08 23:01) | 2.802% | -20.6 | +0.0 | -20.6 | +3.9 | pass: $521.4M cash | 0.0 | 1 | **mark** | haircut 1 bp within 5 bp | 2.792% (published) |
| Compound v3 USDC | 26595172 | 2.254% | 2.240% (DefiLlama, 12-08 23:01) | 2.266% | +1.2 | +0.0 | +1.2 | +2.5 | pass: $137.1M cash | 0.1 | 2 | **mark** | haircut 2 bp within 5 bp | 2.246% (published) |
| Compound v3 USDT | 26595172 | 2.528% | 2.487% (DefiLlama, 12-08 23:01) | 2.518% | -0.9 | +0.0 | -0.9 | +3.1 | pass: $48.0M cash | 0.2 | 1 | **mark** | haircut 1 bp within 5 bp | 2.508% (published) |

**Call by trade size**

| Instrument | $10,000 | $100,000 | $1,000,000 |
|---|---|---|---|
| PT-sUSDe Feb-2027 | haircut (20 bp) | reject | reject |
| PT-sUSDS May-2027 | reject | reject | reject |
| PT-USDe Feb-2027 | reject | reject | reject |
| PT-USDe May-2027 | reject | reject | reject |
| PT-USDe Aug-2027 | reject | reject | reject |
| PT-USDe Nov-2027 | reject | reject | reject |
| BUIDL | mark (0 bp) | mark (0 bp) | mark (0 bp) |
| USYC | haircut (18 bp) | haircut (18 bp) | haircut (18 bp) |
| OUSG | haircut (16 bp) | haircut (16 bp) | haircut (16 bp) |
| USTB | haircut (23 bp) | haircut (23 bp) | haircut (23 bp) |
| Aave v3 USDC | mark (1 bp) | mark (1 bp) | mark (1 bp) |
| Aave v3 USDT | mark (1 bp) | mark (1 bp) | mark (1 bp) |
| Compound v3 USDC | mark (2 bp) | mark (2 bp) | mark (2 bp) |
| Compound v3 USDT | mark (1 bp) | mark (1 bp) | mark (2 bp) |

**Pendle second source (DefiLlama), not used for the call**

- PT-sUSDe Feb-2027: 4.397% stamped 12-08 23:19, g -2.1 bp, m +0.0 bp
- PT-sUSDS May-2027: 3.383% stamped 12-08 23:19, g +0.0 bp, m +0.0 bp
- PT-USDe Feb-2027: 5.253% stamped 12-08 23:19, g -3.8 bp, m -8.3 bp
- PT-USDe May-2027: 5.513% stamped 12-08 23:19, g -21.5 bp, m -21.5 bp
- PT-USDe Aug-2027: no DefiLlama pool
- PT-USDe Nov-2027: 6.000% stamped 12-08 23:19, g +5.1 bp, m +5.1 bp

**Pendle quotes at the close block** (bp of yield to maturity; revert = no fill)

- PT-sUSDe Feb-2027 (SY 2,256,275, PT 906,382): $10,000 buy +19.7 sell +15.3; $100,000 buy +34.1 sell +32.5; $1,000,000 buy revert sell +175.0
- PT-sUSDS May-2027 (SY 389,850, PT 64,355): $10,000 buy +38.4 sell +33.2; $100,000 buy revert sell +174.9; $1,000,000 buy revert sell revert
- PT-USDe Feb-2027 (SY 23,619, PT 10,526): $10,000 buy revert sell +393.6; $100,000 buy revert sell revert; $1,000,000 buy revert sell revert
- PT-USDe May-2027 (SY 10,222, PT 5,151): $10,000 buy revert sell revert; $100,000 buy revert sell revert; $1,000,000 buy revert sell revert
- PT-USDe Aug-2027 (SY 6,175, PT 3,868): $10,000 buy revert sell revert; $100,000 buy revert sell revert; $1,000,000 buy revert sell revert
- PT-USDe Nov-2027 (SY 29,471, PT 15,417): $10,000 buy +439.3 sell +310.3; $100,000 buy revert sell revert; $1,000,000 buy revert sell revert

## Measured and judgment, labelled

- *Measured:* every chain figure, published figure, g, m, staleness, Pendle quote, lending cash and rate drop. The Aave rate strategy reproduces the stored liquidityRate at +$0; Compound's supply rate at the scaled utilization for +$0 equals the close rate exactly.
- *Judgment:* the 5 bp and 25 bp thresholds; the 1-year hold for fund fees; reading a revert as no fill at that size.
- *Window (labelled):* the policy's chain figure for a fund is a 7-day yield. DefiLlama's USYC, USTB and OUSG figures use a 30-day window. For those three, the staleness column holds both the window and the 22 h of age, and the script does not split them. DefiLlama's records also carry an `apyBase7d` field (USTB: 3.68518); the policy uses `apyBase`, the headline figure, as pre-registered.
- *Not claimed:* any cause for the gaps between Pendle's published PT-USDe figures and the chain. They are measured (m) and their cause is unknown.
- *Out of sample:* `run_output_2026-12-08.txt` and `marking_policy_2026-12-08.csv` hold December 8 for comparison. Its raw reads come back with `--date 2026-12-08`.
- *Assumption (labelled):* the BUIDL, USYC and USTB floors "pass on terms". Each issuer states a redemption path within one business day and no size, so the floor rests on issuer text, quoted above. OUSG passes on its stated $25M limit.

## What would change the call

- **Pendle depth.** If PT-sUSDe's $100,000 cost fell to 25 bp or less, it would move from reject to haircut.
- **USTB's margin.** Its 23 bp haircut is 2 bp under the reject line. A wider gap between DefiLlama's print and the 7-day chain yield would reject the feed.
- **The chain falling under a print.** Aave marks because both rates rose after DefiLlama's print. If a reserve's chain rate fell more than 5 bp below the published figure, it would take a haircut.
- **A stated fund limit below the trade size** would fail that fund's floor.
- **A method change at DefiLlama**, showing as |m| over 25 bp, would reject that feed at any size.

## Reproduce

```
python build_treasury_marks.py                    # December 9, 2026 close
python build_treasury_marks.py --date 2026-12-08  # any other regular trading day
```

Python 3.9+, standard library only, no API keys, about a minute on free public nodes. `marking_params.json` must sit beside the script.

Built with AI assistance and checked against the chain. Not investment advice.
