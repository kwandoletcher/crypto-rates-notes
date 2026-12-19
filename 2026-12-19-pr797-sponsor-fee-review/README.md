# PR #797 review: does the FastLane sponsor-fee command sign the fee-schedule-v1 minimum?

[postfiatorg/postfiatl1v2 PR #797](https://github.com/postfiatorg/postfiatl1v2/pull/797) (head `f5f0a3e5`) adds
`postfiat-node fastlane-submission-fee-sign`, which signs the minimum submission fee from a sponsor account for
`Redeem`, `AnchorCheckpoint`, `Control` and `IssuerControl` filings. This folder recomputes that minimum from
fee-schedule-v1 itself and compares it with the fee the command signs in tests run on a public review fork.

**Result: clean, with one test-coverage note.**
- For every filing the PR's tests sign through the command, the signed fee equals the Section 3.4 minimum
  `1 + ceil(B / 512) + 16 × V + 10`, the receipt's `minimum_fee` and the fee burned. The fee table is below.
- `Redeem` and `IssuerControl` take the same signing path but are not signed through the command in any PR test.
  An execution-level test already checks their formula.

**Who uses this.** Maintainers deciding on the merge, and operators who sponsor FastLane filings and need the fee
each one costs.

## Fee table

`fee_table.csv`, printed by `sponsor_fee_check.py` (minimum in native atoms; the command's `fee_pft` and the
receipts carry the same number):

```
operation,case,payload_bytes,votes,signature_fee_basis,schedule_minimum_atoms,signed_fee_pft,source
AnchorCheckpoint,AnchorCheckpoint,71608,5,ML-DSA-65 sponsor (no issuer),231,231,"PR test fixture, signed through fastlane_submission_fee_sign on the review fork"
Control,Control(ActivateCommittee),177206,10,ML-DSA-65 sponsor (no issuer),518,518,"PR test fixture, signed through fastlane_submission_fee_sign on the review fork"
Control,Control(StopPrepare),73593,5,ML-DSA-65 sponsor (no issuer),235,235,"PR test fixture, signed through fastlane_submission_fee_sign on the review fork"
Redeem,"Redeem, spec example 65,536 bytes",65536,5,ML-DSA-65 sponsor (no issuer),219,,not signed through the command in any PR test
IssuerControl,"IssuerControl, spec example 65,536 bytes",65536,5,issuer ML-DSA-87,229,,not signed through the command in any PR test
IssuerControl,"IssuerControl, spec example 65,536 bytes",65536,5,issuer SLH-DSA,347,,not signed through the command in any PR test
IssuerControl,"IssuerControl, spec example 65,536 bytes",65536,5,issuer SLH-DSA with everyday approval,348,,not signed through the command in any PR test
```

The first three rows are the PR's own test fixtures, signed through `fastlane_submission_fee_sign` by the two
review tests on the review fork. Their payload bytes differ slightly from run to run, so each run prints its own
bytes, and the check recomputes the minimum from them. The last four rows apply the spec's worked example
(65,536 bytes, 5 votes) to the two types no test signs through the command, one row per issuer signature scheme.

## Method

1. **The schedule, from the spec and the Lean model at upstream main `73e34beb`, not from the Rust.**
   - Section 3.4 (L297-L306) gives each of the four operations `1 + B + 16 × V + 10`; `IssuerControl` adds
     `sig_fee(issuer)`.
   - The Lean `fastLaneCertificate` case (Schedule.lean L62) is the same sum. Its parameters come from
     `v1Params`: base 1, 512-byte quantum, 16 per vote, issuer signature fee 10 (ML-DSA-87), 128 (SLH-DSA) or
     129 (with everyday approval).
   - The calculator reproduces the spec's own worked example: 219 atoms, or 348 with dual issuer approval.
2. **The fee the command signs, on the review fork.** The fork branch is the PR head plus one test-only commit
   (99 added lines in the existing test module, no other line changed) plus one workflow commit.
   - The workflow runs the PR's four tests on the PR head's own source.
   - It then runs two review tests. Each replays the PR's fixtures (AnchorCheckpoint with 5 votes,
     Control/StopPrepare with 5 votes, Control/ActivateCommittee with 5 plus 5 nested votes), signs each through
     the command and executes it.
   - Each test prints the payload bytes, the vote count, the signed fee, the receipt's `minimum_fee` and the fee
     burned.
   - One step per filing recomputes the minimum from the printed bytes and votes in shell arithmetic, and fails
     unless all four numbers equal it.
3. **The source lines the review cites,** located by the script at the PR head: the shared signing path, the three
   refusal categories and their tests, and the existing execution-level check.

## Limitations

- `Redeem` and `IssuerControl` are not signed through the command in any test, the PR's or ours. Building valid
  filings of those types inside the node crate's test module needs fixtures that exist only in the execution
  crate's end-to-end test. Their fee is covered at execution level by `check_certificate_fee`
  (`crates/execution/tests/root_profile_fastlane.rs` L718-L799).
- `IssuerControl` serializes only in builds with the `new-devnet-accounts` feature (`crates/types/src/fastswap_types.rs`
  L892-L893), so the command can sign one only in such a build.
- The review reads the PR at `f5f0a3e5` and the spec and Lean at `73e34beb`; later commits are not covered.
- Payload bytes vary slightly between runs, so the byte counts and fees in the table are those of run 50534526322;
  the workflow recomputes the minimum from each run's own printed values.
- An earlier workflow commit on the review fork (`7a88e746`) put fixed byte values in its step names. It was
  replaced by a force-push to the fork's `ci/` branch, and its run 50534269042 was cancelled, before any link
  to it was published.

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes && cd crypto-rates-notes/2026-12-19-pr797-sponsor-fee-review
python3 -I sponsor_fee_check.py          # offline, from the committed archive of the upstream files
```

The fee lines come from the review fork's CI run; `review_output.txt` holds them as printed there.
