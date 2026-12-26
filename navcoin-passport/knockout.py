"""Take out each refusal in navcoin_passport.py, one at a time, and confirm a test fails every time.

  python knockout.py      (no network, a few seconds)
"""
import ast
import io
import pathlib
import sys
import types
import unittest

HERE = pathlib.Path(__file__).parent
SOURCE = (HERE / "navcoin_passport.py").read_text(encoding="utf-8")


def refusals(tree):
    """Every fail(...) call and every raise NoAnswer(...), in line order."""
    for node in ast.walk(tree):
        for name in ("body", "orelse", "finalbody"):
            block = getattr(node, name, None)
            for i, s in enumerate(block if isinstance(block, list) else ()):
                call = s.value if isinstance(s, ast.Expr) else s.exc if isinstance(s, ast.Raise) else None
                if isinstance(call, ast.Call) and getattr(call.func, "id", "") in ("fail", "NoAnswer"):
                    yield s.lineno, block, i


def suite_passes(tree):
    module = types.ModuleType("navcoin_passport")
    module.__file__ = str(HERE / "navcoin_passport.py")
    exec(compile(tree, "navcoin_passport.py", "exec"), module.__dict__)
    sys.modules["navcoin_passport"] = module
    sys.modules.pop("test_navcoin_passport", None)
    tests = unittest.defaultTestLoader.loadTestsFromName("test_navcoin_passport")
    return unittest.TextTestRunner(stream=io.StringIO()).run(tests).wasSuccessful()


def main():
    sys.path.insert(0, str(HERE))
    if not suite_passes(ast.parse(SOURCE)):
        sys.exit("the tests fail before anything is removed")
    lines, missed = sorted(line for line, _, _ in refusals(ast.parse(SOURCE))), []
    for line in lines:
        tree = ast.parse(SOURCE)
        block, i = next((b, i) for n, b, i in refusals(tree) if n == line)
        block[i] = ast.copy_location(ast.Pass(), block[i])
        noticed = not suite_passes(tree)
        print(f"line {line}: {'noticed' if noticed else 'NOT NOTICED'}  {SOURCE.splitlines()[line - 1].strip()[:90]}")
        if not noticed:
            missed.append(line)
    print(f"{len(lines) - len(missed)} of {len(lines)} removals noticed")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
