#!/usr/bin/env python3
"""Check the merged knock-out logs. Usage: report.py LOGDIR LINES COUNT, or report.py LOGDIR --table.

LINES is like 305-309,316. Reads the shard logs knockout.py printed and prints the clauses that
start on those lib.rs lines. Fails unless there are COUNT of them, each failed only its own test,
and ExportProofInput::verify then accepted the export that test had altered.
"""
import re
import sys
from pathlib import Path

ROW = re.compile(r"^(ok |BAD) L(\d+) (.*) \| fails only (.*) \| (\d+) pass \| altered export (ACCEPTED|REFUSED)$")

rows, shards = {}, 0
for path in sorted(Path(sys.argv[1]).rglob("shard-*.txt")):
    text = path.read_text()
    shards += text.count("ALL AS EXPECTED")
    if "BASE unmodified lib.rs: 51 passed, 0 failed" not in text:
        sys.exit(f"{path.name}: the unmodified crate did not pass 51 tests")
    for m in filter(None, map(ROW.match, text.splitlines())):
        rows[int(m[2])] = m.groups()
if len(rows) != 29 or shards != 8 or len({r[3] for r in rows.values()}) != 29:
    sys.exit(f"expected 29 clauses and 29 tests from 8 shards, found {len(rows)} from {shards}")

if sys.argv[2] == "--table":
    print("| `lib.rs` line | Clause replaced with `false` | The only test that fails | Altered export, clause removed |\n|---|---|---|---|")
    for line, r in sorted(rows.items()):
        print(f"| {line} | `{r[2]}` | `{r[3]}` | {r[5].lower()} |")
    sys.exit()

lines = [n for part in sys.argv[2].split(",") for a, _, b in [part.partition("-")] for n in range(int(a), int(b or a) + 1)]
picked = [rows[n] for n in lines if n in rows]
for ok, line, clause, test, passed, outcome in picked:
    print(f"L{line} {test}: only this test fails, {passed} pass; altered export {outcome}")
good = bool(picked) and all(r[0] == "ok " and r[4] == "50" and r[5] == "ACCEPTED" and "," not in r[3] for r in picked)
print(f"{len(picked)} of {sys.argv[3]} clauses, {'all as expected' if good else 'NOT as expected'}")
sys.exit(0 if good and len(picked) == int(sys.argv[3]) else 1)
