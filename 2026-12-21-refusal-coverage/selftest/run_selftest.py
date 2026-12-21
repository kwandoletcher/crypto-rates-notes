"""Known-answer self-test for refusal_trace.py. Traces the fixture kat_target.py with test_kat_target.py over two runs
and checks every raise line against the `# KAT status/kind` marker at the end of that line. Exit 1 on any drift.
Run from this directory: python3 -B run_selftest.py"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACER = HERE.parent / "refusal_trace.py"
out = HERE / "kat_result.json"
proc = subprocess.run([sys.executable, "-B", str(TRACER), "kat_target.py", "test_kat_target", "--runs", "2",
                       "--label", "KAT", "--json", str(out)], cwd=HERE, capture_output=True, text=True)
print(proc.stdout, end="")
print(proc.stderr, end="", file=sys.stderr)
rows = {r["line"]: r for r in json.loads(out.read_text(encoding="utf-8"))["rows"]}
out.unlink()
expected = {}
for n, line in enumerate((HERE / "kat_target.py").read_text(encoding="utf-8").split("\n"), 1):
    m = re.search(r"# KAT (\w+)/(\w+)$", line)
    if m:
        expected[n] = m.groups()
fails = 0
for n, (status, kind) in expected.items():
    got = rows.get(n)
    ok = got is not None and got["status"] == status and got["kind"] == kind
    fails += not ok
    print(f"KAT {'PASS' if ok else 'FAIL'} L{n} expected {status}/{kind} got "
          f"{(got['status'] + '/' + got['kind'] + ' ' + str(got['covered_runs']) + '/' + str(got['runs'])) if got else 'no row'}")
extra = sorted(set(rows) - set(expected))
if extra:
    fails += 1
    print(f"KAT FAIL unexpected raise rows {extra}")
if proc.returncode != 0:
    fails += 1
    print(f"KAT FAIL tracer exit {proc.returncode}")
print(f"KAT {'ALL PASS' if not fails else str(fails) + ' FAIL'} {len(expected)} known answers")
sys.exit(1 if fails else 0)
