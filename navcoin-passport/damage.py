"""Damage the three real records one field at a time and see what the tool says.

  python damage.py      (no network, about ten seconds)

Every field is deleted, then replaced by nothing, text, a negative, zero, a fraction, true, a list and an object.
Three things must never happen: a crash, a refusal turning into a pass, or a higher limit on the coin that passes.
"""
import copy
import json
import pathlib
import sys

import navcoin_passport as np

HERE = pathlib.Path(__file__).parent
POLICY = (HERE / "policies" / "treasury.json").read_bytes()  # the looser of the two
DELETE = object()


def paths(node, at=()):
    for k, v in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
        yield at + (k,)
        yield from paths(v, at + (k,))


def main():
    tried = crashed = turned = raised = 0
    for name in ("b24-2026-12-26", "bmnrc-2026-12-26", "a666-2026-11-11"):
        raw = (HERE / "evidence" / f"{name}.json").read_bytes()
        whole = np.passport(raw, POLICY)["result"]
        accepted, limits = whole["status"] == "ACTIVE", (whole["loan_limit_per_coin"] or 0, whole["loan_limit_total"])
        record, answers = json.loads(raw), {}
        for path in list(paths(record)):
            for value in (DELETE, None, "x", -1, 0, 1.5, True, [], {}):
                bad = copy.deepcopy(record)
                spot = bad
                for k in path[:-1]:
                    spot = spot[k]
                if value is DELETE:
                    del spot[path[-1]]
                else:
                    spot[path[-1]] = value
                tried += 1
                try:
                    r = np.passport(json.dumps(bad).encode(), POLICY)["result"]
                    answer = r["status"]
                    if accepted and ((r["loan_limit_per_coin"] or 0) > limits[0] or r["loan_limit_total"] > limits[1]):
                        raised += 1
                        print(f"RAISED {name} {path} {value!r}")
                except np.NoAnswer:
                    answer = "no answer"
                except Exception as e:
                    answer, crashed = "crash", crashed + 1
                    print(f"CRASH {name} {path} {value!r}: {e!r}")
                if answer == "ACTIVE" and not accepted:
                    turned += 1
                    print(f"TURNED {name} {path} {value!r}")
                answers[answer] = answers.get(answer, 0) + 1
        print(f"{name}: " + ", ".join(f"{n:,} {a}" for a, n in sorted(answers.items())))
    print(f"{tried:,} damaged records: {crashed} crashes, {turned} refusals turned into passes, {raised} limits raised")
    return 1 if crashed or turned or raised else 0


if __name__ == "__main__":
    sys.exit(main())
