# Refusal coverage at postfiatl1v2 4fa3047e: raw proof

This file is in the child of f8848212, which adds only results/, tables.md, ci_log_excerpt.txt, compare_results.py, this file, README results text and one compare step; refusal_trace.py, selftest/ and netprobe.py are byte-identical to f8848212. The child's own run is linked first in the submission.

Figures below are from run 50844066337, job 156923528247, on commit f8848212. Steps and conclusions: https://api.github.com/repos/kwandoletcher/crypto-rates-notes/actions/runs/50844066337/jobs
Legend: in the core-lines block, L<n> is a line of refusal_trace.py; in the rows, L<n> is a line of the named upstream module.

## Tracer core lines (refusal_trace.py, sha256 29bd625a2089dd52..., https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/f884821227b66c8737510fff62edf66f843b6d2b/2026-12-21-refusal-coverage/refusal_trace.py)
```
L45         if isinstance(node, ast.Raise) and node.lineno not in kinds:
L67     def local(frame, event, arg):
L70             if frame.f_lineno in raise_set:
L71                 hits[current[1]][frame.f_lineno].add(current[0])
L74     def glob(frame, event, arg):
L77             is_target[f] = os.path.realpath(f) == str(target)
L87                 sys.settrace(glob)
L88                 threading.settrace(glob)
L90                     unittest.TestSuite([test]).run(result)
L121         status = "covered" if k == a.runs else ("SOMETIMES" if k else "UNTESTED")
```
A raise line counts as covered only if the line event fires in that file during a test. Each test runs alone in a one-test suite.

## The run's own lines (ci_log_excerpt.txt, timestamps dropped)
```
Python 3.12.16
COV upstream_head=4fa3047e952e3f34ab147142b9982556ce0de5dd
KAT ALL PASS 6 known answers
COV probe connected
COV probe connect_failed 101 Network is unreachable
COV_REGISTRY totals tests 10 ok 100 skipped 0 fail 0 target_lines_executed 165 raise_statements 32 covered_every_run 11 covered_some_runs 0 covered_no_run 21
COV_REGISTRY source_raise_lines=32 raise_rows=32 tests_rows=32
COV_CHAIN_WATCH totals tests 19 ok 190 skipped 0 fail 0 target_lines_executed 355 raise_statements 21 covered_every_run 14 covered_some_runs 1 covered_no_run 6
COV_CHAIN_WATCH source_raise_lines=21 raise_rows=21 tests_rows=21
COV_FAUCET_SERVICE totals tests 4 ok 40 skipped 0 fail 0 target_lines_executed 55 raise_statements 2 covered_every_run 0 covered_some_runs 0 covered_no_run 2
COV_FAUCET_SERVICE source_raise_lines=2 raise_rows=2 tests_rows=2
```
The probe connects outside the namespace and fails inside it. source_raise_lines is a plain grep of the source, independent of the tracer's ast count.

## Untested rows, verbatim (chain_watch.py, faucet_service.py, and three of registry.py's 21)
```
COV_CHAIN_WATCH raise L72 UNTESTED 0/10 raise 0 | raise ValueError("status payload is not a JSON object")
COV_CHAIN_WATCH raise L130 UNTESTED 0/10 raise 0 | raise ValueError(f"invalid host in endpoint {token!r}")
COV_CHAIN_WATCH raise L153 UNTESTED 0/10 raise 0 | raise TimeoutError("RPC read timed out")
COV_CHAIN_WATCH raise L160 SOMETIMES 2/10 raise 1 | raise TimeoutError("RPC read timed out")
COV_CHAIN_WATCH raise L170 UNTESTED 0/10 raise 0 | raise ValueError("empty RPC response")
COV_CHAIN_WATCH raise L173 UNTESTED 0/10 raise 0 | raise ValueError("RPC response is not a JSON object")
COV_CHAIN_WATCH raise L541 UNTESTED 0/10 raise 0 | raise ValueError("no validators configured")
COV_FAUCET_SERVICE raise L38 UNTESTED 0/10 raise 0 | raise RuntimeError('chain busy')
COV_FAUCET_SERVICE raise L52 UNTESTED 0/10 raise 0 | raise RuntimeError('grant not confirmed: '+out.strip()[-300:])
COV_REGISTRY raise L31 UNTESTED 0/10 raise 0 | raise ValueError('UTC timestamp required')
COV_REGISTRY raise L37 UNTESTED 0/10 raise 0 | raise ValueError('read method required')
COV_REGISTRY raise L43 UNTESTED 0/10 raise 0 | raise ValueError('RPC frame truncated or oversized')
```
All 21 registry rows: results/registry.json (sha256 415223b663ba3754..., the run's own JSON) and tables.md.

## Known limits that touch these rows
- chain_watch.py L160 is timing-dependent: 2 of 10 runs here, 7 of 10 in a local run. It is the only SOMETIMES line.
- test_chain_watch.py L489 runs chain_watch.py in a child process the tracer cannot see. That run ends at parser.error (L507), which is not a raise statement, before L541. No row depends on it.

## Replay (keyless)
```
git clone -q https://github.com/postfiatorg/postfiatl1v2.git up && git -C up checkout -q 4fa3047e952e3f34ab147142b9982556ce0de5dd
curl -sO https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/f884821227b66c8737510fff62edf66f843b6d2b/2026-12-21-refusal-coverage/refusal_trace.py
cd up/ops/chain-watch && python3 -B ../../../refusal_trace.py chain_watch.py test_chain_watch --runs 10 | grep -E 'totals|UNTESTED'
curl -s https://api.github.com/repos/kwandoletcher/crypto-rates-notes/actions/runs/50844066337/jobs | python3 -c "import json,sys; [print(s['number'], s['conclusion'], s['name'][:70]) for j in json.load(sys.stdin)['jobs'] for s in j['steps']]"
```
