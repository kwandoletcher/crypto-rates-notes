# Review of postfiatl1v2 draft PR #833: refusal coverage of the testnet USDC deposit relay

**Result.** At head `6c595c0814402f7c653e3f3239868d08a9665462`, the 11 tests the PR reports pass with no network. `ops/sol-live/sol_testnet_relay.py` has 41 `raise` statements; 39 are refusals, the PR's tests execute 10 of them and 29 have no test. The 0.01 USDC deposit the PR cites at slot 483505376 reads back from public RPC as one deposit instruction of 10,000 atoms into the custody address the relay derives (line 61). The relay fetches deposits with `maxSupportedTransactionVersion` 0 (line 663), while 143 of the 275 transactions at that same slot are version 1, which that request refuses.

**Who uses it.** Maintainers deciding what the relay still needs before public deposits open, and anyone checking a Solana-to-Post Fiat USDC credit against its source transaction.

## Pins
- PR: https://github.com/postfiatorg/postfiatl1v2/pull/833 (open, draft at the time of the check; body sha256 `849236788768bea95a1ec263aaed166565b7188f3003e8f831837c6546dfd479`).
- Review fork: https://github.com/kwandoletcher/postfiatl1v2/tree/ci/review-833-relay. Commits on top of the PR head: `c0a801f0` (workflow), `ecec0b29` (workflow fix), `987261e9` (trace helper `.github/review833/review833_trace.py`, not part of the PR).
- CI run cited: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/50755217122 (jobs JSON: https://api.github.com/repos/kwandoletcher/postfiatl1v2/actions/runs/50755217122/jobs; job log page: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/50755217122/job/156621099793).

**Earlier fork runs, disclosed.** Run 50753776353 on `c0a801f0` failed: the runner refused an unprivileged network namespace, so the tests never ran and its no-network step passed without testing anything. `ecec0b29` fixed the workflow (`sudo unshare -n`, and a probe that must print a failed connect from inside the namespace). Run 50754146636 on `ecec0b29` passed the same test steps before the trace step was added. Every figure here comes from run 50755217122.

## Files
- `relay_review_check.py`: Python standard library only, no keys. Checks the pull and both pinned source files by whole-file sha256, rebuilds `excerpts.txt`, reads the CI trace from `ci_log_excerpt.txt`, rebuilds `refusal_coverage.txt`, decodes the deposit from `raw/getTransaction_raw.json` with the relay's own deposit-instruction rule (lines 200-221), derives the custody and config addresses (Solana's program-derived-address rule), and checks the version-1 responses.
- `refusal_coverage.txt`: one row per `raise` statement: line, stage, refusal, covering test (its def line) or UNTESTED.
- `excerpts.txt`: every cited line of the PR body, `sol_testnet_relay.py` and `test_sol_testnet_relay.py`, verbatim with line numbers.
- `ci_log_excerpt.txt`: the cited lines of run 50755217122's job log, with line numbers and the full log's sha256.
- `raw/`: the public Solana RPC responses, byte for byte, with their requests, pull times and hashes in `raw/SOURCES.txt`.
- `run_output.txt`: the script's output (online mode).

## Method for "covered"
The trace step runs the 7 tests of `test_sol_testnet_relay` one at a time under `sys.settrace` and records which `raise` lines (found with `ast`) each test executes. A refusal counts as covered only if a test executed that line. This is about reach, not assertion strength: line 402 is one `raise` behind 14 conditions, and the test drives some of them.

## Coverage by stage (refusals covered / total)
deposit tx 0/5; activation archive 4/10; route 1/2; proof and credit 4/6; fee quote 0/1; submission readback 1/2; observer and prover 0/5; transport 0/4; decode and service 0/4. Total 10/39. Line 121 (a bare re-raise in `atomic_json`) and line 1000 (the `--check` exit status) are not refusals.

The submission fence is a state write, not a refusal (line 885; a non-retryable job is not re-enqueued, lines 591 and 638); `test_submission_fence_survives_restart` (test file line 257) covers it.

Added in the second commit: `RAW_PROOF.md` (the comment's API fields, the coverage totals, the CI steps and log lines, the deposit decode, the version-1 response, replays) and `clean_rerun.txt` (a rerun of the first commit from a fresh public clone).

## The deposit
`getTransaction` (finalized) for `5q3dK3r2…Cuci4`: slot 483505376, blockTime 1797705659, no error, legacy format. One instruction matches the relay's deposit shape (8 accounts, data byte 0 = 1, 73 bytes): program `AebTncyxHCbe5hhJjYHXfNagvKWxyfEdhyCfVAhwaPPp`, amount 10,000 atoms, depositor `4JJEuaYtJvgtMVixTbXfppHJPh6tcU5g7g7UtkvxK3sB` (the single signer), receipt `C2ERFNBjjZEb6xJR7dFsgBTW6ZWbANku6zg2u4u83iyu`. USDC moves 10,000 atoms into `BBqrfjiB9DqTw1fXxduW1EYMnfQ4C9L7vgy9SU95XvEy`, which is the address `find_program_address([b"custody"], program)` gives (bump 254), owned by that program's `config` address `FH56yTXvubjY5fhcJdvJ8NMo41GaWfkxnc8hXzCmMzKq`. This matches the body's "The witness contained one receipt" (line 9).

## Version-1 transactions
- Observed: `getTransaction` on a version-1 transaction from the same slot (`4L7nTRxq…bCzhX`) with `maxSupportedTransactionVersion` 0 returns error -32015, "Transaction version (1) is not supported by the requesting client"; with 1 it returns the transaction.
- Observed: the slot holds 62 legacy, 70 version-0 and 143 version-1 transactions.
- Derived, not run: `_process` asks for version 0 (line 663). `sol_rpc` turns the error into `RuntimeError` (line 142), tries the next RPC and raises at line 146, so the job fails at `finality_seen` and stays retryable. A deposit sent as a version-1 transaction would not be credited. The operator deposit was legacy.

## Limitations
- One operator deposit, read once; no relay run and no testnet read.
- "Covered" measures whether a test reaches a refusal, not how many of its conditions are asserted.
- The trace covers the 7 tests in `test_sol_testnet_relay`; the 4 in `test_relay_service_rc2` (a file that predates this PR) test `relay-service.py`, not this file.

## Not obtained
- Testnet validator state: the height-2570 confirmations and the 10,000-atom PFUSDC balance in body line 9.
- Anchor exporter internals (`certified_anchor.py`); only its two tests' pass result is reported.
- The epoch 1119 figure of 643 ranked validators (body, Verification list); not checked.
- Which vault the relay is configured with (`SOL_VAULT_HEX` is an environment value); the program above is the one the deposit invoked.

## Reproduce
```
python3 relay_review_check.py            # fetches the pull and 2 pinned raw files, checks everything
python3 relay_review_check.py --offline  # uses excerpts.txt, ci_log_excerpt.txt and raw/ only
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d @raw/getTransaction_request.json
```
