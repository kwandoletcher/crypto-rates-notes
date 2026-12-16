# WS10 issuer haircuts and concentration limits as numbers: if WS10's proposed limits applied to it, the pfUSDC vault alone would count at a 5025 bp haircut on a single pass and at 0 at the fixed point

WS10 is an unsigned proposal and is not claimed to govern the pfUSDC vault. Nothing upstream was changed, and no issue or PR was opened.

**Decision this informs.** Post Fiat's WS10 policy note ([docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md](https://github.com/postfiatorg/postfiatl1v2/blob/2449b304bb087eac56c1e31291bc5eea5d4d7a68/docs/policies/ws10-issuer-freeze-and-reserve-concentration-policy.md) at `2449b304`) proposes issuer haircuts and concentration limits for stablecoin reserves. Before it is signed off, maintainers need to settle which of two readings it means. The readings give very different answers:
- **Reading A, single pass:** if WS10 applied to it, a reserve held in one USDC vault would count at a 5025 bp haircut (225,174,730 of 452,612,524 atoms).
- **Reading B, fixed point:** the same reserve would count at 0.

**Who uses it:**
- Maintainers weighing WS10 sign-off.
- A network treasury sizing a credit haircut on pfUSDC redemption.

## Results (`run_output_2026-12-16.txt`)

| Case | Freeze readback | Implied bps | Counted after haircut | Breaches (share of post-haircut total / limit, bps) | Reading A | Reading B |
|---|---|---:|---:|---|---:|---:|
| pfUSDC vault (live) | clean | 50 | 450,349,461 | issuer 10000/7000, vault 10000/5000, chain 10000/8000 | 225,174,730 (eff 5025) | 0 (30 passes) |
| Circle-blacklisted control (live) | frozen | 10000 | 0 of 62,019,000,000 | not applied | | |
| R1 two issuers, counted 70/30 | clean | 50 / 150 | 9,950,000,000 | none | 9,950,000,000 | 9,950,000,000 |
| R2 issuer breach | clean | 50 / 150 | 9,930,000,000 | Circle 8016/7000 | 8,921,000,000 | 6,566,666,660 |
| R3 vault breach | clean | 50 / 150 | 9,950,000,000 | one vault 5500/5000 | 9,452,500,000 | 7,462,500,000 |
| R4 chain breach | clean | 50 / 150 | 9,950,000,000 | Ethereum 10000/8000 | 7,960,000,000 | 0 |

Amounts are USDC/USDT atoms (6 decimals). Each tier also has its own row: 99.5% (primary, clean), 98.5% (secondary, clean), 50% (an empty answer, an RPC error and no readback), and 0% (frozen). Live reads are at block 26639680 (2026-12-16 01:45:47 UTC), in `reads_ws10.json`. The vault is treated here as a one-leg reserve; WS10's shares are of a NAVCoin's whole counted backing, and other legs would enter the denominator.

## What the numbers show (judgment)

1. **The two readings disagree by the whole reserve for any single-vault, single-issuer or single-chain reserve.**
   - Reading A caps each bucket once at its limit times the post-haircut total.
   - Reading B keeps recomputing the shares against the total that remains, and the excess is counted at 0% (L92). One vault is then always 100% of what remains, so the reserve shrinks to 0 (pfUSDC, R4).
   - WS10 states both premises: concentration is "measured on counted (post-haircut) value" (L76), and limits are shares of "counted NAV backing value" (L60).
   - Reading A is the more natural reading of "measured on counted (post-haircut) value"; reading B is what the text allows if taken literally.
2. **Under reading B, a cut in one bucket can push another over its limit.**
   - In R3, trimming one Circle vault to 50% raises Tether's share above its 30% cap.
   - Tether is then cut from 2,985,000,000 to 2,238,750,000, though it began inside its limit.
3. **In a reserve holding nothing but those two issuers, both issuer caps hold only at exactly 70/30 of counted value (R1).**
   - The two caps are 70% for the primary issuer and 30% for the secondary, and their shares sum to 100%.
   - WS10's own rationale for the 30% row reads like a floor: "keeps a second, independently controlled leg".
