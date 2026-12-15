# Raw proof: Post Fiat NAV reserve-proof kit, valuation-scale guard for the Aave v3 and Hyperliquid legs (PR #760)

- **PR:** https://github.com/postfiatorg/postfiatl1v2/pull/760, head 6d40281a8af1cbedbf15cab9655d1c3b2e88ecad, base main, off upstream 95e4ca6066e778f879a30d51b3b551742c8d67de. +195 −0 in 3 files: the guard in `lib.rs` (25 lines) and 85 test lines in each of `aave_v3.rs` and `hyperliquid_receipt.rs`. The net diff is `pr760.diff` in this folder (sha256 71d365fc24421a8e…).
- **CI:** run https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49487095089 on the fork's branch `ci/nav-valuation-scale-tests` at d2871a38ee2b9344305f4220a96119ae86bd456e, which is the PR head plus a fork-only workflow ([nav-valuation-scale-tests.yml](https://github.com/kwandoletcher/postfiatl1v2/blob/d2871a38ee2b9344305f4220a96119ae86bd456e/.github/workflows/nav-valuation-scale-tests.yml)); `tools/` is identical. Jobs `fixed` and `unfixed`: success; `unfixed` succeeds only if both 1e6 tests print FAILED and both 1e8 tests print ok (its checks, log 1514-1518).
- **Transcript:** https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/150bf57beb3bd4c059412469e25cdf24d021e318/2026-12-15-nav-valuation-scale-guard/ci_transcript.txt (the run's log lines, verbatim). Below, each line is its log line number, the job, and the text after the log timestamp.

## Without the guard (job `unfixed`: `lib.rs` from 95e4ca6, new tests kept)
```
1947 [unfixed] test aave_v3::tests::guest_dispatch_refuses_aave_evidence_at_valuation_scale_1e6 ... FAILED
1948 [unfixed] test hyperliquid_receipt::tests::guest_dispatch_refuses_hyperliquid_evidence_at_valuation_scale_1e6 ... FAILED
1949 [unfixed] test aave_v3::tests::guest_dispatch_accepts_aave_evidence_at_valuation_scale_1e8 ... ok
1950 [unfixed] test hyperliquid_receipt::tests::guest_dispatch_accepts_hyperliquid_evidence_at_valuation_scale_1e8 ... ok
1956 [unfixed] thread 'aave_v3::tests::guest_dispatch_refuses_aave_evidence_at_valuation_scale_1e6' (5559) panicked at crates/reserve-proof-types/src/aave_v3.rs:1992:22:
1957 [unfixed] called `Result::unwrap_err()` on an `Ok` value: ()
1962 [unfixed] thread 'hyperliquid_receipt::tests::guest_dispatch_refuses_hyperliquid_evidence_at_valuation_scale_1e6' (5561) panicked at crates/reserve-proof-types/src/hyperliquid_receipt.rs:1727:22:
1963 [unfixed] called `Result::unwrap_err()` on an `Ok` value: ()
1970 [unfixed] test result: FAILED. 2 passed; 2 failed; 0 ignored; 0 measured; 90 filtered out; finished in 0.20s
```
Upstream accepts the 1e6 observation (`Ok`), so both refusal tests fail, and both 1e8 acceptance tests pass.

## With the guard (job `fixed`)
```
536 [fixed] test aave_v3::tests::guest_dispatch_refuses_aave_evidence_at_valuation_scale_1e6 ... ok
537 [fixed] test hyperliquid_receipt::tests::guest_dispatch_refuses_hyperliquid_evidence_at_valuation_scale_1e6 ... ok
538 [fixed] test aave_v3::tests::guest_dispatch_accepts_aave_evidence_at_valuation_scale_1e8 ... ok
539 [fixed] test hyperliquid_receipt::tests::guest_dispatch_accepts_hyperliquid_evidence_at_valuation_scale_1e8 ... ok
541 [fixed] test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 90 filtered out; finished in 0.30s
1132 [fixed] test result: ok. 94 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 6.97s
```
The step "Test and format-check the open proof kit, as product-security-ci does" runs `cargo test --locked -p reserve-proof-types` (log 562), the kit's full `cargo test --locked` (563; its output is log 946-1163) and `cargo fmt --all -- --check` (564; it prints nothing on success). Log 946-1163 has 13 `test result` lines, all `ok`: 138 passed, 0 failed; 1132 is this crate's suite inside that run. The jobs API reports that step and the four-test step as success.

## Replays (keyless)
```
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/150bf57beb3bd4c059412469e25cdf24d021e318/2026-12-15-nav-valuation-scale-guard/ci_transcript.txt | grep -E '^(536|537|538|539|541|1132|1947|1948|1949|1950|1956|1957|1962|1963|1970): '
curl -s https://api.github.com/repos/postfiatorg/postfiatl1v2/pulls/760 | python3 -c "import json,sys;p=json.load(sys.stdin);print(p['head']['sha'],p['additions'],p['deletions'],p['changed_files'])"
curl -s https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/49487095089/jobs | python3 -c "import json,sys;[print(j['name'],j['conclusion'],[(s['name'],s['conclusion']) for s in j['steps']]) for j in json.load(sys.stdin)['jobs']]"
```
Run at 07:30 UTC on Dec 15, these print the 15 lines above (each with its step name and timestamp), then `6d40281a8af1cbedbf15cab9655d1c3b2e88ecad 195 0 3`, then both jobs and every step as `success`.
