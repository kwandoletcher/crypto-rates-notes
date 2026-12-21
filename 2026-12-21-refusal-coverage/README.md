# Refusal coverage of three Post Fiat L1 operator modules

Which `raise` statements in three operator modules of [postfiatorg/postfiatl1v2](https://github.com/postfiatorg/postfiatl1v2) at commit `4fa3047e952e3f34ab147142b9982556ce0de5dd` does no test reach?

**Who uses it:** maintainers deciding which refusals need a test before these modules change, and anyone reviewing a change to them.

| Module | Test module | Run from |
|---|---|---|
| `tools/tasknode-validator-binding/registry.py` | `test_registry` | that folder, with `PYTHONPATH=<repo>/python` |
| `ops/chain-watch/chain_watch.py` | `test_chain_watch` | that folder |
| `ops/withdraw/faucet_service.py` | `test_faucet_service` | that folder |

The tables are built from the public CI run of this folder's workflow (`.github/workflows/refusal-coverage.yml`). They are committed with the run that produced them.

## Results

From [CI run 50844066337](https://github.com/kwandoletcher/crypto-rates-notes/actions/runs/50844066337) (Python 3.12.16), with each suite run 10 times, one test at a time, with no network:

| Module | Tests | Raise statements | Covered in every run | In some runs | In none |
|---|---:|---:|---:|---:|---:|
| `registry.py` | 10 | 32 | 11 | 0 | 21 |
| `chain_watch.py` | 19 | 21 | 14 | 1 (L160) | 6 |
| `faucet_service.py` | 4 | 2 | 0 | 0 | 2 |

Every raise line, with the tests that executed it or "none", is in [tables.md](tables.md). The run's own JSON for each module is in [results/](results/). Later runs of the workflow must match those files line for line; only `chain_watch.py` L160, which is timing-dependent, may vary.

## The tracer

`refusal_trace.py` runs each test of a unittest module on its own, as a one-test suite so `setUpModule` and `setUpClass` still run. It runs under `sys.settrace` and `threading.settrace`, finds every `raise` statement in the target file with `ast`, and records which tests executed each one. With `--runs N` the whole suite runs N times, and each raise is reported as covered in k of N runs:
- `covered`: in every run;
- `SOMETIMES`: in some runs, which marks a timing-dependent line;
- `UNTESTED`: in none.

```
python3 refusal_trace.py TARGET.py TEST_MODULE [TEST_MODULE ...] [--runs N] [--json OUT.json] [--label NAME]
```

It exits 1 if any test fails, if no test loads, or if no line of the target file ran in any run.

It generalizes a helper written for a review of PR #833 (`.github/review833/review833_trace.py` in kwandoletcher/postfiatl1v2 at `987261e9`). That review's module, `ops/sol-live/sol_testnet_relay.py`, is not covered here.

**Standard library only.** Upstream's Python test dependencies are hash-locked (`requirements-test.txt`, generated with `uv pip compile --generate-hashes` for Python 3.12), so a tool that needs no install runs next to them unchanged. The general alternative is coverage.py with per-test contexts. It gives the same attribution for all lines, not only `raise` statements.

**Known limits:**
- A line that holds both a condition and its raise (`if bad: raise X`) runs whenever the condition is evaluated. The tracer counts it as covered even when nothing was raised, and flags it `one_line_if`.
- Code that a test runs in a child process is not traced. `test_chain_watch.py` L489 starts `chain_watch.py --heartbeat-seconds -1` as a child. That run ends at `parser.error` on `chain_watch.py` L507, which is not a `raise` statement, before L541. So no row in the table depends on it.
- A bare `raise` re-raises the exception being handled. It is flagged `reraise` and is not a refusal of its own.
- A thread started by one test keeps its trace function after that test ends. A raise that such a thread runs later is credited to whichever test is running at the time, so a `SOMETIMES` line's test names can include tests that did not start it.
- The test counts in the CI step names (19, 10 and 4 tests) are specific to the pinned upstream commit.

## Known-answer self-test

`selftest/` holds a fixture module whose raise lines each end with the result the tracer must give. It has a covered raise, an untested raise, a raise in a thread, a raise that spans several lines, a one-line `if x: raise` and a bare re-raise. `python3 -B selftest/run_selftest.py` traces it over two runs and fails on any difference. CI runs it before the three modules.

## How CI runs it

The workflow:
- checks out this repository, sets up Python 3.12, and checks out upstream at the full commit into `up/`;
- asserts the upstream checkout's `git rev-parse HEAD`;
- runs the self-test;
- proves that the test namespace (`sudo unshare -n`, with loopback up because the tests start local HTTP servers) cannot reach the network;
- then traces each module over 10 runs inside that namespace.

The probe must also connect from outside the namespace, so a passing probe cannot be vacuous. Each module step checks that a plain grep count of `raise` lines in the source equals the tracer's raise rows and its test-name rows. A compare step (`compare_results.py`) then requires the run to equal the committed results. Each step is named by what it asserts and fails unless that holds. The step names and conclusions are public in the run's jobs JSON.

## Reproduce

```
git clone https://github.com/postfiatorg/postfiatl1v2.git up && git -C up checkout 4fa3047e952e3f34ab147142b9982556ce0de5dd
cd up/ops/chain-watch && python3 -B <this folder>/refusal_trace.py chain_watch.py test_chain_watch --runs 10
cd up/tools/tasknode-validator-binding && PYTHONPATH=<up>/python python3 -B <this folder>/refusal_trace.py registry.py test_registry --runs 10
cd up/ops/withdraw && python3 -B <this folder>/refusal_trace.py faucet_service.py test_faucet_service --runs 10
```
