# fee-schedule-v1 conformance-vector count: five stale counts fixed, and a check that keeps them in step

Upstream PR: https://github.com/postfiatorg/postfiatl1v2/pull/808 (one commit `c0e821d53bfd7d41781f7eed8f0a4ad470e5fa9b`, parent main `42300fb44c0d43daab14cf15c049b11df18eb5e3`). The card pinned main `dcbd7e583e02e30a4a2ac3398044efe25e03f71e`; the three files involved have the same git blobs at both commits (section 1). When the PR was opened (2026-12-18 02:10Z) main was at `9b2cdb7`, with the spec and test blobs unchanged (`22125c3c`, `cb7d770a`).

## 1. Core

Run 1, the check alone with the spec unchanged (https://github.com/kwandoletcher/postfiatl1v2/actions/runs/50199340542; head `0bc8aad` = check commit `eae240b` + fork-only workflow commit). Lines of `ci_run1_unfixed.log`:
```
L697: 2026-12-18T01:15:22.6186588Z thread 'fee_schedule_v1_rust_trace_matches_lean' (6643) panicked at crates/execution/tests/lean_fee_schedule_v1_conformance.rs:206:5:
L698: 2026-12-18T01:15:22.6187233Z docs/specs/fee-schedule-v1.md states a vector count other than 23 at (line, count): [(36, 18), (418, 18), (622, 18), (623, 18), (685, 18)]
L707: 2026-12-18T01:15:22.6189126Z test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
L710: 2026-12-18T01:15:22.6364389Z TEST_EXIT=101
```
Run 2, the PR commit (https://github.com/kwandoletcher/postfiatl1v2/actions/runs/50199340454; head `63afd6d` = `c0e821d` + the same workflow commit). Lines of `ci_run2_fixed.log`:
```
L715: 2026-12-18T01:15:56.9839106Z fee-schedule-v1 differential oracle passed (23 vectors)
L718: 2026-12-18T01:15:56.9853053Z test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.39s
L720: 2026-12-18T01:15:56.9979495Z TEST_EXIT=0
```
Same test file in both runs, and the PR is two files (`git ls-tree` at the base, the check commit and the PR commit; `git diff --stat` base..PR):
```
dcbd7e5: 100644 blob cb7d770af2e04d7a9a0b26357e76fae47ce8e532 crates/execution/tests/lean_fee_schedule_v1_conformance.rs
dcbd7e5: 100644 blob 22125c3c0ba204956a1c2eaae65e77c80c0ff57e docs/specs/fee-schedule-v1.md
dcbd7e5: 100644 blob 31c56f919f5da5a25ce759a1519c39ff419f2f75 formal/lean/fee-schedule-v1/FeeScheduleV1/Conformance.lean
42300fb: 100644 blob cb7d770af2e04d7a9a0b26357e76fae47ce8e532 crates/execution/tests/lean_fee_schedule_v1_conformance.rs
42300fb: 100644 blob 22125c3c0ba204956a1c2eaae65e77c80c0ff57e docs/specs/fee-schedule-v1.md
42300fb: 100644 blob 31c56f919f5da5a25ce759a1519c39ff419f2f75 formal/lean/fee-schedule-v1/FeeScheduleV1/Conformance.lean
eae240b: 100644 blob 6c577c4bdf75c28789f76b97bc5cb60bf01565ee crates/execution/tests/lean_fee_schedule_v1_conformance.rs
eae240b: 100644 blob 22125c3c0ba204956a1c2eaae65e77c80c0ff57e docs/specs/fee-schedule-v1.md
c0e821d: 100644 blob 6c577c4bdf75c28789f76b97bc5cb60bf01565ee crates/execution/tests/lean_fee_schedule_v1_conformance.rs
c0e821d: 100644 blob 2f1fc087702564cac74a2634700b524f7f51df86 docs/specs/fee-schedule-v1.md
.../tests/lean_fee_schedule_v1_conformance.rs      | 36 ++++++++++++++++++++++
docs/specs/fee-schedule-v1.md                      | 10 +++---
2 files changed, 41 insertions(+), 5 deletions(-)
```
The five changed lines of `docs/specs/fee-schedule-v1.md` (the stated count only; nothing else on any line changes):
```
L36: …ry`) | Fee formulas, the 18 floor vectors -> …ry`) | Fee formulas, the 23 floor vectors
L418: …rows separately from the 18 canonical vectors -> …rows separately from the 23 canonical vectors
L622: …ule_v1_check` passes the 18 canonical floor vectors -> …ule_v1_check` passes the 23 canonical floor vectors
L623: …ormance.rs) compares all 18 Rust fee and unit pairs -> …ormance.rs) compares all 23 Rust fee and unit pairs
L685: …chedule_v1_check` on all 18 vectors -> …chedule_v1_check` on all 23 vectors
```
The vector list has 23 entries: `formal/lean/fee-schedule-v1/FeeScheduleV1/Conformance.lean` has 23 `label :=` entries, and `crates/execution/tests/lean_fee_schedule_v1_conformance.rs` L175 is `assert_eq!(labels.len(), 23);`.

Keyless replay (each prints the stated counts at the commit):
```
curl -sL https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/42300fb44c0d43daab14cf15c049b11df18eb5e3/docs/specs/fee-schedule-v1.md | grep -n -o -E '(^| )[0-9]+ (canonical |floor |canonical floor )?vectors|(^| )[0-9]+ Rust fee and unit pairs'
curl -sL https://raw.githubusercontent.com/kwandoletcher/postfiatl1v2/c0e821d53bfd7d41781f7eed8f0a4ad470e5fa9b/docs/specs/fee-schedule-v1.md | grep -n -o -E '(^| )[0-9]+ (canonical |floor |canonical floor )?vectors|(^| )[0-9]+ Rust fee and unit pairs'
curl -sL https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/42300fb44c0d43daab14cf15c049b11df18eb5e3/formal/lean/fee-schedule-v1/FeeScheduleV1/Conformance.lean | grep -c 'label :='
curl -s https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50199340542/jobs | grep -E '"(name|conclusion|head_sha)"'
curl -s https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50199340454/jobs | grep -E '"(name|conclusion|head_sha)"'
```
The two `api.github.com` lines print each run's job and step conclusions: run 1 (head `0bc8aad`) fails only at the step "The fee-schedule-v1 conformance test", and run 2 (head `63afd6d`) passes every step.

## 2. Full rerun

Lean 4.20.0 on PATH (as `rust-ci.yml` installs it, sha256 in `formal/lean/lean-release.sha256`), Rust 1.95.0:
```
git clone https://github.com/kwandoletcher/postfiatl1v2.git && cd postfiatl1v2 && git checkout eae240bbfbc44285e646304d8bec23c04919bd88
cargo test --locked -p postfiat-execution --test lean_fee_schedule_v1_conformance -- --nocapture   # fails at the check, L206
git checkout c0e821d53bfd7d41781f7eed8f0a4ad470e5fa9b
cargo test --locked -p postfiat-execution --test lean_fee_schedule_v1_conformance -- --nocapture   # passes, 23 vectors
```

## 3. Files

- `ci_run1_unfixed.log`, `ci_run2_fixed.log`: the full job logs of the two runs (`gh run view <id> --log`).
- `pr_commit.patch`: GitHub's patch of the PR commit, https://github.com/postfiatorg/postfiatl1v2/commit/c0e821d53bfd7d41781f7eed8f0a4ad470e5fa9b.patch (the same diff as https://github.com/postfiatorg/postfiatl1v2/pull/808.patch).
- `ci_workflow.yml`: the fork-only workflow both runs used.
