"""Replay every recorded read in reads_counted_exit.json at its pinned block and compare raw answers."""
import json
import sys
import urllib.request

reads = json.load(open(sys.argv[1], encoding="utf-8"))
for r in reads["reads"]:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                       "params": [{"to": r["to"], "data": r["calldata"]}, hex(r["block"])]}).encode()
    req = urllib.request.Request(r["node"], data=body, headers={
        "Content-Type": "application/json", "User-Agent": "counted-exit-replay/1 (read-only)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        got = json.loads(resp.read().decode())["result"]
    print(f"{r['label']:28} {hex(r['block'])} {'MATCH' if got == r['raw'] else 'DIFF ' + got}")
