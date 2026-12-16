# NAV reserve proof check: SP1 Groth16 verification through arkworks, 136x and 138x faster in Post Fiat's fee benchmark on two machines

Post Fiat's `nav_reserve` transaction spends nearly all of its execution time in one call, `sp1_verifier::Groth16Verifier::verify`, in `crates/execution/src/nav_sp1_verifier.rs` (L144 and L482 at `5119754`). Those two calls are the only verification calls into sp1-verifier in `postfiat-execution`, so every SP1 Groth16 path in that crate goes through them: NAV reserve, the NAV overlay and vault-asset paths, base finality, the Ethereum beacon and Solana bridge, yolo collections and targets, and NFT escrow. Only `nav_reserve` is benchmarked here.

sp1-verifier 6.10.0 does its BN254 arithmetic with `substrate-bn-succinct-rs` 0.6.1, whose one accelerated path is the SP1 zkVM precompiles (`cfg(target_os = "zkvm")`). A validator runs it as plain Rust. `nav_reserve_arkworks.patch` runs the same proof bytes through arkworks instead, behind a guard that refuses non-canonical encodings first. On every input tested below, a copy of the patch's check accepted and rejected what sp1-verifier did. Tested, not proven.

Who uses this: Post Fiat maintainers deciding whether to change the verifier, and anyone pricing NAV reserve transactions under `fee-schedule-v1`.

