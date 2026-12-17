#!/usr/bin/env python3
"""Run exit_capacity.check() offline and print what it reports as exit backing.

Usage: python3 capture.py TOOL_DIR READS_JSON

TOOL_DIR holds exit_capacity.py, nav_proof_watch.py and fixtures/ (one
checkout of tools/nav-proof-watch). Routes come from the repo's recorded
fixture. Two Ethereum inputs, each fed to the tool through its eth_call:
  frozen: the synthetic values of the repo tests (vault 76.06714 USDC,
          obligations equal, USDC isBlacklisted(vault) = 1);
  pinned: the raw answers recorded in READS_JSON at one mainnet block.
No network I/O.
"""
import json
import sys
from pathlib import Path
from unittest import mock

tool_dir, reads_path = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(tool_dir))
import exit_capacity as ec  # noqa: E402

routes = json.loads((tool_dir / "fixtures" / "routes-live-20261110T1950Z.json")
                    .read_text(encoding="utf-8"))
usdc = ec.DEFAULT_CONFIG["usdc_token"].lower()


def word(value):
    return "0x" + hex(value)[2:].rjust(64, "0")


def frozen(rpc, to, data, timeout=20.0):
    if data.startswith("0x70a08231"):
        return word(76_067_140)
    if data.startswith("0xfbe1f9eb"):
        return word(76_067_140)
    if data.startswith("0xfe575a87"):
        return word(1)
    if data.startswith("0x5c975abb"):
        return word(0)
    raise AssertionError(data)


recorded = json.loads(reads_path.read_text(encoding="utf-8"))
answers = {(r["to"].lower(), r["calldata"].lower()): r["raw"] for r in recorded["reads"]}


def pinned(rpc, to, data, timeout=20.0):
    return answers[(to.lower(), data.lower())]


lane = {"live_value_enabled": True, "operator_test_only": False,
        "observed_at_unix_ms": 1, "source": "capture.py"}
for name, fake in (("frozen", frozen),
                   ("pinned block %d" % recorded["pinned_block"], pinned)):
    with mock.patch.object(ec, "fetch_routes", return_value=routes), \
         mock.patch.object(ec, "eth_call", fake):
        verdict = ec.check("file://routes", "file://eth", dict(ec.DEFAULT_CONFIG), lane, [])
    capacity = {k: v for k, v in verdict["measured_capacity"].items() if k != "note"}
    print(f"{name}: usdc_issuer_freeze pass={verdict['gates']['usdc_issuer_freeze']['pass']} "
          f"vault_usdc={verdict['gates']['vault_usdc_coverage']['measured']['vault_usdc']}")
    print(f"{name}: measured_capacity {json.dumps(capacity, sort_keys=True)}")
