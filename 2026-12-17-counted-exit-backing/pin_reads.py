#!/usr/bin/env python3
"""Pinned mainnet reads for counted exit backing in exit_capacity.py.

Standard library only, keyless. Pins one Ethereum block, then reads at that
block every chain input exit_capacity.py uses for the pfUSDC vault:
  USDC.balanceOf(vault), vault.totalObligations(), vault.paused(),
  USDC.isBlacklisted(vault), USDC.paused()
and a frozen control: an address Circle blacklisted on chain that still holds
USDC, read with USDC.isBlacklisted(control) and USDC.balanceOf(control). Its
Blacklisted event is fetched and logged, and the UnBlacklisted log for it is
checked empty through the pinned block.

Writes reads_counted_exit.json (LF). Run: python pin_reads.py [--block N]
"""
import argparse
import json
import time
import urllib.request

NODE = "https://gateway.tenderly.co/public/mainnet"
LOGS = ("https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"
        "?module=logs&action=getLogs")
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
VAULT = "0xe7a432a28b20621a70e845c7f202004cf98e7a2c"  # exit_capacity.DEFAULT_CONFIG
CONTROL = "0x2b2a970c3c9bf0b7721564abb76b324d497df448"
CONTROL_FROM = 26631785  # block of its Blacklisted event
SEL = {
    "isBlacklisted(address)": "0xfe575a87",
    "paused()": "0x5c975abb",
    "balanceOf(address)": "0x70a08231",
    "totalObligations()": "0xfbe1f9eb",
}
TOPIC_BLACKLISTED = "0xffa4e6181777692565cf28528fc88fd1516ea86b56da075235fa575af6a4b855"
TOPIC_UNBLACKLISTED = "0x117e3210bb9aa7d9baff172026820255c6f6c30ba8999d1c2fd88e2848137c4e"
UA = {"Content-Type": "application/json", "User-Agent": "counted-exit-reads/1 (read-only)"}


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for attempt in range(4):
        try:
            req = urllib.request.Request(NODE, data=body, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.loads(r.read().decode())
            if "error" in out:
                raise ValueError(out["error"])
            return out["result"]
        except Exception:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def word(addr):
    return addr.lower().replace("0x", "").rjust(64, "0")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", type=int, default=None)
    a = ap.parse_args()
    block = a.block if a.block is not None else int(rpc("eth_blockNumber", []), 16)
    blk = rpc("eth_getBlockByNumber", [hex(block), False])
    ts = int(blk["timestamp"], 16)
    calls = [
        ("usdc_balanceOf_vault", USDC, SEL["balanceOf(address)"] + word(VAULT)),
        ("vault_totalObligations", VAULT, SEL["totalObligations()"]),
        ("vault_paused", VAULT, SEL["paused()"]),
        ("usdc_isBlacklisted_vault", USDC, SEL["isBlacklisted(address)"] + word(VAULT)),
        ("usdc_paused", USDC, SEL["paused()"]),
        ("usdc_isBlacklisted_control", USDC, SEL["isBlacklisted(address)"] + word(CONTROL)),
        ("usdc_balanceOf_control", USDC, SEL["balanceOf(address)"] + word(CONTROL)),
    ]
    reads = []
    for label, to, data in calls:
        raw = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
        reads.append({"label": label, "block": block, "block_time_unix": ts,
                      "block_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts)),
                      "block_hash": blk["hash"], "node": NODE, "to": to,
                      "calldata": data, "raw": raw, "decoded": int(raw, 16)})
    ctrl = "0x" + word(CONTROL)
    bl = get(f"{LOGS}&address={USDC}&topic0={TOPIC_BLACKLISTED}&topic0_1_opr=and"
             f"&topic1={ctrl}&fromBlock={CONTROL_FROM}&toBlock={CONTROL_FROM}")
    ub = get(f"{LOGS}&address={USDC}&topic0={TOPIC_UNBLACKLISTED}&topic0_1_opr=and"
             f"&topic1={ctrl}&fromBlock={CONTROL_FROM}&toBlock={block}")
    events = {
        "control_blacklisted_event": [
            {k: e[k] for k in ("blockNumber", "transactionHash", "logIndex", "topics", "data")}
            for e in (bl.get("result") or [])],
        "control_unblacklisted_events_through_pinned_block": ub.get("result"),
        "logs_source": LOGS.split("?")[0],
    }
    out = {"schema": "counted-exit.pinned-reads.v1",
           "pulled_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "pinned_block": block, "pinned_block_time_utc": reads[0]["block_time_utc"],
           "reads": reads, "events": events}
    with open("reads_counted_exit.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for r in reads:
        print(f"{r['label']:28} block {r['block']} -> {r['raw']} = {r['decoded']}")
    print("control Blacklisted events:", len(events["control_blacklisted_event"]),
          "| UnBlacklisted since:", events["control_unblacklisted_events_through_pinned_block"])


if __name__ == "__main__":
    main()
