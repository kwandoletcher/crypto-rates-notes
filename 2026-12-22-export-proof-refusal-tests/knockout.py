#!/usr/bin/env python3
"""Knock out each refusal clause of the export-proof verifier and see which tests notice.

Usage: knockout.py CHECKOUT [--shard I/N] [--offline] [--log DIR]

CHECKOUT is a postfiatl1v2 checkout whose crates/pftl_uniswap_proofs/src/tests.rs holds the new
`refusals` module. Each clause of the four functions below is replaced with `false`, one at a time,
the crate's tests run, and lib.rs is restored. Expected: each of the 25 covered clauses fails exactly
its own test, and each of the other 38 fails nothing. --log keeps cargo's full output for every run.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

LIB = "crates/pftl_uniswap_proofs/src/lib.rs"
FUNCTIONS = ["verify_receipt_witness", "validate_witness_bounds",
             "validate_checkpoint_witness_bounds", "validate_finality_ancestry_bounds"]
BOUNDS = {
    "witness.chain_id.is_empty()": "empty_chain_id",
    "witness.genesis_hash.is_empty()": "empty_genesis_hash",
    "witness.protocol_version == 0": "zero_protocol_version",
    "witness.prior_checkpoint_block_id.is_empty()": "empty_prior_checkpoint",
    "witness.committee_epoch == 0": "zero_committee_epoch",
    "witness.committee.is_empty()": "empty_committee",
    "witness.committee.len() > MAX_COMMITTEE_MEMBERS": "oversized_committee",
    "witness.finality_ancestry.len() > MAX_FINALITY_ANCESTRY_STEPS": "too_many_ancestry_steps",
}
COVERED = {
    ("verify_receipt_witness", "witness.receipt.receipt_hash != pftl_uniswap_consensus_receipt_computed_hash(&witness.receipt)"): "receipt_hash_not_recomputed",
    ("verify_receipt_witness", "witness.receipt.state_after_hash != pftl_uniswap_route_state_hash(route)"): "route_state_changed_after_receipt",
    ("validate_witness_bounds", "witness.schema != PFTL_UNISWAP_RECEIPT_PROOF_WITNESS_SCHEMA_V1"): "receipt_wrong_schema",
    ("validate_checkpoint_witness_bounds", "witness.schema != PFTL_UNISWAP_CHECKPOINT_PROOF_WITNESS_SCHEMA_V1"): "checkpoint_wrong_schema",
    **{("validate_witness_bounds", c): f"receipt_{t}" for c, t in BOUNDS.items()},
    **{("validate_checkpoint_witness_bounds", c): f"checkpoint_{t}" for c, t in BOUNDS.items()
       if t not in ("empty_genesis_hash", "empty_prior_checkpoint")},
    **{("validate_finality_ancestry_bounds", c): f"ancestry_{t}" for c, t in {
        "step.committee_epoch == 0": "zero_committee_epoch",
        "step.committee.is_empty()": "empty_committee",
        "step.committee.len() > MAX_COMMITTEE_MEMBERS": "oversized_committee",
        "step.next_committee.len() > MAX_COMMITTEE_MEMBERS": "oversized_next_committee",
        "step.governance_payload_json.len() > 1_048_576": "oversized_governance_payload",
        "(step.next_committee.is_empty() != (step.next_committee_epoch == 0))": "next_epoch_without_next_committee",
        "(step.governance_payload_json.is_empty() && !step.next_committee.is_empty())": "next_committee_without_payload",
    }.items()},
}


def clauses(source):
    """Every `||` clause of every `if ... { return Err` in the four functions: (function, offset, text)."""
    found = []
    for name in FUNCTIONS:
        start = source.index(f"fn {name}(")
        end = source.index("\n}\n", start)
        for m in re.finditer(r"\n\s*(?:for step in \w+ \{\n\s*)?if ((?:(?!\{\n).)*?)\s*\{\n(?=\s*return Err)",
                             source[start:end], re.S):
            at = start + m.start(1)
            for part in re.split(r"(\n\s*\|\| )", m.group(1)):
                if not re.fullmatch(r"\n\s*\|\| ", part):
                    found.append((name, at, part))
                at += len(part)
    return found


def run_tests(a, label):
    cmd = ["cargo", "test", "--locked", *(["--offline"] if a.offline else []), "-p", "postfiat-pftl-uniswap-proofs", "--lib"]
    p = subprocess.run(cmd, cwd=a.checkout, capture_output=True, text=True)
    text = p.stdout + p.stderr
    if a.log:
        a.log.mkdir(parents=True, exist_ok=True)
        (a.log / f"{label}.txt").write_text(text)
    result = re.search(r"test result: \w+\. (\d+) passed; (\d+) failed", text)
    if not result:
        sys.exit("the tests did not run:\n" + text[-3000:])
    failed = sorted(set(re.findall(r"^test (\S+) \.\.\. FAILED", text, re.M)))
    return int(result.group(1)), failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("checkout", type=Path)
    ap.add_argument("--shard", default="1/1")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--log", type=Path)
    a = ap.parse_args()
    index, count = map(int, a.shard.split("/"))
    lib = a.checkout / LIB
    source = lib.read_text()
    every = clauses(source)
    keys = [(f, " ".join(c.split())) for f, _, c in every]
    if len(every) != 63 or len(set(keys)) != 63 or not set(COVERED) <= set(keys) or len(COVERED) != 25:
        sys.exit(f"expected 63 clauses and 25 covered, found {len(every)} and {len(set(COVERED) & set(keys))}")
    passed, failed = run_tests(a, "base")
    print(f"BASE unmodified lib.rs: {passed} passed, {len(failed)} failed", flush=True)
    ok = passed == 46 and not failed
    for (name, at, text), key in list(zip(every, keys))[index - 1::count]:
        line = source.count("\n", 0, at) + 1
        try:
            lib.write_text(source[:at] + "false" + source[at + len(text):])
            passed, failed = run_tests(a, f"L{line}")
        finally:
            lib.write_text(source)
        want = [f"tests::refusals::{COVERED[key]}"] if key in COVERED else []
        good = failed == want and passed == 46 - len(want)
        ok &= good
        seen = "KILLED by " + ", ".join(f.split("::")[-1] for f in failed) if failed else "SURVIVED"
        print(f"{'ok ' if good else 'BAD'} L{line} {name}: {key[1]} | {seen} | {passed} passed", flush=True)
    print("SHARD", a.shard, "ALL AS EXPECTED" if ok else "UNEXPECTED RESULT")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
