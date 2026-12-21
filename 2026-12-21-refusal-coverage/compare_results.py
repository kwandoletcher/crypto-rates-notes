"""Compare a fresh tracer result with the committed one for the same module.

  python3 compare_results.py COMMITTED.json FRESH.json [--timing-dependent L,L,...]

Passes only if both results name the same target sha256, the same raise lines with the same kind and source text, and
the same status for every line, except the lines declared timing-dependent, whose status may differ. Untested rows must
therefore stay untested. Prints one line per raise and exits 1 on any difference."""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("committed")
    ap.add_argument("fresh")
    ap.add_argument("--timing-dependent", default="")
    a = ap.parse_args()
    c = json.load(open(a.committed, encoding="utf-8"))
    f = json.load(open(a.fresh, encoding="utf-8"))
    td = {int(x) for x in a.timing_dependent.split(",") if x}
    bad = 0
    if c["sha256"] != f["sha256"]:
        print(f"COMPARE FAIL target sha256 committed {c['sha256']} fresh {f['sha256']}")
        bad += 1
    cr = {r["line"]: r for r in c["rows"]}
    fr = {r["line"]: r for r in f["rows"]}
    if set(cr) != set(fr):
        print(f"COMPARE FAIL raise lines differ: only committed {sorted(set(cr) - set(fr))}, only fresh {sorted(set(fr) - set(cr))}")
        bad += 1
    for n in sorted(set(cr) & set(fr)):
        x, y = cr[n], fr[n]
        same_shape = x["kind"] == y["kind"] and x["source"] == y["source"]
        same_status = x["status"] == y["status"]
        ok = same_shape and (same_status or n in td)
        bad += not ok
        note = " (timing-dependent)" if n in td else ""
        print(f"COMPARE {'PASS' if ok else 'FAIL'} L{n} {x['kind']} committed {x['status']} {x['covered_runs']}/{x['runs']} "
              f"fresh {y['status']} {y['covered_runs']}/{y['runs']}{note}")
    print(f"COMPARE {'ALL PASS' if not bad else str(bad) + ' FAIL'} {len(cr)} raise lines")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
