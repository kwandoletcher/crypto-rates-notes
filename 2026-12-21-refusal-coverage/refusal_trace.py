"""Refusal-coverage tracer: which `raise` statements in a Python module do its unittest tests execute?

Runs each test of the given test modules on its own, as a one-test suite (so setUpModule and setUpClass still run),
under sys.settrace and threading.settrace, and reports for every `raise` statement in the target module (found with
ast) the tests that executed that line. A raise line counts as covered only if a test executed it. With --runs N the
whole suite runs N times and each raise is reported as covered in k of N runs, so timing-dependent lines show as such.
Python standard library only.

  python3 refusal_trace.py TARGET.py TEST_MODULE [TEST_MODULE ...] [--runs N] [--json OUT.json] [--label NAME]

Run it from the directory the tests are normally run from; that directory is put first on sys.path, so test modules
are named as unittest names them (for example test_registry).

Known limits:
- A line that holds both a condition and its raise (`if bad: raise X`) runs whenever the condition is evaluated, so the
  tracer counts it as covered even when the raise did not happen. Such lines are flagged `one_line_if`.
- Code a test runs in a child process (subprocess, multiprocessing) is not traced.
- A bare `raise` re-raises the exception being handled; it is flagged `reraise` and is not a refusal of its own.

Exit status 1 if any test fails, if no test loads, or if no line of the target file ran in any run (the tracer did not
attach, or the tests never call the target).
"""
import argparse
import ast
import collections
import hashlib
import json
import os
import sys
import threading
import unittest
from pathlib import Path


def raise_lines(source):
    """{line: kind} for every raise statement. kind: 'raise', 'reraise' (bare raise) or 'one_line_if'."""
    tree = ast.parse(source)
    kinds = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            for child in node.body:
                if isinstance(child, ast.Raise) and child.lineno == node.lineno:
                    kinds[child.lineno] = "one_line_if"
    for node in ast.walk(tree):
        if isinstance(node, ast.Raise) and node.lineno not in kinds:
            kinds[node.lineno] = "reraise" if node.exc is None else "raise"
    return dict(sorted(kinds.items()))


def flatten(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flatten(t)
        else:
            yield t


def trace(target, test_names, runs, lab):
    raw = target.read_bytes()
    kinds = raise_lines(raw)
    raise_set = set(kinds)
    hits = [collections.defaultdict(set) for _ in range(runs)]
    executed = set()
    current = [None, 0]
    is_target = {}

    def local(frame, event, arg):
        if event == "line":
            executed.add(frame.f_lineno)
            if frame.f_lineno in raise_set:
                hits[current[1]][frame.f_lineno].add(current[0])
        return local

    def glob(frame, event, arg):
        f = frame.f_code.co_filename
        if f not in is_target:
            is_target[f] = os.path.realpath(f) == str(target)
        return local if is_target[f] else None

    ok, counts = True, collections.Counter()
    for run in range(runs):
        current[1] = run
        for name in test_names:
            for test in flatten(unittest.defaultTestLoader.loadTestsFromName(name)):
                current[0] = test.id()
                result = unittest.TestResult()
                sys.settrace(glob)
                threading.settrace(glob)
                try:
                    unittest.TestSuite([test]).run(result)
                finally:
                    sys.settrace(None)
                    threading.settrace(None)
                state = "skipped" if result.skipped else ("ok" if result.wasSuccessful() else "FAIL")
                ok &= result.wasSuccessful()
                counts[state] += 1
                if run == 0 or state == "FAIL":
                    print(f"{lab} run {run + 1} test {test.id()} {state}")
    return raw, kinds, hits, executed, counts, ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("tests", nargs="+")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--json")
    ap.add_argument("--label", default="TRACE")
    a = ap.parse_args(argv)
    sys.path.insert(0, os.getcwd())
    target = Path(os.path.realpath(a.target))
    lab = a.label
    raw, kinds, hits, executed, counts, ok = trace(target, a.tests, a.runs, lab)
    sha = hashlib.sha256(raw).hexdigest()
    print(f"{lab} target {a.target} sha256 {sha} raise_statements {len(kinds)} runs {a.runs}")
    lines = raw.decode("utf-8").split("\n")
    rows, every, some, none = [], 0, 0, 0
    for n, kind in kinds.items():
        k = sum(1 for h in hits if h.get(n))
        by = sorted(set().union(*(h.get(n, set()) for h in hits)))
        status = "covered" if k == a.runs else ("SOMETIMES" if k else "UNTESTED")
        every += status == "covered"
        some += status == "SOMETIMES"
        none += status == "UNTESTED"
        rows.append({"line": n, "kind": kind, "status": status, "covered_runs": k, "runs": a.runs, "tests": by,
                     "source": lines[n - 1].strip()})
        print(f"{lab} raise L{n} {status} {k}/{a.runs} {kind} {len(by)} | {lines[n - 1].strip()[:100]}")
        print(f"{lab} tests L{n} {','.join(t.rsplit('.', 1)[-1] for t in by) or '-'}")
    tests_per_run = sum(counts.values()) // max(a.runs, 1)
    print(f"{lab} totals tests {tests_per_run} ok {counts['ok']} skipped {counts['skipped']} fail {counts['FAIL']} "
          f"target_lines_executed {len(executed)} raise_statements {len(kinds)} covered_every_run {every} "
          f"covered_some_runs {some} covered_no_run {none}")
    if a.json:
        Path(a.json).write_text(json.dumps({"target": a.target, "sha256": sha, "runs": a.runs, "tests_per_run": tests_per_run,
                                            "target_lines_executed": len(executed), "rows": rows}, indent=1) + "\n",
                                encoding="utf-8")
    if not executed:
        print(f"{lab} no line of the target file was executed: the tracer did not attach, or the tests never call it")
        ok = False
    if not tests_per_run:
        print(f"{lab} no test was loaded")
        ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
