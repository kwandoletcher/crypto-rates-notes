# pfUSDC exit check: fail when the USDC issuer has frozen the vault (postfiatl1v2)

**What:** Post Fiat's buyer-exit check, `tools/nav-proof-watch/exit_capacity.py`, passed its vault gate on the vault's USDC balance, `totalObligations()` and the vault's own `paused()`. Circle can blacklist any address or pause USDC. Either one leaves the balance on chain but unable to move, so a frozen pfUSDC vault still read as a verified exit. The fix adds the gate `usdc_issuer_freeze`: it reads USDC `isBlacklisted(vault)` and USDC `paused()`, fails if either is true (exit 2), and exits 4 if an answer can't be read.

**Who uses it:** NAVCoin holders and a network treasury that check pfUSDC redemption before counting it as cash, and the operators who run the check. It answers the credit question an issuer freeze raises: can the vault pay at all today.

**Upstream:** issue [#774](https://github.com/postfiatorg/postfiatl1v2/issues/774), PR [#777](https://github.com/postfiatorg/postfiatl1v2/pull/777), head `32ba6859ad2a6409b9b1c7bdee79bf939ee5cc98` off main `2449b304`. Not merged. Upstream CI waits for a maintainer to approve the run; the same tests ran on the fork ([run 49691324684](https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49691324684)).

**State at block 26639500 (2026-12-16 01:09:47 UTC):** the vault (`0xe7a432a28b20621a70e845c7f202004cf98e7a2c`) is not blacklisted and USDC is not paused. The vault holds 452.612524 USDC against 452.612524 USDC of obligations. A control address that Circle blacklisted at block 26631785 reads 1.

**Files:**
- `EVIDENCE.md`: links, the code, the CI lines, the reads and their replays, then the full patch.
- `pr777.patch`: GitHub's patch for the PR. `freeze_gate.patch` and `tests_only.patch`: the same change as exported locally, and its test file alone.
- `ci_transcript.txt`: the fork CI run's test-result lines, verbatim with their log line numbers.
- `clean_clone_rerun.txt`: fresh clones on Linux. Main with only the new tests: 34 run, 6 failures and 2 errors, all in the new tests and the selector test. Main with the patch: 34 pass. The PR head: 34 pass, with the same `tools/nav-proof-watch` tree as main plus the patch.
- `ci_workflow.yml`: the fork-only workflow (it runs the suite with the gate, and with `exit_capacity.py` restored from main).
- `reads_freeze_gate.json`, `pin_reads.py`: the pinned reads and the script that took them.
- `keccak_selectors.py`: derives `0xfe575a87` with a Keccak checked against `keccak256("")`, the file's three existing selectors and the ERC-20 Transfer topic.
- `wsl_clean_runs.sh`: the fresh-clone script.

**Rerun:**
- `python pin_reads.py --block 26639500` needs an archive node; it uses Tenderly's public gateway.
- `bash wsl_clean_runs.sh <folder holding the two .patch files> 32ba6859ad2a6409b9b1c7bdee79bf939ee5cc98` runs the clean clones.

**Limits:**
- The gate reads USDC, the vault's one reserve asset.
- It does not count a frozen vault at 0% or apply WS10's haircuts. WS10 is policy documentation awaiting sign-off.
- The unreadable-answer test covers `isBlacklisted` only, not USDC's `paused()`.
