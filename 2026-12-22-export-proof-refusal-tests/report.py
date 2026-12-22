#!/usr/bin/env python3
"""Check the merged knock-out logs. Usage: report.py LOGDIR GROUP, or report.py LOGDIR --matrix.

Reads the shard logs knockout.py printed and fails unless every clause in GROUP behaved as expected.
"""
import re
import sys
from pathlib import Path

GROUPS = {
    "receipt-bounds": ("validate_witness_bounds", 9),
    "checkpoint-bounds": ("validate_checkpoint_witness_bounds", 7),
    "ancestry-bounds": ("validate_finality_ancestry_bounds", 7),
    "receipt-hash": ("receipt_hash_not_recomputed", 1),
    "route-state-hash": ("route_state_changed_after_receipt", 1),
    "others": ("SURVIVED", 38),
}
ROW = re.compile(r"^(ok |BAD) L(\d+) (\w+): (.*) \| (SURVIVED|KILLED by .*) \| (\d+) passed$")

rows, shards = {}, 0
for path in sorted(Path(sys.argv[1]).rglob("shard-*.txt")):
    text = path.read_text()
    shards += text.count("ALL AS EXPECTED")
    if "BASE unmodified lib.rs: 46 passed, 0 failed" not in text:
        sys.exit(f"{path.name}: the unmodified crate did not pass 46 tests")
    for m in filter(None, map(ROW.match, text.splitlines())):
        rows[(int(m[2]), m[4])] = m.groups()
if len(rows) != 63 or shards != 8:
    sys.exit(f"expected 63 clauses from 8 shards, found {len(rows)} from {shards}")

if sys.argv[2] == "--matrix":
    print("| `lib.rs` line | Function | Clause replaced with `false` | Tests that fail |\n|---|---|---|---|")
    for (line, clause), r in sorted(rows.items()):
        tests = "none" if r[4] == "SURVIVED" else f"`{r[4][10:]}`"
        print(f"| {line} | `{r[2]}` | `{clause.replace('|', chr(92) + '|')}` | {tests} |")
    sys.exit()

key, count = GROUPS[sys.argv[2]]
picked = [r for _, r in sorted(rows.items()) if key in (r[2], r[4], r[4][10:])]
for ok, line, name, clause, seen, passed in picked:
    print(f"L{line} {clause} | {seen} | {passed} passed")
want = (46, "SURVIVED") if key == "SURVIVED" else (45, "KILLED by ")
good = len(picked) == count and all(r[0] == "ok " and int(r[5]) == want[0] and r[4].startswith(want[1]) and "," not in r[4] for r in picked)
print(f"{len(picked)} of {count} clauses, {'all as expected' if good else 'NOT as expected'}")
sys.exit(0 if good else 1)