The patch is also commit [`7dc2f62`](https://github.com/kwandoletcher/postfiatl1v2/commit/7dc2f62d998742c89d33123a1a45d327804f168f) on a fork branch whose only other commit adds the CI workflow; this folder's patch is byte-identical to `git diff 5119754 7dc2f62`.

## Results

Two machines:
- an x86-64 desktop, Ubuntu under WSL2 (`logs/env.txt`): one run of each step, in `logs/`;
- a GitHub-hosted `ubuntu-latest` runner (image ubuntu26 20261214.36.1, 4 vCPUs, INTEL(R) XEON(R) PLATINUM 8573C, 15 GB): three rounds of the fee benchmark, sides alternating, in [CI run 49869684706](https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49869684706). Its job output is archived in `logs/ci_bench.txt` and `logs/ci_checks.txt`, because Actions logs need a GitHub login and expire.

Post Fiat at `5119754` with its pinned rustc 1.95.0 in both. An earlier CI run, [49866009610](https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49866009610), on an AMD EPYC 7763 runner, gave 367.32 → 2.394 ms (153.4x) and the same check results. Its `checks` job shows red because the last step's `diff` returned 1 on the expected 23-crate difference; the workflow was amended by that one line and rerun.

| | before | after the patch | source |
|---|---|---|---|
| `nav_reserve` p50, desktop | 184.25 ms | 1.354 ms | `logs/before_fee.log`, `logs/after_fee.log` |
| `nav_reserve` p50, CI runner, median of 3 runs | 333.37 ms | 2.414 ms | `logs/ci_bench.txt` |
| `transparent` p50 (plain payment, `empirical_fee_tests::transparent`), desktop | 0.155 ms | 0.164 ms | same as row 1 |
| `postfiat-execution` lib tests, release, desktop | 500 passed, 0 failed | 501 passed, 0 failed | `logs/*_lib_tests.log` |
| `postfiat-execution` lib tests, CI runner | 500 passed, 0 failed | 501 passed, 0 failed | `logs/ci_bench.txt` |
| one verification, standalone bench, desktop | 198.433 ms (mean of 30) | 1.02 ms (mean of 300) with the prepared key cached | `logs/timing.txt` |

The fee rows come from `empirical_fee_tests::reserve` and `::transparent` in `crates/execution/src/empirical_fee_tests.rs` (3 warm-ups, 40 samples), the tests `benchmarks/fee-sizing/run` drives; these runs call cargo directly with the filter `empirical_fee_tests::` and `--locked`. The patch carries its own `Cargo.lock` change. `logs/fee_summary.txt` lists every fee row.

In this run the 40 unpatched `nav_reserve` samples ran from 182 to 228 ms, and rows the patch does not touch moved by at most 1.1x between the two fee runs. I ran the desktop steps four times that day; this folder holds the last. I discarded one for noise (unpatched p50 285.40 ms, untouched rows about 2x apart; it would have shown a larger ratio). The other two gave 184.72 → 1.33 ms and 190.62 → 1.404 ms, and their logs are not kept here. In the second of those the standalone bench timed the unchanged call at 324.53 ms; the bench is built with rustc 1.100.1 and I have not isolated the cause. `fee-schedule-v1` records 325.363 ms for this verification. Read any single figure as good to about 2x against a 136x change.

## Same accept/reject rule?

Tested, not proven. `bench/src/diff.rs` runs three checks on each input: sp1-verifier, arkworks alone, and arkworks behind a copy of the patch's guard (`ark_verify_guarded`). The patch's own function, `sp1_groth16_accepts`, is exercised by its unit test in `nav_sp1_verifier.rs` (flag bits and zeroed points) and by the lib tests. The inputs are the two NAV reserve proofs in `crates/execution/testdata`; the two yolo-target fixtures there were not run.

| | fixture 1 (`nav-reserve-v1-qualified`) | fixture 2 (`a666-nav-reserve-v1-shadow`) |
|---|---|---|
| hand-built cases | 88 | 88 |
| every single-bit flip | 7,520 (proof and public values) | 2,848 (proof) |
| random 1-3 bit corruptions, seeded per case | 4,000 | 1,000 |
| mismatches, arkworks alone | 3 hand-built, 3 bit flips, 0 random | 3 hand-built, 3 bit flips, 0 random |
| mismatches, arkworks + guard | 0 | 0 |

arkworks alone is not equivalent. Its uncompressed reader treats the top two bits of each y coordinate as flags, so setting bit 7 of proof byte 132 (A.y), 228 (B.y1) or 324 (C.y) gives a proof that arkworks accepts and sp1-verifier rejects; the hand-built and bit-flip mismatches are those same three inputs. The patch refuses any coordinate >= q and any all-zero point before arkworks reads the bytes. `logs/vk_check.txt` shows both libraries load the same verifying-key points.

## Checks

| | before | after the patch | logs |
|---|---|---|---|
| `cargo fmt --all -- --check` | passes | passes | `logs/fmt_*.txt` |
| `cargo clippy --locked -p postfiat-execution --all-targets -- -D warnings` | passes | passes | `logs/clippy_*.txt` |
| `cargo deny check advisories licenses bans` (cargo-deny 0.20.2, the version Post Fiat's product-security CI pins; their CI also runs `sources`, not run here) | advisories FAILED, bans ok, licenses ok: RUSTSEC-2026-0682 | advisories FAILED, bans ok, licenses ok: RUSTSEC-2024-0388, RUSTSEC-2026-0682 | `logs/deny_*.txt` |

The CI run repeats these checks on both sides with the same results (job `checks`). That job prints each exit code and does not fail on them, so read its EXIT lines, not the job colour.

cargo-deny already fails at `5119754` without the patch, on an advisory the patch does not touch (RUSTSEC-2026-0682, fips204 0.4.6). The patch adds one error: RUSTSEC-2024-0388, derivative 2.2.0 is unmaintained. Bans and licences pass on both sides. paste 1.0.15 raises nothing because `deny.toml` ignores RUSTSEC-2024-0436, with a reason that says paste sits only in the Arc conformance tool; with the patch it is also in `postfiat-execution`, so that reason would need rewording. Taking the patch as it stands needs a `deny.toml` entry for RUSTSEC-2024-0388, or the ark-ec-only variant under Cost, which drops derivative.

## Not tested

- The other SP1 paths and the yolo-target fixtures in the differential test; they are covered only by the lib tests.
- A proof that verifies only under the BLAKE3 public-values hash. The patch keeps that fallback, but no fixture exercises it.
- A proof generated with a nonzero nonce. Both fixtures use 0.
- Native Linux, aarch64, a running node.
- Clippy across the whole workspace with Post Fiat's CI features (only `postfiat-execution` above).

## Cost

- `Cargo.lock` gains 12 packages (+167 and -2 lines): ark-bn254, ark-crypto-primitives and its macros, ark-ec, ark-groth16, ark-poly, ark-relations, ark-serialize-derive, ark-snark, blake2, hashbrown 0.15.5, merlin (`logs/lock_stat.txt`).
- `postfiat-execution`'s normal and build graph grows from 231 to 254 crates (`logs/tree_diff.txt`). Besides the 12, it now compiles ark-ff and its asm and macros crates, ark-serialize, ark-std, educe, enum-ordinalize and its derive crate, itertools 0.13.0, derivative 2.2.0 and paste 1.0.15. The lock already held those 11, but nothing in this crate's graph used them. derivative comes in through ark-groth16 → ark-crypto-primitives, paste through ark-ff (`logs/tree_after_inverted_*.txt`).
- The patch copies sp1-verifier's arkworks converter (about 220 lines) into `crates/execution/src/sp1_groth16_ark.rs` instead of turning on sp1-verifier's `ark` feature, which takes ark-groth16 0.5.0 with its default features. In the crates' own feature tables, ark-groth16's default `parallel` feature turns on rayon and `std`, and ark-relations' `std` turns on tracing-subscriber 0.2 (RUSTSEC-2025-0055). The copy is MIT or Apache-2.0 (`bench/LICENSE-sp1-verifier-MIT`).
- The patch fixes sp1-verifier 6.10.0's accept rule in a copy, while `Cargo.toml` allows `6.3.1` and up: an sp1-verifier upgrade that changes its rule needs this copy re-checked.
- `tools/b23-nav-canary` and `tools/new-navcoin-canary` depend on `postfiat-execution` by path and keep their own `Cargo.lock` (sp1-verifier 6.3.1). The patch leaves them alone. Both already fail `cargo metadata --locked` at `5119754` without the patch, so they need regenerating either way (`logs/tool_lockfiles.txt`).
- An alternative with fewer crates: the Groth16 check is about 15 lines on ark-ec alone (prepare the inputs, `multi_miller_loop`, `final_exponentiation`). That drops ark-groth16, ark-crypto-primitives, ark-relations, ark-snark, blake2, merlin and derivative; paste stays, through ark-ff. Not built here.

## Fee schedule

`docs/specs/fee-schedule-v1.md` sets `SP1_GROTH16_VERIFY_FEE_ATOMS = 35_000` from this transaction's 1,481.52x CPU ratio to a plain payment (330.429 ms). Against the `transparent` row of `empirical_fee_tests::transparent` in the desktop runs, the CPU ratio is 1,182x before and 8.2x after. This folder proposes no fee constants.

## Rerun

```
bash run_all.sh
```

It fetches Post Fiat at `5119754` and both NAV reserve fixtures from GitHub, builds `bench/`, and rewrites every file in `logs/` except `deps_check.txt` and `tool_lockfiles.txt`, written by hand from the other logs and a one-off check, and the two `ci_*.txt` copies of the CI run. It needs git, curl, python3 and rustup, and cargo-deny 0.20.2 for the advisory check. The CI workflow is `.github/workflows/nav-reserve-groth16.yml` on the fork branch; `ci_workflow.yml` here is a byte-identical copy.

## Files

- `nav_reserve_arkworks.patch`: the change to `crates/execution` and `Cargo.lock` (`git apply` at `5119754`).
- `bench/`: the standalone timing bench, the differential test and the verifying-key check (`g16bench`, `g16bench vk`, `g16bench diff N exhaustive[-pv]`).
- `run_all.sh`: the commands that produced `logs/`.
- `logs/deps_check.txt`: what the dependency logs show, in one page.
- `logs/ci_bench.txt`, `logs/ci_checks.txt`: the result lines of CI run 49869684706, without timestamps.
- `ci_workflow.yml`: the CI workflow, a copy of the one on the fork branch.
