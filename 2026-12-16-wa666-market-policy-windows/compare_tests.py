#!/usr/bin/env python3
"""Print every value the seven ported Rust tests assert, both sides, as market_policy.py computes them.

Runs the seven tests in test_market_policy.py with each assertion recorded: the Rust line (from the comment on
the assertion), its kind (eq = assert_eq!, true/false = assert!, err = assert_eq!(.., Err(..))), and the left
and right values in the order the assertion is written. Exits non-zero if any pair differs.
Usage: python3 compare_tests.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I leaves the script's folder off sys.path
import test_market_policy as t  # noqa: E402

SRC = open(os.path.join(HERE, "test_market_policy.py"), encoding="utf-8").read().splitlines()
ROWS = []


def rust_line(lineno):
    """The `# L...` comment on the assertion: on its first line or the line that closes it."""
    for j in range(lineno - 1, min(lineno + 8, len(SRC))):
        if "# L" in SRC[j]:
            return SRC[j].split("# ")[-1].strip()
    return "?"


def caller_line():
    f = sys._getframe(2)
    while f and f.f_code.co_filename != t.__file__:
        f = f.f_back
    return f.f_lineno if f else 0


class Recorder(t.MarketPolicyRustTests):
    def _rec(self, kind, expected, got):
        ROWS.append((self._testMethodName, rust_line(caller_line()), kind, expected, got))

    def assertEqual(self, first, second, msg=None):
        # The ported tests follow Rust's assert_eq!(expected, actual) order where Rust does; the recorded
        # pair is (first, second) as written, both shown.
        self._rec("eq", first, second)
        super().assertEqual(first, second, msg)

    def assertTrue(self, expr, msg=None):
        self._rec("true", True, bool(expr))
        super().assertTrue(expr, msg)

    def assertFalse(self, expr, msg=None):
        self._rec("false", False, bool(expr))
        super().assertFalse(expr, msg)

    def assert_err(self, variant, func, *args):
        try:
            result = func(*args)
            got = f"Ok({result!r})"
        except t.MarketPolicyError as err:
            got = f"Err({type(err).__name__})"
        ROWS.append((self._testMethodName, rust_line(caller_line_err()), "err", f"Err({variant.__name__})", got))
        super().assert_err(variant, func, *args)


def caller_line_err():
    f = sys._getframe(2)
    return f.f_lineno


if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")  # LF output on every OS
    suite = unittest.TestSuite(Recorder(n) for n in t.RUST_TEST_NAMES)
    result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
    last = None
    for name, line, kind, exp, got in ROWS:
        if name != last:
            print(f"\n{name}")
            last = name
        same = "same" if exp == got else "DIFF"
        print(f"  {line:<12} {kind:<5} {exp!s:>40} | {got!s:<40} {same}")
    n_tests = result.testsRun
    print(f"\n{n_tests} tests, {len(ROWS)} recorded assertions, {sum(1 for r in ROWS if r[3] == r[4])} same, "
          f"failures {len(result.failures)}, errors {len(result.errors)}")
    sys.exit(0 if result.wasSuccessful() and all(r[3] == r[4] for r in ROWS) else 1)