4. **The pfUSDC vault holds one issuer on one address on one chain.**
   - It breaches all three limits by construction.
   - Its tier alone, clean primary, would count it at 99.5%.

What would change this: WS10 signed off with one reading named; a second vault, issuer or chain added to the backing set; or a confirmed freeze, which takes any reading to 0.

## What exists in the code, and what this adds

The chain already applies a supplied haircut:
- `crates/execution/src/vault_bridge_policy.rs` lines 26-40, `compute_counted_value(amount_atoms, haircut_bps)`, computes floor(amount × (10000 − bps) / 10000) and errors above 10000.
- `crates/execution/src/nav_vault_asset_execution.rs` lines 4045-4052 reject a vault-bridge receipt whose counted value differs.

No code picks `haircut_bps` from a freeze readback or checks WS10's limits; a `git grep` at `2449b304` finds neither. This calculator ports that formula with its two errors, and the unit tests pin both.

WS10 never names `haircut_bps`. It says haircuts "are applied inside the valuation policy so that the resulting `valuation_policy_hash` binds the haircut set into the proven epoch" (L83-85). Mapping its tiers to the receipt field is our reading; the tool prints the bps WS10's proposal would imply, not what any receipt carries.

## WS10 terms used (quoted from the file at 2449b304, read 2026-12-16)

- L89 "100 % less the standing issuer haircut (proposed 0.5 % for the primary issuer, 1.5 % for the secondary)".
- L90 "Freeze readback unavailable or stale beyond `max_snapshot_age_blocks` | 50 %".
- L91 "Issuer freeze confirmed for the vault address | **0 %**".
- L92 "Concentration limit breached | excess above the limit counted at 0 %".
- L65-68: single issuer ≤ 70%, second issuer ≤ 30%, any single vault address ≤ 50%, any single chain ≤ 80%.
- L78-79: aggregation "by *issuer*, then by *vault address*, then by *chain*".

## Method

- **Freeze readback:** USDC `isBlacklisted(vault)` (`0xfe575a87`) by keyless `eth_call`.
  - Clean only for one 32-byte word holding 0.
  - Frozen for one word holding 1.
  - Unavailable for anything else: an empty answer, an RPC error, or no read.
- **Amounts:** from USDC `balanceOf` at the same block.
- **Implied bps:** 50 for a clean primary issuer, 150 for a clean secondary, 5000 unavailable, 10000 frozen. The counted value uses the chain's formula.
- **Concentration:** shares are measured on post-haircut value in WS10's order (issuer, then vault, then chain). Any excess is removed pro rata within the bucket, with leftover atoms taken in leg order.
  - Reading A does this once against the starting post-haircut total.
  - Reading B repeats it against each new total until nothing changes.
- **Effective bps** = the smallest haircut_bps whose chain-formula value does not exceed the leg's counted value, so the formula at that bps reproduces it.
- In reading B, two equal legs can end a few atoms apart (R2: 2,298,333,315 and 2,298,333,347); that is the leftover-atoms rule, applied in leg order.

**Not modelled:**
- non-stablecoin backing legs;
- staleness beyond `max_snapshot_age_blocks` (all reads are at one block);
- the informational ≥ 2% non-freezable buffer;
- the depeg row (L93);
- USDC `paused()`, which has no WS10 tier;
- any third issuer (refused: WS10 prices only a primary and a secondary).

The reserve fixtures R1-R4 and the synthetic tier rows use synthetic vault addresses and RPC answers (`fixtures.json`).

## Reproduce

```
python3 ws10_calc.py run                      # offline, from reads_ws10.json and fixtures.json; ends "9 PASS, 0 FAIL"
python3 -m unittest -v test_ws10_calc         # 14 tests
python3 ws10_calc.py read --block 26639680    # re-pin the four reads (needs an archive node; uses Tenderly's public gateway)
```
