#!/usr/bin/env python3
"""Remove each binding clause of the export-proof verifier and record what its test then sees.

Usage: knockout.py CHECKOUT [--shard I/N] [--offline] [--log DIR]

CHECKOUT is a postfiatl1v2 checkout whose crates/pftl_uniswap_proofs/src/tests.rs holds the
`bindings` module. Each of the 29 clauses below is replaced with `false`, one at a time, the
crate's tests run, and lib.rs is restored. Expected each time: the clause's own test fails and no
other does. That test alters one binding of a signed export and calls ExportProofInput::verify, so
its failure message is the outcome: `unwrap_err()` on an `Ok` value means verify accepted the
altered export. --log keeps cargo's full output for every run.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

LIB = "crates/pftl_uniswap_proofs/src/lib.rs"
FUNCTION = "verify_receipt_witness"
CLAUSES = {
    'witness.receipt.transition != "export_debit"': "receipt_transition",
    "witness.receipt.block_height > header.height": "receipt_height_above_block",
    "witness.receipt.packet_hash.as_deref() != Some(witness.mint_packet.source_packet_hash.as_str())": "receipt_packet_hash",
    "witness.receipt.amount_atoms != Some(witness.mint_packet.mint_amount_atoms)": "receipt_amount",
    "witness.receipt.route_id != route.route_id": "receipt_route_id",
    "export.status != PFTL_UNISWAP_EXPORT_STATUS_SOURCE_DEBITED": "export_status",
    "export.ethereum_packet_schema_version != Some(PFTL_UNISWAP_EXTERNAL_PACKET_SCHEMA_V2)": "export_packet_schema",
    "export.route_epoch != Some(v2.route_epoch)": "export_route_epoch",
    "export.policy_hash.as_ref() != Some(&policy.policy_hash)": "export_policy_hash",
    "export.ethereum_packet_digest.as_deref() != Some(expected_digest.as_str())": "export_packet_digest",
    "export.reservation_id.as_deref() != Some(witness.mint_packet.reservation_id.as_str())": "export_reservation",
    "export.nonce != witness.mint_packet.nonce": "export_nonce",
    "export.ethereum_recipient != witness.mint_packet.ethereum_recipient": "export_recipient",
    "export.amount_atoms != witness.mint_packet.mint_amount_atoms": "export_amount",
    "export.settlement_value_atoms != Some(witness.mint_packet.settlement_value_atoms)": "export_settlement_value",
    "export.source_height != witness.mint_packet_source_height()": "export_source_height",
    "export.destination_deadline_seconds != witness.mint_packet.deadline_seconds": "export_deadline",
    "witness.mint_packet.route_config_digest != route.route_config_digest": "mint_route_config_digest",
    "witness.mint_packet.settlement_asset_id != route.settlement_asset_id": "mint_settlement_asset_id",
    "witness.mint_packet.native_nav_asset_id != route.native_nav_asset_id": "mint_native_nav_asset_id",
    "witness.mint_packet.pricing_reserve_packet_hash != policy.pricing_reserve_packet_hash": "mint_pricing_reserve_packet_hash",
    "witness.mint_packet.policy_hash_commitment != bytes_to_hex(&policy_commitment)": "mint_policy_hash_commitment",
    "witness.mint_packet.route_epoch != v2.route_epoch": "mint_route_epoch",
    "witness.mint_packet.pricing_nav_epoch != policy.pricing_nav_epoch": "mint_pricing_nav_epoch",
    "witness.mint_packet.destination_chain_id != route.ethereum_chain_id": "mint_destination_chain_id",
    "witness.mint_packet.destination_controller != route.handoff_controller": "mint_destination_controller",
    "witness.mint_packet.wrapped_token != route.wrapped_navcoin_token": "mint_wrapped_token",
    "witness.mint_packet.source_receipt_hash != witness.receipt.receipt_hash": "mint_source_receipt_hash",
    "witness.mint_packet.source_receipt_root != *receipt_root": "mint_source_receipt_root",
}
ACCEPTED = "called `Result::unwrap_err()` on an `Ok` value"
TOTAL = 51


def locate(source):
    """Find each clause once in the function, whatever its line breaks: [(offset, length, clause)]."""
    start = source.index(f"fn {FUNCTION}(")
    body = source[start:source.index("\n}\n", start)]
    found = []
    for clause in CLAUSES:
        hits = list(re.finditer(r"\s+".join(map(re.escape, clause.split())), body))
        if len(hits) != 1:
            sys.exit(f"expected one match, found {len(hits)}: {clause}")
        found.append((start + hits[0].start(), len(hits[0].group()), clause))
    return sorted(found)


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
    return int(result[1]), sorted(set(re.findall(r"^test (\S+) \.\.\. FAILED", text, re.M))), text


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
    every = locate(source)
    passed, failed, _ = run_tests(a, "base")
    print(f"BASE unmodified lib.rs: {passed} passed, {len(failed)} failed", flush=True)
    ok = passed == TOTAL and not failed
    for at, length, clause in every[index - 1::count]:
        line = source.count("\n", 0, at) + 1
        try:
            lib.write_text(source[:at] + "false" + source[at + length:])
            passed, failed, text = run_tests(a, f"L{line}")
        finally:
            lib.write_text(source)
        accepted = text.count(ACCEPTED) == 1
        good = failed == [f"tests::bindings::{CLAUSES[clause]}"] and passed == TOTAL - 1 and accepted
        ok &= good
        print(f"{'ok ' if good else 'BAD'} L{line} {clause} | fails only {', '.join(f.split('::')[-1] for f in failed) or 'nothing'}"
              f" | {passed} pass | altered export {'ACCEPTED' if accepted else 'REFUSED'}", flush=True)
    print("SHARD", a.shard, "ALL AS EXPECTED" if ok else "UNEXPECTED RESULT")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
