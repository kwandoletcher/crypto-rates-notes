# NAV reserve-proof kit: a valuation-scale guard for the Aave v3 and Hyperliquid legs (postfiatl1v2)

**What:** in `postfiatorg/postfiatl1v2` `tools/nav-reserve-proof`, the Aave v3 and Hyperliquid receipt verifiers value a leg in USD at 1e8 and accept an observation only if its gross assets and liabilities equal that figure, while the reserve total sums observations at the context's `valuation_scale`. Under a 1e6 scale, $2 of collateral would count as $200. The fix refuses both legs in `verify_evidence` unless `valuation_scale` is 100,000,000, as the Chainlink valuation verifier already does by matching its policy scale to the context.

**Who uses it:** maintainers and issuers registering a NAV profile with Aave or Hyperliquid legs.

**Code:** branch `fix/nav-valuation-scale` on the fork `kwandoletcher/postfiatl1v2` at 6d40281a8af1cbedbf15cab9655d1c3b2e88ecad, off upstream main 95e4ca6066e778f879a30d51b3b551742c8d67de. Against upstream it adds 195 lines and deletes none: 25 in `lib.rs` (the guard), 85 of tests in each of `aave_v3.rs` and `hyperliquid_receipt.rs`.

**Tests and CI:** `ci_transcript.txt` holds the verbatim log lines of GitHub Actions run 49487095089 (https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49487095089), built from `gh run view 49487095089 --log`:
- with the fix: four new tests pass (acceptance at 1e8 and refusal at 1e6, for each leg); `cargo test --locked -p reserve-proof-types` reports 94 passed; the kit's full `cargo test --locked` and `cargo fmt --all -- --check` pass;
- with `lib.rs` restored from 95e4ca6 and the new tests kept: `test result: FAILED. 2 passed; 2 failed`, the two 1e6 refusal tests failing with `called Result::unwrap_err() on an Ok value: ()` and the two 1e8 acceptance tests passing.

The CI branch `ci/nav-valuation-scale-tests` at d2871a38 is the fix branch plus a test-only workflow file; its Rust files are identical to 6d40281a. The run's diff stat against 95e4ca6 shows 241 insertions = 195 in the PR + the 46-line fork-only workflow file.

**Limits:** the guard checks the scale, not `valuation_unit_id` (the crate has no USD unit id to compare against). It applies to guests built from this commit on; pinned program identities are unchanged. Severity is low: the scale is fixed by the registered profile, so this is a configuration guard, not an attacker-reachable path.

Prepared with AI assistance for code and drafting.
