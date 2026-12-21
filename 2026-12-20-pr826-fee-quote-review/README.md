# Review of postfiatl1v2 PR #826: fee quotes while committed entries are still listed

**Result.** At head `976fd84125543f303c5a42fc746fb287dc47bae7` (base `276b64cbdb77b1e8acfc6445669561dc461f0d20`), the escrow, NFT, offer and asset fee quotes each return the fee-schedule-v1 fee while a committed payment, a committed memo payment or a committed root control is still in the pending list. The PR's 13 tests fail at base and pass at head in public CI. Six quote-type and entry-kind pairs have no PR test; three review tests on a fork cover them and pass.

**Who uses it.** Maintainers deciding whether to merge #826, and anyone pricing transactions against a node while committed entries are still listed (wallets, relayers, fee estimators).

## Pins
- PR: https://github.com/postfiatorg/postfiatl1v2/pull/826 (state open at the time of the check; body sha256 `799ae002f32cc83804d9b619c338d56c0cb44e68e8588dca2ed5e846c00a7571`).
- Review fork: https://github.com/kwandoletcher/postfiatl1v2/tree/ci/review-826-fee-quotes
  - `a2a43ba3c5c8e7c0c1625102cb7365bfaecd2812`: test-only, adds three `review826_*` tests to the PR's two test files.
  - `3927d414`: the CI workflow.
  - `6b204a53fadad6fc8448cec187d1a1e9d9f6a9a2`: workflow fix (the review tests build in their own target directory; exact test-count guard).
- CI run cited: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/50574236885 (jobs JSON: https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50574236885/jobs).

**Failed earlier run, disclosed.** Run 50573277399 on `3927d414` failed at its review-test step: the review build reused the PR build's target directory, so 0 review tests ran. Its base job passed. Commit `6b204a53` fixed the workflow. Every figure in this folder comes from run 50574236885; none comes from the failed run.

## Files
- `fee_quote_check.py`: Python standard library only, no keys. Ports `minimumFee` from the Lean model (`Schedule.lean` L43-L49, L85-L86 at base), checks the port against the Lean bench floors (`Safety.lean` L358-L361, L372), recomputes each of the 12 fees CI printed from its printed byte count, compares the root-account fixture with the PR body's L47, and checks every cited source line against its whole-file sha256 at the pinned commit.
- `excerpts.txt`: every cited source line, verbatim with line numbers, built by the script from the pinned raw files.
- `ci_log_excerpt.txt`: the cited lines of run 50574236885's two job logs, with line numbers and each full log's sha256.
- `run_output.txt`: the script's output (online mode), 45 PASS, 0 FAIL.
- `ci_log_tests.txt` (added in the second commit): the head job's checkout lines and the 13 per-test `ok` lines, and the base job's 13 `FAILED` lines, from the same job logs.
- `RAW_PROOF.md` (second commit): the review comment's API fields, the run's step names and conclusions, the workflow's checkout lines and the per-test results, with keyless replays.
- `clean_rerun.txt` (second commit): a rerun of the first commit from a fresh public clone.

## Fees (fee schedule v1 at height 1)

| fixture | scheme | bytes | escrow | nft | offer | asset |
|---|---|---|---|---|---|---|
| root account, committed appointment | ML-DSA-87 | 15,167-15,197 | 50 | 94 | 50 | 60 |
| devnet, committed payment | ML-DSA-65 | 11,170-11,227 | 32 | 76 | 32 | 42 |
| devnet, committed memo payment | ML-DSA-65 | 11,170-11,227 | 32 | 76 | 32 | 42 |

Fee = ceil(bytes/512) + signature fee (ML-DSA-65 0, ML-DSA-87 10) + reserve (escrow, offer, NFT 10; asset 20), plus 40 + 4 for an NFT mint. The root-account row equals the PR body's figures.

## CI results (run 50574236885)
- base: `0 passed; 13 failed`. First refusal per test: bad_sequence x7, bad_key_epoch x5, fee_too_low x1.
- head at `976fd841`: `13 passed; 0 failed`.
- review tests: `3 passed; 0 failed; 1366 filtered out`. The 1,366 filtered count is specific to this pinned head (1,353 other tests plus the 13 PR tests).

## Coverage matrix
In the comment and in `excerpts.txt` (test function lines in the two PR test files at the head, and the three review tests at `a2a43ba3`).

## Limitations
- Measured on two test fixtures at fee-schedule-v1 height 1, not on a live network.
- One operation per quote: escrow create, NFT mint, offer create, asset create.
- `match=` in the offer lines is the offer quote's `match_fee` field (0); it is not a comparison result.
- Derived: escrow, offer and asset creates are priced as `transparentTransfer` through the spec's fallback (`fee-schedule-v1.md` line 314) because no family row lists them; the 12 CI fees agree.
- The PR's root-control test file has one quote helper (escrow), so its tests exercise escrow only.
- Job logs need a signed-in GitHub session to download; the step names and conclusions in the jobs JSON are keyless.

## Reproduce
```
python3 fee_quote_check.py            # fetches the pull and 9 pinned raw files, checks everything
python3 fee_quote_check.py --offline  # uses excerpts.txt and ci_log_excerpt.txt only
```
