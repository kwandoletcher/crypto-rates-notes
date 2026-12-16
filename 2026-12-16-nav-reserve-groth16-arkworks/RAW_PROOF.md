# Raw proof: SP1 Groth16 verification through arkworks, Post Fiat `5119754` (patch commit `7dc2f62`)

The patch is commit 7dc2f62d998742c89d33123a1a45d327804f168f on kwandoletcher/postfiatl1v2 branch `ci/nav-reserve-groth16`; `nav_reserve_arkworks.patch` in this folder is byte-identical to `git diff 5119754 7dc2f62`. Tested, not proven. No fee constants are proposed. "L" means a line of the log file named on that line.

## CI runner: GitHub-hosted, run 49869684706 (https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49869684706), job `bench`, steps Machine, Summary and Execution lib tests
```
ci_bench.txt L4: runner image: ubuntu26 20261214.36.1, label ubuntu-latest
ci_bench.txt L5: vCPUs: 4
ci_bench.txt L6: Model name:                              INTEL(R) XEON(R) PLATINUM 8573C
ci_bench.txt L65: after  nav_reserve    run1 2.413781/2.416704  run2 2.418927/2.421632  run3 2.406077/2.408988  median 2.413781/2.416704
ci_bench.txt L70: after  transparent#2  run1 0.289386/0.291901  run2 0.287411/0.289986  run3 0.287623/0.290219  median 0.287623/0.290219
ci_bench.txt L72: before nav_reserve    run1 332.555072/332.556724  run2 333.927402/333.902238  run3 333.370728/333.369626  median 333.370728/333.369626
ci_bench.txt L77: before transparent#2  run1 0.286642/0.289093  run2 0.283746/0.286162  run3 0.276958/0.279429  median 0.283746/0.286162
ci_bench.txt L78: nav_reserve median p50: before 333.370728 ms, after 2.413781 ms, ratio 138.1x
ci_bench.txt L81: ../logs/after_lib_tests.log:test result: ok. 501 passed; 0 failed; 15 ignored; 0 measured; 0 filtered out; finished in 45.93s
ci_bench.txt L83: ../logs/before_lib_tests.log:test result: ok. 500 passed; 0 failed; 15 ignored; 0 measured; 0 filtered out; finished in 54.05s
```
Each summary row gives p50 wall/CPU in ms for three rounds that alternated before and after, then the median.

## Desktop: x86-64, Ubuntu under WSL2, one fresh-directory run of `run_all.sh`
The `nav_reserve` rows as the benchmark printed them, without their two 40-sample arrays (the full lines are at the cited numbers):
```
before_fee.log L14: {"family":"nav_reserve","p50_ms":184.249893,"cpu_p50_ms":184.122263,"p95_ms":219.023919,"samples":40,"warmup":3,"payload_bytes":14801,"current_min_fee_atoms":37}
after_fee.log L60: {"family":"nav_reserve","p50_ms":1.353871,"cpu_p50_ms":1.355261,"p95_ms":1.395719,"samples":40,"warmup":3,"payload_bytes":14801,"current_min_fee_atoms":37}
before_lib_tests.log L767: test result: ok. 500 passed; 0 failed; 15 ignored; 0 measured; 0 filtered out; finished in 12.54s
after_lib_tests.log L522: test result: ok. 501 passed; 0 failed; 15 ignored; 0 measured; 0 filtered out; finished in 10.71s
```

## Differential accept/reject test, both NAV reserve fixtures
```
diff_fixture1.txt L109: RESULT structured_mismatches=3 structured_guarded_mismatches=0 random_mismatches=0 random_guarded_mismatches=0
diff_fixture2.txt L109: RESULT structured_mismatches=3 structured_guarded_mismatches=0 random_mismatches=0 random_guarded_mismatches=0
```
structured = 88 hand-built cases per fixture; random = 4,000 and 1,000 seeded corruptions; plus every single-bit flip (7,520 and 2,848 inputs), 0 guarded mismatches (`diff_fixture*.txt`).

## Checks, before and after (desktop; CI job `checks` matches, `logs/ci_checks.txt`)
```
checks_summary.txt L1: == checks before
checks_summary.txt L2: crates in postfiat-execution's normal and build graph: 231
checks_summary.txt L3: cargo fmt --check: EXIT=0
checks_summary.txt L4: cargo clippy -p postfiat-execution --all-targets -D warnings: EXIT=0
checks_summary.txt L8: == checks after
checks_summary.txt L9: crates in postfiat-execution's normal and build graph: 254
checks_summary.txt L10: cargo fmt --check: EXIT=0
checks_summary.txt L11: cargo clippy -p postfiat-execution --all-targets -D warnings: EXIT=0
deny_before.txt L232:     ├ ID: RUSTSEC-2026-0682
deny_before.txt L269: advisories FAILED, bans ok, licenses ok
deny_after.txt L234:     ├ ID: RUSTSEC-2024-0388
deny_after.txt L250:     ├ ID: RUSTSEC-2026-0682
deny_after.txt L287: advisories FAILED, bans ok, licenses ok
```

## Replay
```
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/931d444477b64ab61e0de0a46afe75fbcb4de0e6/2026-12-16-nav-reserve-groth16-arkworks/logs/before_fee.log | grep '"family":"nav_reserve"'
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/931d444477b64ab61e0de0a46afe75fbcb4de0e6/2026-12-16-nav-reserve-groth16-arkworks/logs/after_fee.log | grep '"family":"nav_reserve"'
curl -s https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/931d444477b64ab61e0de0a46afe75fbcb4de0e6/2026-12-16-nav-reserve-groth16-arkworks/logs/ci_bench.txt | grep '^\[Summary'
```
